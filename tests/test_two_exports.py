"""Standing rule: every production exports an Instagram Reel and a YouTube Short with identical content; only the end
slide differs (and the YouTube Short's end-slide text stays clear of the Shorts UI)."""
import pytest

from exposit import store, director, cli, tts
from exposit.render import engine, design


def _prod():
    pid = cli.create_from_example(fmt="9:16")
    b = store.read_json(pid, "brief.json", {})
    b["theme"] = "noir-network"
    store.write_json(pid, "brief.json", b)
    return pid


def test_youtube_defaults_say_subscribe_to_tech_with_laiba():
    s = store.DEFAULT_SETTINGS
    assert s["youtube_end_slide_spoken"] == ["If you want tech to make sense to you,", "Like.", "Share.", "And subscribe to Tech with Laiba."]
    assert [l["text"] for l in s["youtube_end_slide_lines"]] == ["If you want tech", "to make sense to you", "Like", "Share", "Subscribe", "Tech with Laiba"]
    assert s["youtube_end_slide_lines"][-1]["brand"] and s["youtube_brand"] == "Tech with Laiba"
    assert director.VARIANTS["instagram"][1] == "video-instagram.mp4"
    assert director.VARIANTS["youtube_short"][1] == "video-youtube-short.mp4"


def test_laiba_aws_and_iam_pronunciations():
    assert tts.spoken("And subscribe to Tech with Laiba.") == "And subscribe to Tech with Lye-bah."
    assert tts.spoken("AWS and IAM") == "eh double-you ess and eye eh em"
    try:
        tok = tts.kokoro().tokenizer
    except Exception:
        pytest.skip("voice model not installed")
    assert "lˈaɪb" in tok.phonemize(tts.spoken("Laiba"), "en-us"), "LAI-bah, rhymes with eye"
    assert tok.phonemize(tts.spoken("at AWS"), "en-us").split()[1] == "ˈeɪ", "the A is a letter, not the article"
    assert tok.phonemize(tts.spoken("IAM gives"), "en-us").split()[:3] == ["ˈaɪ", "ˈeɪ", "ˈɛm"]


def test_only_the_end_slide_differs_between_the_two_videos(client):
    pid = _prod()
    store.set_settings({"end_slide": True})
    cur = director.scene_hashes(pid)
    yt = director.youtube_end(pid, cur)
    ig = cur[-1]
    assert ig["id"] == "end" and yt["id"] == "end-yt" and yt["variant"] == "youtube_short"
    assert yt["clip_hash"] != ig["clip_hash"] and yt["audio_hash"] != ig["audio_hash"]
    assert yt["sentences"][-1] == "And subscribe to Tech with Laiba."
    assert yt["spec"]["safe_area"] and "safe_area" not in ig["spec"]
    assert [s["id"] for s in cur].count("end-yt") == 0, "the content list (and its hashes) is unchanged"
    # the YouTube end slide changes the final hash, so a re-export follows its settings
    h1 = director.final_hash(pid, cur)
    lines = [dict(l) for l in store.DEFAULT_SETTINGS["youtube_end_slide_lines"]]
    lines[-1]["text"] = "Tech with Laiba!"
    store.set_settings({"youtube_end_slide_lines": lines})
    try:
        assert director.final_hash(pid, director.scene_hashes(pid)) != h1
    finally:
        store.set_settings({"youtube_end_slide_lines": store.DEFAULT_SETTINGS["youtube_end_slide_lines"]})


def test_youtube_end_slide_text_stays_out_of_the_shorts_ui():
    s = store.DEFAULT_SETTINGS
    safe = s["youtube_safe_area"]
    spec = director.end_slide_spec(s["youtube_end_slide_lines"], s["youtube_end_slide_spoken"], "crossfade", "end-yt", safe)
    tm = {"duration": 6.0, "sentences": [], "words": []}
    design.TEXT_LOG = []
    try:
        engine.render_still(spec, tm, 8.0, 1080, 1920, "cloud-keynote", False)
        log = design.TEXT_LOG
    finally:
        design.TEXT_LOG = None
    texts = [t for t in log if t["text"].strip()]
    drawn = " ".join(t["text"] for t in texts)
    for l in s["youtube_end_slide_lines"]:                 # a line may wrap into rows inside the narrower column
        assert all(w in drawn.split() for w in l["text"].split()), l["text"]
    for t in texts:
        x0, y0, x1, y1 = t["rect"]
        assert x0 >= safe["x0"] - 2 and x1 <= safe["x1"] + 2, (t["text"], t["rect"])
        assert y0 >= safe["top"] - 2 and y1 <= safe["bottom"] + 2, (t["text"], t["rect"])


def test_youtube_title_and_hashtags():
    assert director.youtube_title("Short title") == "Short title"
    long = "AWS re:Invent 2026: everything that matters, in 60 seconds, with every status and source"
    t = director.youtube_title(long)
    assert len(t) < 70 and t.endswith("…")
    tags = director._tags(["AWS", "#reInvent", "Cloud Computing", "AIAgents", "DevOps", "More"], True)
    assert tags[0] == "#Shorts" and 3 <= len(tags) <= 5 and "#CloudComputing" in tags
    assert director._tags([], True)[0] == "#Shorts" and len(director._tags([], True)) == 3


def test_post_texts_are_written(client):
    pid = _prod()
    (store.pdir(pid) / "export").mkdir(exist_ok=True)
    director.write_post_texts(pid, True)
    ex = store.pdir(pid) / "export"
    yt = (ex / "youtube.txt").read_text(encoding="utf-8")
    title = yt.split("\n", 1)[0].removeprefix("Title: ")
    assert 0 < len(title) < 70
    for part in ("Description:", "Sources:", "Disclaimers:", "#Shorts", "http"):
        assert part in yt, part
    n = len(yt.rsplit("Hashtags: ", 1)[1].split())
    assert 3 <= n <= 5
    assert (ex / "caption-instagram.txt").read_text(encoding="utf-8").strip()


def test_youtube_sources_are_only_the_cited_claims(client):
    pid = _prod()
    facts = store.read_json(pid, "research/facts.json")
    facts["claims"].append({"id": "c_unused", "text": "x", "sources": [{"title": "Unused", "url": "https://example.com/unused"}]})
    store.write_json(pid, "research/facts.json", facts)
    (store.pdir(pid) / "export").mkdir(exist_ok=True)
    director.write_post_texts(pid, True)
    assert "example.com/unused" not in (store.pdir(pid) / "export" / "youtube.txt").read_text(encoding="utf-8")


def test_page_lists_both_outputs_and_never_serves_a_stale_copy(client):
    pid = _prod()
    ex = store.pdir(pid) / "export"
    ex.mkdir(exist_ok=True)
    for name, data in (("video-instagram.mp4", b"ig"), ("video-youtube-short.mp4", b"yt"), ("cover.png", b"c"),
                       ("thumbnail-youtube.png", b"t"), ("caption-instagram.txt", "Caption"), ("youtube.txt", "Title: x")):
        (ex / name).write_bytes(data if isinstance(data, bytes) else data.encode())
    p = client.get(f"/api/productions/{pid}").json()
    outs = {o["key"]: o for o in p["outputs"]}
    assert outs["instagram"]["video"] == "video-instagram.mp4" and outs["instagram"]["image"] == "cover.png"
    assert outs["instagram"]["text"] == "Caption" and outs["youtube_short"]["text"] == "Title: x"
    assert outs["youtube_short"]["video"] == "video-youtube-short.mp4" and outs["youtube_short"]["image"] == "thumbnail-youtube.png"
    r = client.get(f"/api/productions/{pid}/media/output/video-youtube-short.mp4")
    assert r.status_code == 200 and r.content == b"yt" and r.headers["cache-control"] == "no-cache" and r.headers["etag"]
    assert "attachment" not in r.headers.get("content-disposition", "")
    assert client.get(f"/api/productions/{pid}/media/output/manifest.json").status_code == 404
    v1 = outs["youtube_short"]["video_v"]
    (ex / "video-youtube-short.mp4").write_bytes(b"new short")
    assert client.get(f"/api/productions/{pid}").json()["outputs"][1]["video_v"] != v1, "a new export gets a new URL"
