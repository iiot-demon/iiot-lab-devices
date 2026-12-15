"""Deterministic, deliberately accelerated toy factory models."""
from dataclasses import dataclass
from faults import number


@dataclass
class Camera:
    people: int = 1
    motion: float = 0.15
    visibility: float = 0.98
    scene_change: float = 0.05
    mode: str = "normal"

    def configure(self, body):
        mode = body.get("mode", self.mode)
        if mode not in ("normal", "obstructed", "displaced", "offline", "frozen"):
            raise ValueError("invalid camera mode")
        people = number(body.get("people", self.people), 0, 10)
        if int(people) != people:
            raise ValueError("people must be an integer")
        motion = number(body.get("motion", self.motion), 0, 1)
        self.mode, self.people, self.motion = mode, int(people), motion

    def observe(self):
        visibility = 0.03 if self.mode == "obstructed" else self.visibility
        change = 0.95 if self.mode == "displaced" else self.scene_change
        return {"zone": "production-restricted",
                "person_count": self.people if visibility >= 0.25 else None,
                "motion_score": self.motion if visibility >= 0.25 else None,
                "visibility": visibility, "scene_change": change}


@dataclass
class Environment:
    temperature: float = 22.0
    humidity: float = 48.0
    co2: float = 550.0
    pm25: float = 8.0
    smoke: bool = False
    mode: str = "normal"
    ventilation_mode: str = "normal"
    commanded_fan: float = 0.45
    people: int = 1
    people_valid: bool = False

    def configure(self, body):
        mode = body.get("mode", self.mode)
        fan = body.get("ventilation_mode", self.ventilation_mode)
        smoke = body.get("smoke", self.smoke)
        if mode not in ("normal", "offline", "frozen", "co2_bias"):
            raise ValueError("invalid environment mode")
        if fan not in ("normal", "stuck_off", "stuck_on"):
            raise ValueError("invalid ventilation mode")
        if type(smoke) is not bool:
            raise ValueError("smoke must be boolean")
        self.mode, self.ventilation_mode, self.smoke = mode, fan, smoke

    @property
    def fan(self):
        return {"stuck_off": 0.0, "stuck_on": 1.0}.get(
            self.ventilation_mode, self.commanded_fan)

    def step(self, dt):
        self.commanded_fan = 0.85 if self.co2 > 900 or self.temperature > 28 else 0.45
        fan = self.fan
        self.co2 = max(420, min(5000, self.co2 + dt * (2.5 * self.people - 0.035 * fan * (self.co2 - 420))))
        self.temperature = max(15, min(50, self.temperature + dt * (0.014 * self.people + 0.04 - 0.045 * fan * (self.temperature - 20))))
        self.humidity = max(15, min(95, self.humidity + dt * (0.02 * self.people - 0.025 * fan * (self.humidity - 40))))
        self.pm25 = max(3, min(500, self.pm25 + dt * ((4 if self.smoke else 0.12) - 0.04 * fan * (self.pm25 - 3))))

    def observe(self):
        return {"zone": "production-restricted", "ambient_temperature_c": round(self.temperature, 2),
                "humidity_pct": round(self.humidity, 2),
                "co2_ppm": round(self.co2 + (700 if self.mode == "co2_bias" else 0), 1),
                "pm25_ug_m3": round(self.pm25, 2), "smoke_detected": self.smoke,
                "ventilation_command_pct": round(self.commanded_fan * 100),
                "ventilation_speed_pct": round(self.fan * 100)}


@dataclass
class Energy:
    energy_kwh: float = 0.0
    mode: str = "normal"

    def configure(self, body):
        mode = body.get("mode", self.mode)
        if mode not in ("normal", "offline", "frozen", "power_bias", "overload"):
            raise ValueError("invalid energy mode")
        self.mode = mode

    def step(self, dt, heater, fan):
        kw = 0.6 + 2.8 * heater + 0.8 * fan + (3.0 if self.mode == "overload" else 0)
        self.energy_kwh += kw * dt / 3600
        reported = kw + (3.0 if self.mode == "power_bias" else 0)
        return {"power_kw": round(reported, 3), "energy_kwh": round(self.energy_kwh, 6),
                "voltage_v": 230.0, "current_a": round(reported * 1000 / 230, 2)}
