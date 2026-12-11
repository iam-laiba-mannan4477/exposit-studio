"""OpenTimelineIO export (pro upgrade 12, 2026-12-11): the finished production as an editable timeline, so the owner
can hand-tweak it in Kdenlive, DaVinci Resolve or any other OTIO-capable editor. The .otio JSON is written by hand
from the documented schema (no dependency; OpenTimelineIO is Apache-2.0 if we ever want the library):

  Timeline.1 > Stack.1 > Track.1 (kind "Video": the scene clips in order, Gap.1 for holes)
                       > Track.1 (kind "Audio") per stem: voice, music, sfx (clips placed with gaps)
  Marker.2 on the video track for every chapter; metadata.exposit carries the production id and the chapter list.

write(out, fps, video=[(path, seconds)], audio={"voice": [(path, start, seconds)], ...}, chapters=[(t, title)],
      name="...") -> the dict that was written. Media paths are written as file:// URLs (absolute).
"""
from __future__ import annotations
import json
from pathlib import Path


def _rt(seconds: float, fps: float) -> dict:
    return {"OTIO_SCHEMA": "RationalTime.1", "rate": float(fps), "value": float(round(seconds * fps))}


def _range(start: float, dur: float, fps: float) -> dict:
    return {"OTIO_SCHEMA": "TimeRange.1", "start_time": _rt(start, fps), "duration": _rt(dur, fps)}


def _ref(path: str, dur: float, fps: float) -> dict:
    return {"OTIO_SCHEMA": "ExternalReference.1", "target_url": Path(path).resolve().as_uri(),
            "available_range": _range(0.0, dur, fps), "metadata": {}, "name": ""}


def _clip(path: str, dur: float, fps: float, name: str | None = None) -> dict:
    return {"OTIO_SCHEMA": "Clip.2", "name": name or Path(path).stem, "source_range": _range(0.0, dur, fps),
            "media_references": {"DEFAULT_MEDIA": _ref(path, dur, fps)}, "active_media_reference_key": "DEFAULT_MEDIA",
            "effects": [], "markers": [], "enabled": True, "metadata": {}}


def _gap(dur: float, fps: float) -> dict:
    return {"OTIO_SCHEMA": "Gap.1", "name": "", "source_range": _range(0.0, dur, fps), "effects": [], "markers": [],
            "enabled": True, "metadata": {}}


def _track(name: str, kind: str, children: list, markers: list | None = None) -> dict:
    return {"OTIO_SCHEMA": "Track.1", "name": name, "kind": kind, "children": children, "source_range": None,
            "effects": [], "markers": markers or [], "enabled": True, "metadata": {}}


def _marker(t: float, name: str, fps: float) -> dict:
    return {"OTIO_SCHEMA": "Marker.2", "name": name, "marked_range": _range(t, 0.0, fps), "color": "RED",
            "comment": "", "metadata": {}}


def write(out, fps: float, video: list[tuple[str, float]], audio: dict | None = None,
          chapters: list[tuple[float, str]] | None = None, name: str = "Exposit production", meta: dict | None = None) -> dict:
    vclips = [_clip(p, d, fps) for p, d in video]
    vmarkers = [_marker(t, n, fps) for t, n in sorted(chapters or [])]
    tracks = [_track("Video", "Video", vclips, vmarkers)]
    for stem, items in (audio or {}).items():
        kids, cur = [], 0.0
        for p, start, dur in sorted(items, key=lambda x: x[1]):
            if start > cur + 1e-6:
                kids.append(_gap(start - cur, fps))
            kids.append(_clip(p, dur, fps))
            cur = start + dur
        tracks.append(_track(stem, "Audio", kids))
    tl = {"OTIO_SCHEMA": "Timeline.1", "name": name, "global_start_time": None,
          "metadata": {"exposit": dict(meta or {}, chapters=[{"t": t, "title": n} for t, n in sorted(chapters or [])])},
          "tracks": {"OTIO_SCHEMA": "Stack.1", "name": "tracks", "children": tracks, "source_range": None,
                     "effects": [], "markers": [], "enabled": True, "metadata": {}}}
    Path(out).write_text(json.dumps(tl, indent=2), encoding="utf-8")
    return tl


def duration(tl: dict, track: int = 0) -> float:
    """Total length of one track in seconds (for checks)."""
    t = tl["tracks"]["children"][track]
    return sum(c["source_range"]["duration"]["value"] / c["source_range"]["duration"]["rate"] for c in t["children"])
