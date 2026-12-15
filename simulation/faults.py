"""Pure fault models. Ground truth never belongs in operational telemetry."""
import math


def number(value, low, high):
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        raise ValueError("expected a number")
    if not math.isfinite(value) or not low <= value <= high:
        raise ValueError(f"value must be in [{low}, {high}]")
    return float(value)


class Sensor:
    modes = ("normal", "bias", "frozen")

    def __init__(self, value=0):
        self.actual = self.reported = float(value)
        self.mode = "normal"
        self.bias = 0.0

    def update(self, value):
        self.actual = value
        if self.mode != "frozen":
            self.reported = value + (self.bias if self.mode == "bias" else 0)

    def configure(self, body):
        mode = body.get("mode")
        if mode not in self.modes:
            raise ValueError("invalid sensor fault")
        bias = number(body.get("bias", 10), -100, 100) if mode == "bias" else 0
        self.mode, self.bias = mode, bias
        self.update(self.actual)


class Actuator:
    modes = ("normal", "stuck_off", "stuck_on", "false_report_off",
             "false_report_on", "concealed_stuck_off", "concealed_stuck_on")

    def __init__(self):
        self.mode = "normal"

    def configure(self, body):
        mode = body.get("mode")
        if mode not in self.modes:
            raise ValueError("invalid actuator fault")
        self.mode = mode

    def state(self, command):
        command = bool(command)
        actual = command
        if self.mode in ("stuck_off", "concealed_stuck_off"):
            actual = False
        elif self.mode in ("stuck_on", "concealed_stuck_on"):
            actual = True
        reported = actual
        if self.mode.startswith("concealed_"):
            reported = command
        elif self.mode == "false_report_off":
            reported = False
        elif self.mode == "false_report_on":
            reported = True
        return {"commanded": command, "actual": actual, "reported": reported,
                "mode": self.mode}
