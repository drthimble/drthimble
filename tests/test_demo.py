# tests/test_demo.py
"""demo/demo.sh, as far as it runs without the apps: what it stops and what it asks for."""
import subprocess
import sys
from pathlib import Path

import pytest

SCRIPT = Path(__file__).resolve().parent.parent / "demo" / "demo.sh"
pytestmark = pytest.mark.skipif(sys.platform == "win32", reason="demo.sh is for macOS and Linux")


def _demo(demo_dir: Path, *args: str) -> subprocess.CompletedProcess:
    return subprocess.run(["/bin/bash", str(SCRIPT), *args], capture_output=True, text=True, timeout=60,
                          env={"PATH": "/usr/bin:/bin", "DEMO_DIR": str(demo_dir)}, check=False)


def test_stop_goes_on_after_a_process_that_is_gone(tmp_path):
    run = tmp_path / "run"
    run.mkdir()
    gone = subprocess.Popen(["/bin/sleep", "0"])
    gone.wait()
    alive = subprocess.Popen(["/bin/sleep", "60"])
    try:
        # In the order of the glob: the dead one first.
        (run / "a.pid").write_text(f"{gone.pid}\n")
        (run / "b.pid").write_text(f"{alive.pid}\n")
        out = _demo(tmp_path, "stop")
        assert out.returncode == 0, out.stderr
        assert alive.wait(timeout=5) != 0
        assert list(run.iterdir()) == []
    finally:
        alive.kill()
        alive.wait()


def test_stop_without_anything_running(tmp_path):
    out = _demo(tmp_path, "stop")
    assert (out.returncode, out.stderr) == (0, "")


def test_start_colliculus_alone_asks_for_a_spine_toml(tmp_path):
    out = _demo(tmp_path, "start", "colliculus")
    assert out.returncode == 2
    assert "SPINE_TOML" in out.stderr
