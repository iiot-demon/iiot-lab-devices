import sys
import unittest
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "simulation"))
from physics import Tank


class TankTests(unittest.TestCase):
    def test_heater_increases_temperature(self):
        tank = Tank()
        tank.step(1.0, heater=True, inlet_valve=False)
        self.assertGreater(tank.temperature_c, 20.0)

    def test_valve_raises_level(self):
        tank = Tank()
        tank.step(1.0, heater=False, inlet_valve=True)
        self.assertGreater(tank.water_level_pct, 30.0)

    def test_temperature_cools_without_heater(self):
        tank = Tank(temperature_c=60)
        tank.step(1.0, heater=False, inlet_valve=False)
        self.assertLess(tank.temperature_c, 60.0)

    def test_level_is_bounded(self):
        tank = Tank(water_level_pct=99.9)
        tank.step(20, heater=False, inlet_valve=True)
        self.assertEqual(tank.water_level_pct, 100.0)


if __name__ == "__main__":
    unittest.main()
