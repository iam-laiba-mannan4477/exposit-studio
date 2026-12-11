"""Pro upgrade 10: the final QC suite (exposit/qc_final.py) on small generated videos."""
import subprocess
import pytest
import skia
from exposit import config, qc_final as Q

FF = config.ffmpeg_exe()


def make(path, vsrc, af="sine=frequency=440:sample_rate=48000,volume=0.12", secs=6, size="1920x1080",
         extra_v=""):
    subprocess.run([FF, "-v", "error", "-y", "-f", "lavfi", "-i", f"{vsrc}{':' if '=' in vsrc else '='}size={size}:rate=30:duration={secs}",
                    "-f", "lavfi", "-i", f"{af},atrim=0:{secs}", *(["-vf", extra_v] if extra_v else []),
                    "-c:v", "libx264", "-pix_fmt", "yuv420p", "-crf", "20", "-c:a", "aac", "-ar", "48000",
                    "-af", "loudnorm=I=-14:TP=-1.5", "-movflags", "+faststart", "-shortest", str(path)], check=True)
    return path


@pytest.fixture(scope="module")
def calm(tmp_path_factory):
    return make(tmp_path_factory.mktemp("q") / "calm.mp4", "color=c=0xF7F1E3")


@pytest.fixture(scope="module")
def busy(tmp_path_factory):
    return make(tmp_path_factory.mktemp("q") / "busy.mp4", "testsrc2")


def test_spec_and_loudness(calm):
    assert Q.spec(calm)["ok"], Q.spec(calm)
    assert not Q.spec(calm, 1280, 720)["ok"]
    L = Q.loudness(calm)
    assert L["ok"], L


def test_quiet_audio_fails_loudness(tmp_path):
    q = make(tmp_path / "q.mp4", "color=c=black", af="sine=frequency=440:sample_rate=48000,volume=0.12", secs=4)
    subprocess.run([FF, "-v", "error", "-y", "-i", str(q), "-c:v", "copy", "-af", "volume=-15dB", "-c:a", "aac",
                    str(tmp_path / "quiet.mp4")], check=True)
    assert not Q.loudness(tmp_path / "quiet.mp4")["ok"]


def test_end_screen_calm_vs_busy(calm, busy):
    assert Q.end_screen(calm, last=4)["ok"]
    assert not Q.end_screen(busy, last=4)["ok"]


def test_banding_and_levels_report_numbers(calm):
    b = Q.banding_vmaf(calm, master=calm)
    assert b[0]["value"]["cambi_mean"] is not None and b[1]["value"]["vmaf_mean"] > 90
    assert Q.levels(calm)["value"]["frames"] > 0


def _thumb(path, fg, bg):
    s = skia.Surface(1280, 720); c = s.getCanvas(); c.clear(bg)
    c.drawString("SCALE OUT", 80, 420, skia.Font(skia.Typeface("Arial", skia.FontStyle.Bold()), 220), skia.Paint(AntiAlias=True, Color=fg))
    s.makeImageSnapshot().save(str(path), skia.kPNG)
    return path


def test_thumbnail_legibility(tmp_path):
    assert Q.thumbnail(_thumb(tmp_path / "good.png", 0xFF111111, 0xFFFFD43B))["ok"]
    assert not Q.thumbnail(_thumb(tmp_path / "bad.png", 0xFF9A9A9A, 0xFFA8A8A8))["ok"]


def test_report(calm):
    md = Q.report_md(Q.run(calm, long_form=True))
    assert "Final QC" in md and "end_screen" in md
