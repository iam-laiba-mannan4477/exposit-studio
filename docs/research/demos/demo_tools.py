"""Helpers for the pro-upgrade before/after demo clips (docs/research/demos/). Small and CPU-light: 960x540, 30 fps.
  card(title, lines) -> PNG bytes of a plain title card (skia)
  audio_ab(before_wav, after_wav, out_mp4, title, notes) -> "BEFORE" card + audio, then "AFTER" card + audio
  frames_ab(before_frames_fn, after_frames_fn, seconds, out_mp4, title) -> two silent clips side by side in time"""
import subprocess, sys, tempfile
from pathlib import Path
import numpy as np, skia, soundfile as sf
R = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(R))
from exposit import config

W, H, FPS = 960, 540, 30
FF = config.ffmpeg_exe()


def _font(size, bold=True):
    return skia.Font(skia.Typeface("Arial", skia.FontStyle.Bold() if bold else skia.FontStyle.Normal()), size)


def card(title, lines=(), tag=None, color=0xFF2F6FEB):
    s = skia.Surface(W, H)
    c = s.getCanvas()
    c.clear(0xFFF7F1E3)
    p = skia.Paint(AntiAlias=True, Color=0xFF1B1A17)
    if tag:
        c.drawRoundRect(skia.Rect.MakeXYWH(60, 60, 220, 70), 18, 18, skia.Paint(AntiAlias=True, Color=color))
        c.drawString(tag, 84, 112, _font(44), skia.Paint(AntiAlias=True, Color=0xFFFFFFFF))
    c.drawString(title, 60, 210, _font(40), p)
    for i, l in enumerate(lines):
        c.drawString(l, 60, 280 + 44 * i, _font(28, False), p)
    return bytes(s.makeImageSnapshot().encodeToData(skia.kPNG, 90))


def _still_clip(png, wav, out):
    subprocess.run([FF, "-v", "error", "-y", "-loop", "1", "-framerate", str(FPS), "-i", str(png), "-i", str(wav),
                    "-c:v", "libx264", "-tune", "stillimage", "-pix_fmt", "yuv420p", "-c:a", "aac", "-b:a", "160k",
                    "-ar", "48000", "-shortest", str(out)], check=True)


def audio_ab(before_wav, after_wav, out_mp4, title, notes_before=(), notes_after=()):
    with tempfile.TemporaryDirectory() as d:
        d = Path(d)
        parts = []
        for k, (wav, tag, notes, col) in enumerate(((before_wav, "BEFORE", notes_before, 0xFF8A8A8A),
                                                    (after_wav, "AFTER", notes_after, 0xFF2FA84F))):
            png = d / f"c{k}.png"
            png.write_bytes(card(title, notes, tag, col))
            a, sr = sf.read(str(wav), dtype="float32")
            pad = np.zeros((int(0.6 * sr),) + a.shape[1:], np.float32)
            w2 = d / f"a{k}.wav"
            sf.write(str(w2), np.concatenate([pad, a, pad]), sr)
            mp = d / f"p{k}.mp4"
            _still_clip(png, w2, mp)
            parts.append(mp)
        lst = d / "l.txt"
        lst.write_text("".join(f"file '{p.as_posix()}'\n" for p in parts))
        subprocess.run([FF, "-v", "error", "-y", "-f", "concat", "-safe", "0", "-i", str(lst), "-c", "copy", str(out_mp4)], check=True)
    return out_mp4


def frames_ab(draw_before, draw_after, seconds, out_mp4, title, notes_before=(), notes_after=(), audio=None):
    """draw_x(canvas, t) draws one 960x540 frame. Writes BEFORE then AFTER (each preceded by a 1.2 s card)."""
    with tempfile.TemporaryDirectory() as d:
        d = Path(d)
        p = subprocess.Popen([FF, "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "bgra" if skia.kN32_ColorType == skia.kBGRA_8888_ColorType else "rgba", "-s", f"{W}x{H}", "-r", str(FPS),
                              "-i", "-", "-c:v", "libx264", "-pix_fmt", "yuv420p", "-crf", "20", str(d / "v.mp4")], stdin=subprocess.PIPE)
        for tag, draw, notes, col in (("BEFORE", draw_before, notes_before, 0xFF8A8A8A), ("AFTER", draw_after, notes_after, 0xFF2FA84F)):
            cimg = skia.Image.MakeFromEncoded(skia.Data.MakeWithCopy(card(title, notes, tag, col)))
            for f in range(int(1.2 * FPS)):
                s = skia.Surface(W, H); s.getCanvas().drawImage(cimg, 0, 0)
                p.stdin.write(s.makeImageSnapshot().tobytes())
            for f in range(int(seconds * FPS)):
                s = skia.Surface(W, H)
                c = s.getCanvas(); c.clear(0xFFF7F1E3)
                draw(c, f / FPS)
                c.drawString(tag, 20, 40, _font(26), skia.Paint(AntiAlias=True, Color=col))
                p.stdin.write(s.makeImageSnapshot().tobytes())
        p.stdin.close(); p.wait()
        if audio:
            subprocess.run([FF, "-v", "error", "-y", "-i", str(d / "v.mp4"), "-i", str(audio), "-c:v", "copy", "-c:a", "aac",
                            "-shortest", str(out_mp4)], check=True)
        else:
            Path(out_mp4).write_bytes((d / "v.mp4").read_bytes())
    return out_mp4
