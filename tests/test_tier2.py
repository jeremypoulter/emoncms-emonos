"""emonos module against real emoncms (tier 2). Needs docker; opt in with HARNESS_TIER2=1.

The fake supervisor runs on the test host and talks to the container through a bind-mounted
socket directory, as on a device. The supervisor reaches emoncms's session check through the
published web port. It runs as root here so it may chown its socket to www-data's gid (33).
"""
import os
import sys
import tempfile
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.environ.get("HARNESS_LIB", os.path.join(HERE, "..", "..", "emoncms-docker", "harness", "lib")))
sys.path.insert(0, os.path.join(HERE, "fakes"))
from harness import RealHost, wait_for  # noqa: E402
from supervisor import FakeSupervisor  # noqa: E402

MODULE_DIR = os.path.join(HERE, "..", "emonos")


@unittest.skipUnless(os.environ.get("HARNESS_TIER2"), "set HARNESS_TIER2=1 (needs docker)")
class Tier2(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.run_dir = tempfile.mkdtemp(prefix="run-emonos-")
        os.chmod(cls.run_dir, 0o755)
        cls.host = RealHost(MODULE_DIR, "emonos", volumes=["%s:/run/emonos" % cls.run_dir]).__enter__()
        # emoncms in the container finds the socket at its default path /run/emonos/supervisor.sock
        cls.sup = FakeSupervisor("http://127.0.0.1:%d/emonos/session" % cls.host.port,
                                 os.path.join(cls.run_dir, "supervisor.sock"), peer_uid=33).__enter__()

    @classmethod
    def tearDownClass(cls):
        cls.sup.__exit__()
        cls.host.__exit__()

    def test_admin_page_and_status(self):
        status, html = self.host.get("/emonos/info", "admin")
        self.assertEqual(status, 200, html[:300])
        self.assertIn("EmonOS system", html)
        status, body = self.host.get_json("/emonos/status", "admin")
        self.assertTrue(body["available"], self.host.logs())

    def test_menu_shows_for_admin_only(self):
        entry = self.host.menu("admin")["setup"]["l2"]["emonos"]
        self.assertEqual(sorted(entry["l3"]), ["info", "power"])
        self.assertNotIn("emonos", self.host.menu("user")["setup"]["l2"])

    def test_admin_power_action_passes_the_real_cookie_check(self):
        status, body = self.host.post_json("/emonos/do/restart-app", "admin", {"service": "redis"})
        self.assertTrue(body["success"], (body, self.sup.log_text()))
        self.assertTrue(any(c.startswith("docker restart") for c in self.sup.calls()))

    def test_non_admin_and_anonymous_are_refused(self):
        for role in ("user", "anon"):
            status, text = self.host.post("/emonos/do/reboot", role)
            self.assertNotIn('"success":true', text.replace(" ", ""), role)
        self.assertFalse([c for c in self.sup.calls() if "reboot" in c])

    def test_power_action_does_not_hit_the_session_lock(self):
        import time
        start = time.monotonic()
        self.host.post_json("/emonos/do/restart-app", "admin", {"service": "web"})
        # Latency guard only: this image's session handler does not contend on the lock (verified by
        # removing session_write_close), so it catches a regression only if that changes.
        self.assertLess(time.monotonic() - start, 8)


    def test_screenshots(self):
        """Playwright screenshots of each page as admin, saved to $HARNESS_SHOTS (default tests/screenshots)."""
        import shutil, subprocess
        if not shutil.which("node"):
            self.skipTest("node not installed")
        out = os.environ.get("HARNESS_SHOTS", os.path.join(HERE, "screenshots"))
        os.makedirs(out, exist_ok=True)
        pages = ["/emonos/info", "/emonos/power"]
        result = subprocess.run(["node", os.path.join(HERE, "screenshots.js"), self.host.base,
                                 self.host.cookies["admin"], out] + pages, capture_output=True, text=True)
        self.assertEqual(result.returncode, 0, result.stderr)
        for page in pages:
            self.assertTrue(os.path.getsize(os.path.join(out, page.strip("/").replace("/", "-") + ".png")) > 5000)


if __name__ == "__main__":
    unittest.main()
