import sys
import unittest
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "simulation"))
from faults import Sensor, Actuator
from world import Camera, Environment, Energy
from sim_http import management_guard


class FaultTests(unittest.TestCase):
    def test_sensor_bias_and_freeze(self):
        s = Sensor(20)
        s.configure({"mode": "bias", "bias": 10})
        s.update(25)
        self.assertEqual((s.actual, s.reported), (25, 35))
        s.configure({"mode": "frozen"})
        s.update(42)
        self.assertEqual((s.actual, s.reported), (42, 35))
        s.configure({"mode": "normal"})
        self.assertEqual(s.reported, 42)

    def test_actuator_concealed_failure(self):
        a = Actuator()
        a.configure({"mode": "concealed_stuck_off"})
        self.assertEqual(a.state(True), {"commanded": True, "actual": False,
                                         "reported": True, "mode": "concealed_stuck_off"})
        a.configure({"mode": "stuck_on"})
        self.assertTrue(a.state(False)["actual"])

    def test_camera_obstruction(self):
        c = Camera()
        c.configure({"mode": "normal", "people": 7})
        self.assertEqual(c.observe()["person_count"], 7)
        c.configure({"mode": "obstructed"})
        self.assertIsNone(c.observe()["person_count"])
        self.assertEqual(c.people, 7)
        self.assertNotIn("mode", c.observe())

    def test_camera_invalid(self):
        c = Camera()
        for value in (11, 2.5, True, float("nan")):
            with self.assertRaises(ValueError):
                c.configure({"people": value})

    def test_ventilation_failure(self):
        a, b = Environment(people=7), Environment(people=7)
        b.configure({"ventilation_mode": "stuck_off"})
        for _ in range(100):
            a.step(2)
            b.step(2)
        self.assertGreater(b.co2, a.co2)
        self.assertEqual(b.observe()["ventilation_speed_pct"], 0)

    def test_energy_bias_not_real_energy(self):
        a, b = Energy(), Energy()
        b.configure({"mode": "power_bias"})
        self.assertGreater(b.step(2, True, .5)["power_kw"], a.step(2, True, .5)["power_kw"])
        self.assertEqual(a.energy_kwh, b.energy_kwh)

    def test_management_guard(self):
        self.assertFalse(management_guard({}, "secret"))
        self.assertFalse(management_guard({"Authorization": "Bearer "}, ""))
        self.assertTrue(management_guard({"Authorization": "Bearer secret"}, "secret"))

    def test_modbus_command_and_report_separate(self):
        from device import DeviceStore
        a = Actuator()
        store = DeviceStore(a)
        store.setValues(5, 0, [True])
        self.assertTrue(store.command())
        a.configure({"mode": "stuck_off"})
        self.assertFalse(store.getValues(1, 0, 1)[0])
        self.assertTrue(store.command())
        a.configure({"mode": "concealed_stuck_off"})
        self.assertTrue(store.getValues(1, 0, 1)[0])
        self.assertFalse(a.state(store.command())["actual"])
