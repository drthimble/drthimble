"""icon/build_icons.py and the bundle icons it makes: installer/drthimble.icns (macOS) and
installer/drthimble.ico (Windows), both drawn from the day icon icon/day/drthimble-day.svg."""
import struct
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent


def test_icns_is_an_icns():
    assert (ROOT / "installer" / "drthimble.icns").read_bytes()[:4] == b"icns"


def test_ico_holds_the_seven_sizes():
    data = (ROOT / "installer" / "drthimble.ico").read_bytes()
    assert struct.unpack("<HHH", data[:6]) == (0, 1, 7)

