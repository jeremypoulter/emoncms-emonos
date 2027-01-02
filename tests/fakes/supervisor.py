"""Start the real EmonOS supervisor against fake host commands.

The supervisor package comes from a checkout of jeremypoulter/EmonOS (env EMONOS_SUPERVISOR_SRC,
the common/supervisor directory). Only its stdlib is used; nothing touches the host because
`docker`, `systemctl` and `rauc` resolve to tests/fakes/bin, which log their calls.
"""
import os
import subprocess
import sys
import tempfile

HERE = os.path.dirname(os.path.abspath(__file__))


def supervisor_src():
    src = os.environ.get("EMONOS_SUPERVISOR_SRC") or os.path.join(HERE, "..", "..", "..", "EmonOS", "common", "supervisor")
    if not os.path.isdir(os.path.join(src, "emonos_supervisor")):
        raise RuntimeError("set EMONOS_SUPERVISOR_SRC to EmonOS/common/supervisor (got %s)" % src)
    return os.path.abspath(src)


class FakeSupervisor:
    def __init__(self, session_url, socket_path, peer_uid=None):
        self.session_url, self.socket = session_url, socket_path
        self.peer_uid = os.getuid() if peer_uid is None else peer_uid

    def __enter__(self):
        self.dir = tempfile.mkdtemp(prefix="fakesup-")
        self.log = os.path.join(self.dir, "calls.log")
        open(self.log, "w").close()
        env = dict(os.environ, PATH=os.path.join(HERE, "bin") + os.pathsep + os.environ["PATH"],
                   FAKE_LOG=self.log, PYTHONPATH=supervisor_src())
        self.proc = subprocess.Popen(
            [sys.executable, "-m", "emonos_supervisor", "--socket", self.socket,
             "--token-file", os.path.join(self.dir, "token"), "--peer-uid", str(self.peer_uid),
             "--session-url", self.session_url],
            env=env, stdout=subprocess.DEVNULL, stderr=open(os.path.join(self.dir, "supervisor.log"), "w"))
        import time
        for _ in range(100):
            if os.path.exists(self.socket):
                return self
            time.sleep(0.1)
        self.stop()  # __exit__ is not called when __enter__ raises
        raise RuntimeError("fake supervisor did not start:\n" + self.log_text())

    def log_text(self):
        with open(os.path.join(self.dir, "supervisor.log")) as f:
            return f.read()

    def calls(self):
        with open(self.log) as f:
            return f.read().splitlines()

    def stop(self):
        self.proc.terminate()
        try:
            self.proc.wait(5)
        except subprocess.TimeoutExpired:
            self.proc.kill()
            self.proc.wait()

    def __exit__(self, *exc):
        self.stop()
