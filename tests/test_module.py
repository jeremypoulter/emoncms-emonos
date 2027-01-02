"""emonos module tests against the mock emoncms host (tier 1).

    EMONOS_SUPERVISOR_SRC=../EmonOS/common/supervisor \
    HARNESS_LIB=../emoncms-docker/harness/lib python3 -m unittest discover -s tests -v
"""
import os
import sys
import tempfile
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.environ.get("HARNESS_LIB", os.path.join(HERE, "..", "..", "emoncms-docker", "harness", "lib")))
sys.path.insert(0, os.path.join(HERE, "fakes"))
from harness import MockHost, free_port, wait_for  # noqa: E402
from supervisor import FakeSupervisor  # noqa: E402

MODULE_DIR = os.path.join(HERE, "..", "emonos")


class Env:
    """Mock host plus fake supervisor. The supervisor calls the host back to validate sessions,
    so both ports/paths are chosen before either starts."""

    def __init__(self, with_supervisor=True):
        self.with_supervisor = with_supervisor

    def __enter__(self):
        port = free_port()
        sockdir = tempfile.mkdtemp(prefix="sock-")
        sock = os.path.join(sockdir, "supervisor.sock")
        self.host = MockHost(MODULE_DIR, "emonos", {"EMONOS_SUPERVISOR_SOCKET": sock}, port=port).__enter__()
        self.sup = None
        if self.with_supervisor:
            self.sup = FakeSupervisor("http://127.0.0.1:%d/emonos/session" % port, sock).__enter__()
        return self

    def __exit__(self, *exc):
        if self.sup:
            self.sup.__exit__()
        self.host.__exit__()


class Tier1(unittest.TestCase):
    def test_menu_is_admin_only(self):
        with Env(False) as e:
            menu = e.host.menu("admin")["setup"]["l2"]["emonos"]
            self.assertEqual(menu["href"], "emonos")
            self.assertEqual(sorted(menu["l3"]), ["info", "power"])
            self.assertEqual(e.host.menu("user"), [])
            self.assertEqual(e.host.menu("anon"), [])

    def test_status_returns_supervisor_data(self):
        with Env() as e:
            status, body = e.host.get_json("/emonos/status", "admin")
            self.assertEqual(status, 200)
            self.assertTrue(body["available"])
            self.assertIn("hostname", body["info"])
            self.assertEqual(body["rauc.status"]["booted"], "A")
            self.assertTrue(body["app.status"]["healthy"])

    def test_pages_render_for_admin_and_refuse_others(self):
        with Env() as e:
            for page in ("info", "power"):
                status, html = e.host.get("/emonos/" + page, "admin")
                self.assertEqual(status, 200)
                self.assertIn("<h3>", html)
                self.assertNotIn("<h3>", e.host.get("/emonos/" + page, "user")[1])
                self.assertNotIn("<h3>", e.host.get("/emonos/" + page, "anon")[1])

    def test_admin_power_action_reaches_the_host_command(self):
        with Env() as e:
            status, body = e.host.post_json("/emonos/do/reboot", "admin")
            self.assertEqual((status, body["success"]), (200, True))
            self.assertTrue(wait_for(lambda: "systemctl reboot" in e.sup.calls(), 6))

    def test_container_restart_and_bad_service(self):
        with Env() as e:
            ok = e.host.post_json("/emonos/do/restart-app", "admin", {"service": "redis"})[1]
            self.assertTrue(ok["success"])
            self.assertTrue(any(c.startswith("docker restart") for c in e.sup.calls()))
            bad = e.host.post_json("/emonos/do/restart-app", "admin", {"service": "rm -rf"})[1]
            self.assertFalse(bad["success"])

    def test_non_admin_cannot_power_off_and_nothing_is_called(self):
        with Env() as e:
            for role in ("user", "anon"):
                self.assertNotIn("success", e.host.post("/emonos/do/reboot", role)[1])
            self.assertFalse([c for c in e.sup.calls() if c.startswith("systemctl reboot")])

    def test_forged_cookie_straight_to_the_supervisor_is_refused(self):
        import http.client, socket, json

        class Unix(http.client.HTTPConnection):
            def __init__(self, path):
                super().__init__("localhost"); self.path = path
            def connect(self):
                self.sock = socket.socket(socket.AF_UNIX); self.sock.connect(self.path)

        with Env() as e:
            for cookie in ("mockrole=user", "mockrole=anon", "junk"):
                c = Unix(e.sup.socket)
                c.request("POST", "/v1/operations/system.reboot", "{}", {"X-Emoncms-Cookie": cookie})
                self.assertEqual(c.getresponse().status, 403)
            self.assertFalse([c for c in e.sup.calls() if c.startswith("systemctl reboot")])

    def test_power_action_is_fast(self):
        import time
        with Env() as e:
            start = time.monotonic()
            status, body = e.host.post_json("/emonos/do/restart-app", "admin", {"service": "web"})
            self.assertEqual((status, body["success"]), (200, True))
            self.assertLess(time.monotonic() - start, 5)

    def test_power_action_without_the_ajax_header_is_refused(self):
        with Env() as e:
            status, text = e.host.post("/emonos/do/reboot", "admin", headers={"X-Requested-With": ""})
            self.assertIn("X-Requested-With", text)
            self.assertFalse([c for c in e.sup.calls() if "reboot" in c])

    def test_degrades_when_supervisor_is_down(self):
        with Env() as e:
            e.sup.stop()
            status, body = e.host.get_json("/emonos/status", "admin")
            self.assertEqual(status, 200)
            self.assertFalse(body["available"])
            self.assertFalse(e.host.post_json("/emonos/do/reboot", "admin")[1]["success"])


if __name__ == "__main__":
    unittest.main()
