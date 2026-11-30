"""The rolling-midnight globe (globe3d + params.midnight): the region chip follows the Earth's rotation.

For every chip change, the region's centroid longitude must be within +/- 10 degrees of the midnight line, and the
chips must appear in order New Zealand -> Australia -> Japan -> Middle East -> Europe -> Americas. Checked on a
linear rotation like the one Blender renders and, when a rendered shot is present, on Blender's own evaluated
rotation (anchors.json "progress")."""
import json
from pathlib import Path

import pytest

from exposit.render import midnight

ROOT = Path(__file__).resolve().parents[1]
BOARD = ROOT / "docs" / "plans" / "gta-launch" / "board.json"
ORDER = ["New Zealand", "Australia & Japan", "Middle East", "Europe", "Americas"]


def _M():
    sc = next(s for s in json.loads(BOARD.read_text(encoding="utf-8"))["scenes"] if s["id"] == "s5")
    return sc["params"]["midnight"]


def chip_changes(M, progress):
    """(frame, region index) every time the chip shows a new region."""
    out, last = [], -1
    for f, p in enumerate(progress):
        ri = midnight.region_index(M, p)
        if ri >= 0 and ri != last:
            out.append((f, ri))
        if ri >= 0:
            last = ri
    return out


def check(M, progress):
    ch = chip_changes(M, progress)
    assert [M["regions"][ri][0] for _, ri in ch] == ORDER
    for f, ri in ch:
        name, lon, _ = M["regions"][ri]
        assert abs(lon - midnight.line_lon(M, progress[f])) <= 10.0, (name, f)


def test_chip_sync_linear_rotation():
    M = _M()
    for frames in (150, 221, 300):                           # any length the scene may get
        check(M, [i / (frames - 1) for i in range(frames)])


def test_no_chip_over_the_atlantic():
    M = _M()
    p = (M["start_lon"] - (-40.0)) / M["turn"]              # the line at 40 W: open ocean
    assert midnight.region_index(M, p) == -1
    assert midnight.unlocked(M, p) == 4                      # Europe and everything east of it are unlocked


def test_chip_sync_rendered_shot():
    shots = sorted((ROOT / "data" / "productions").glob("*/shots/s5/3d/*/anchors.json"), key=lambda q: q.stat().st_mtime)
    shots = [s for s in shots if "sil_00" in json.loads(s.read_text())["anchors"]]
    if not shots:
        pytest.skip("no rendered rolling-midnight shot")
    check(_M(), json.loads(shots[-1].read_text())["progress"])


def test_utc_clock_follows_the_line_longitude():
    M = _M()
    for p in (0.0, 0.3, 0.7, 1.0):                         # midnight at longitude L is (180 - L) / 15 h after 12:00 UTC
        lon = midnight.line_lon(M, p)
        assert abs(midnight.utc_hours(M, p) - (12 + (180 - lon) / 15)) < 1e-9
    assert midnight.utc_label(M, (M["start_lon"] - 0.0) / M["turn"]) == ("00:00", True)     # Greenwich midnight
    assert midnight.utc_label(M, (M["start_lon"] + 75.0) / M["turn"])[0] == "05:00"           # 75 W
