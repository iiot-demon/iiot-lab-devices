"""Deterministic toy thermal/hydraulic model. Not a calibrated plant model."""
from dataclasses import dataclass


@dataclass
class Tank:
    temperature_c: float = 20.0
    water_level_pct: float = 30.0
    ambient_c: float = 20.0

    def step(self, dt_s: float, heater: bool, inlet_valve: bool):
        # Temperature rises while heating and cools gradually toward ambient.
        heat_rate = 0.8 if heater and self.water_level_pct > 5.0 else 0.0
        thermal_loss = 0.02 * (self.temperature_c - self.ambient_c)
        self.temperature_c += (heat_rate - thermal_loss) * dt_s
        # An open inlet adds water; a small continuous outlet drains water.
        inflow = 2.0 if inlet_valve else 0.0
        outflow = 0.25 if self.water_level_pct > 0 else 0.0
        self.water_level_pct += (inflow - outflow) * dt_s
        self.water_level_pct = max(0.0, min(100.0, self.water_level_pct))
        self.temperature_c = max(self.ambient_c, self.temperature_c)
