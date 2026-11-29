"""icon/build_icons.py and the bundle icons it makes: installer/drthimble.icns (macOS) and
installer/drthimble.ico (Windows) from the day icon icon/drthimble-day.svg, and
installer/drthimble-night.icns and .ico from the painted logo icon/drthimble-logo.svg."""
import struct
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent


SETS = ["drthimble", "drthimble-night"]


@pytest.mark.parametrize("name", SETS)
def test_icns_is_an_icns(name):
    assert (ROOT / "installer" / f"{name}.icns").read_bytes()[:4] == b"icns"


@pytest.mark.parametrize("name", SETS)
def test_ico_holds_the_seven_sizes(name):
    data = (ROOT / "installer" / f"{name}.ico").read_bytes()
    assert struct.unpack("<HHH", data[:6]) == (0, 1, 7)

