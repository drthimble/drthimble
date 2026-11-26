"""icon/build_icons.py and the bundle icons it makes: installer/drthimble.icns (macOS) and
installer/drthimble.ico (Windows), both drawn from icon/drthimble-logo.svg."""
import importlib.util
import struct
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent


def test_icns_is_an_icns():
    assert (ROOT / "installer" / "drthimble.icns").read_bytes()[:4] == b"icns"


def test_ico_holds_the_seven_sizes():
    data = (ROOT / "installer" / "drthimble.ico").read_bytes()
    assert struct.unpack("<HHH", data[:6]) == (0, 1, 7)


def test_build_icons_draws_the_drthimble_logo():
    spec = importlib.util.spec_from_file_location("build_icons", ROOT / "icon" / "build_icons.py")
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    assert mod.LOGO == ROOT / "icon" / "drthimble-logo.svg"
    assert mod.ICNS == ROOT / "installer" / "drthimble.icns"
    assert mod.ICO == ROOT / "installer" / "drthimble.ico"
