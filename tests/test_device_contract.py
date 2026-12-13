import json
from pathlib import Path
import sys
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'simulation'))
try:
    from device import encode_signed
except ModuleNotFoundError as e:
    if e.name not in ('pymodbus', 'pymodbus.datastore', 'pymodbus.server'):
        raise
    encode_signed = None


@unittest.skipUnless(encode_signed is not None, "requires pymodbus==3.11.2")
class DeviceEncodingTests(unittest.TestCase):
    def test_signed_fixed_point(self):
        self.assertEqual(encode_signed(21.5, 100), 2150)
        self.assertEqual(encode_signed(-0.45, 100), 65536 - 45)

    def test_reject_out_of_range(self):
        with self.assertRaises(ValueError):
            encode_signed(400, 100)

    def test_reject_non_finite(self):
        with self.assertRaises(ValueError):
            encode_signed(float('nan'), 100)


class AccelerometerContractTests(unittest.TestCase):
    def test_accelerometer_example(self):
        path = Path(__file__).resolve().parents[1] / 'contracts/accelerometer-example.json'
        payload = json.loads(path.read_text())
        self.assertTrue(all(isinstance(payload[key], (int, float)) for key in ('x', 'y', 'z')))
