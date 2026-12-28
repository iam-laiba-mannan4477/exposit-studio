"""Cover image written with every export."""
import io

import pytest

from PIL import Image

from conftest import example
from exposit import cli, director, qc_final, store
from exposit.render import design, engine, thumbs


def _cover(portrait, visual=True):
    board = example("board.json")["scenes"]
    vis = next(s for s in board if s["treatment"] in ("iconflow", "cards"))
    tm = {"duration": 6.0, "sentences": [], "words": []}
    design.TEXT_LOG = []
    try:
        png = engine.render_cover("noir-network", "Where tech makes sense.", "TechHub", (vis, tm) if visual else None,
                                  portrait, "TechHub")
        return png, design.TEXT_LOG
    finally:
        design.TEXT_LOG = None


def test_portrait_cover_keeps_its_content_in_the_safe_area():
    png, log = _cover(True)
    assert Image.open(io.BytesIO(png)).size == (1080, 1920)
    texts = [t["text"] for t in log]
    assert "TechHub" in texts and any("Where tech" in t or "makes sense" in t for t in texts)
    for t in log:
        assert 240 <= t["rect"][1] and t["rect"][3] <= 1680, (t["text"], t["rect"])


def test_landscape_cover_and_cover_without_a_visual():
    png, _ = _cover(False)
    assert Image.open(io.BytesIO(png)).size == (1920, 1080)
    png, log = _cover(True, visual=False)
    assert Image.open(io.BytesIO(png)).size == (1080, 1920) and log


def test_export_writes_cover_png(client):
    pid = cli.create_from_example(fmt="9:16")
    rs = director.render_settings(pid)
    out = director.write_cover(pid, rs, {"scenes": []})
    assert out.name == "cover.png" and out.exists()
    assert Image.open(out).size == (1080, 1920)


def test_export_tab_lists_cover_png_for_download(client):
    pid = cli.create_from_example(fmt="9:16")
    director.write_cover(pid, director.render_settings(pid), {"scenes": []})
    names = [f["name"] for f in client.get(f"/api/productions/{pid}").json()["exports"]]
    assert "cover.png" in names
    r = client.get(f"/api/productions/{pid}/file/cover.png")
    assert r.status_code == 200 and r.content[:4] == b"\x89PNG"


def test_regenerate_cover_uses_the_cover_headline(client):
    pid = cli.create_from_example(fmt="9:16")
    assert client.put(f"/api/productions/{pid}/brief", json={"cover_headline": "Where tech makes sense."}).status_code == 200
    from exposit.render import design
    design.TEXT_LOG = []
    try:
        r = client.post(f"/api/productions/{pid}/cover")
        texts = " ".join(t["text"] for t in design.TEXT_LOG)
    finally:
        design.TEXT_LOG = None
    assert r.status_code == 200 and r.json()["name"] == "cover.png"
    assert "makes sense." in texts and "HTTP request" not in texts.split("makes sense.")[0][-40:]
    assert "cover.png" in [f["name"] for f in client.get(f"/api/productions/{pid}").json()["exports"]]


# ---------------------------------------------------------------- the designed cover (render/thumbs.py, no Blender)
def _spec(size, target="youtube"):
    return {"words": [["AI", "white"], ["AGENTS", "orange"]], "size": size, "target": target,
            "objects": [{"kind": "app", "label": "app"}, {"kind": "agent", "label": "agent"}, {"kind": "tools", "label": "tools"}]}


def _scene(spec):
    """A stand-in for the Blender frame: a dark picture and three object boxes under the headline."""
    w, h = spec["size"]
    y0, y1 = (800, 1400) if h > w else (260, 540)
    boxes = {k: [w * x, y0, w * (x + 0.2), y1] for k, x in (("app", 0.05), ("agent", 0.38), ("tools", 0.7))}
    return Image.new("RGB", (w, h), (8, 12, 24)), {"boxes": boxes, "links": []}


@pytest.mark.parametrize("size", [[1280, 720], [1080, 1920]])
def test_designed_thumbnail_passes_its_checks(tmp_path, size):
    spec = thumbs.clean_spec(_spec(size))
    img, meta = thumbs.compose(spec, *_scene(spec))
    img.save(tmp_path / "t.png", optimize=True)
    check = qc_final.thumbnail_click(tmp_path / "t.png", meta)
    assert check["ok"], check["value"]


@pytest.mark.parametrize("fault", ["corner", "headline"])
def test_thumbnail_check_fails_on_a_bad_layout(tmp_path, fault):
    spec = thumbs.clean_spec(_spec([1280, 720]))
    img, meta = thumbs.compose(spec, *_scene(spec))
    img.save(tmp_path / "t.png")
    if fault == "corner":
        meta["brand"]["box"] = [1100, 660, 1270, 710]
    else:
        meta["objects"][1] = [500, 60, 800, 400]
    assert not qc_final.thumbnail_click(tmp_path / "t.png", meta)["ok"]


def test_thumbnail_spec_rules():
    spec = thumbs.clean_spec(thumbs.spec_for({}, "How an HTTP request works", True, "youtube"))
    assert [w for w, _ in spec["words"]] == ["HTTP", "REQUEST", "WORKS"] and spec["size"] == [1080, 1920]
    for bad in (dict(words=[["ONE TWO THREE FOUR", "white"]]), dict(objects=[{"kind": "app"}]), dict(variant="top")):
        with pytest.raises(ValueError):
            thumbs.clean_spec(dict(_spec([1280, 720]), **bad))


@pytest.mark.parametrize("portrait", [False, True])
def test_arrows_follow_the_objects(portrait):
    spec = thumbs.clean_spec(_spec([1080, 1920] if portrait else [1280, 720]))
    args = thumbs.scene_args(spec)
    assert [l["color"] for l in args["links"]] == ["orange", "orange"]      # no data object, so no blue line
    assert {o["kind"] for o in args["objects"]} == {"app", "agent", "tools"}


def test_write_cover_uses_the_design_and_records_its_check(client, monkeypatch):
    from exposit.render import blender3d
    monkeypatch.setenv("EXPOSIT_THUMBS", "1")
    monkeypatch.setattr(blender3d, "available", lambda: True)
    monkeypatch.setattr(thumbs, "render_scene", lambda spec, cache, log=print: _scene(spec))
    pid = cli.create_from_example(fmt="9:16")
    rs = director.render_settings(pid)
    director.write_cover(pid, rs, {"scenes": []})              # no brief.thumbnail: the plain cover
    [c] = director.cover_criterion(pid)
    assert not c["passed"] and "brief.thumbnail" in c["detail"]
    design_brief = {"words": [["HTTP", "orange"]], "objects": _spec([1080, 1920])["objects"]}
    assert client.put(f"/api/productions/{pid}/brief", json={"thumbnail": design_brief}).status_code == 200
    assert Image.open(director.write_cover(pid, rs, {"scenes": []})).size == (1080, 1920)
    [c] = director.cover_criterion(pid)
    assert c["passed"], c["detail"]

    def broken(*a, **k):
        raise RuntimeError("no render")
    monkeypatch.setattr(thumbs, "render_scene", broken)
    director.write_cover(pid, rs, {"scenes": []})              # the plain cover is written, and the check says so
    [c] = director.cover_criterion(pid)
    assert not c["passed"] and "no render" in c["detail"]


def test_brand_follows_the_target():
    for target, brand in (("instagram", "TechHub"), ("youtube", "Tech with Laiba")):
        spec = thumbs.clean_spec(thumbs.spec_for({"thumbnail": {"brand": "Other"}}, "AI agents", True, target))
        assert spec["brand"] == brand
        _, meta = thumbs.compose(spec, *_scene(spec))
        assert meta["brand"]["text"] == brand and meta["brand"]["box"][3] <= 1680
