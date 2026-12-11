"""Pro upgrade 12: MP4 chapter markers, YouTube timestamps and the OpenTimelineIO export."""
import json, subprocess
import pytest
from exposit import compose, config, otio_export as OT

FF = config.ffmpeg_exe()
CH = [(0.0, "Cold open"), (12.0, "Containers vs VMs"), (25.0, "Docker vs Kubernetes")]


@pytest.fixture(scope="module")
def clip(tmp_path_factory):
    p = tmp_path_factory.mktemp("c") / "v.mp4"
    subprocess.run([FF, "-v", "error", "-y", "-f", "lavfi", "-i", "color=c=gray:size=320x180:rate=30:duration=40",
                    "-f", "lavfi", "-i", "sine=frequency=300:sample_rate=48000:duration=40",
                    "-c:v", "libx264", "-pix_fmt", "yuv420p", "-c:a", "aac", "-shortest", str(p)], check=True)
    return p


def test_youtube_rules_and_timestamps():
    assert compose.check_chapters(CH, 40) == []
    assert any("0:00" in e for e in compose.check_chapters(CH[1:], 40))
    assert any("minimum 10 s" in e for e in compose.check_chapters([(0, "a"), (5, "b"), (30, "c")], 40))
    assert compose.youtube_timestamps(CH) == "0:00 Cold open\n0:12 Containers vs VMs\n0:25 Docker vs Kubernetes"
    assert compose.youtube_timestamps([(3725, "x")]) == "1:02:05 x"


def test_chapters_are_written_into_the_mp4(clip, tmp_path):
    out = tmp_path / "with.mp4"
    compose.add_chapters(str(clip), CH, str(out))
    got = compose.read_chapters(str(out))
    assert [(round(t), n) for t, n in got] == [(0, "Cold open"), (12, "Containers vs VMs"), (25, "Docker vs Kubernetes")]
    assert abs(compose.probe(str(out))["duration"] - 40) < 0.2                    # stream copy: nothing re-encoded


def test_otio_structure(clip, tmp_path):
    tl = OT.write(tmp_path / "p.otio", 30, [(str(clip), 20.0), (str(clip), 20.0)],
                  {"voice": [(str(clip), 1.0, 10.0), (str(clip), 15.0, 20.0)], "music": [(str(clip), 0.0, 40.0)]},
                  CH, name="test")
    d = json.loads((tmp_path / "p.otio").read_text())
    assert d["OTIO_SCHEMA"] == "Timeline.1"
    kinds = [(t["name"], t["kind"]) for t in d["tracks"]["children"]]
    assert kinds == [("Video", "Video"), ("voice", "Audio"), ("music", "Audio")]
    voice = d["tracks"]["children"][1]["children"]
    assert [c["OTIO_SCHEMA"] for c in voice] == ["Gap.1", "Clip.2", "Gap.1", "Clip.2"]
    assert OT.duration(tl, 0) == 40.0 and OT.duration(tl, 1) == 35.0
    assert [m["name"] for m in d["tracks"]["children"][0]["markers"]] == [n for _, n in CH]
    assert d["tracks"]["children"][0]["children"][0]["media_references"]["DEFAULT_MEDIA"]["target_url"].startswith("file:///")
