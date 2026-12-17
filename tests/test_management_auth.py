import sys
import unittest
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "simulation"))
from sim_http import management_guard

class ManagementAuthTests(unittest.TestCase):
    def test_local_tokenless_mode(self):
        self.assertTrue(management_guard({}, ""))
    def test_configured_token_still_enforced(self):
        self.assertFalse(management_guard({}, "example"))
        self.assertFalse(management_guard({"Authorization": "Bearer wrong"}, "example"))
        self.assertTrue(management_guard({"Authorization": "Bearer example"}, "example"))
