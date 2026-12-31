import json, os, sys, unittest
from unittest import mock
sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
import hc_ping

class FakeResp:
    def read(self): return b"OK"
    def __enter__(self): return self
    def __exit__(self, *a): pass

class TestPing(unittest.TestCase):
    def setUp(self):
        self.pings = os.path.join(os.path.dirname(__file__), "pings.json")
        json.dump({"job-a": "https://hc-ping.com/example/"}, open(self.pings, "w"))
        hc_ping.PINGS = self.pings
    def tearDown(self): os.unlink(self.pings)
    def test_url_routing(self):
        self.assertEqual(hc_ping.ping_url("job-a"), "https://hc-ping.com/example/")
        self.assertEqual(hc_ping.ping_url("job-a", "start"),
                         "https://hc-ping.com/example/start")
        self.assertEqual(hc_ping.ping_url("job-a", "fail"),
                         "https://hc-ping.com/example/fail")
        self.assertIsNone(hc_ping.ping_url("unknown-job"))
    def test_main_pings_and_silent_fail(self):
        with mock.patch("urllib.request.urlopen", return_value=FakeResp()) as m:
            self.assertEqual(hc_ping.main(["job-a"]), 0)
            self.assertEqual(m.call_count, 1)
        with mock.patch("urllib.request.urlopen", side_effect=OSError("down")):
            self.assertEqual(hc_ping.main(["job-a", "fail"]), 0)  # never fails job
        self.assertEqual(hc_ping.main(["not-wired"]), 0)
        self.assertEqual(hc_ping.main([]), 2)

if __name__ == "__main__":
    unittest.main()
