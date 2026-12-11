"""Pro upgrade 11: source tiers, claim coverage, snapshots and quote checks (exposit/review_tools.py)."""
from exposit import review_tools as RT, schemas

MD = '''# sources

## New claims

**c1. Containers share the host's kernel.**
- Docker docs: "every container on a machine shares that machine's kernel". https://docs.docker.com/get-started/x/
- A blog: "containers are fast". https://medium.com/@someone/containers

**c2. Rumour only.**
- Forum: "it is said that VMs are dead". https://www.reddit.com/r/devops/1

**c3. No quote.**
- Kubernetes overview. https://kubernetes.io/docs/concepts/overview/
'''


def test_tiers():
    assert RT.tier("https://kubernetes.io/docs/concepts/") == 1
    assert RT.tier("https://www.rfc-editor.org/rfc/rfc9110.txt") == 1
    assert RT.tier("https://kubernetes.io/blog/2022/02/17/dockershim-faq/") == 2
    assert RT.tier("https://netflixtechblog.com/blog/x") == 2
    assert RT.tier("https://techcrunch.com/x") == 3
    assert RT.tier("https://stackoverflow.com/q/1") == 4 and RT.tier("https://medium.com/@a/b") == 4


def test_parse_and_coverage(tmp_path):
    p = tmp_path / "s.md"; p.write_text(MD, encoding="utf-8")
    src = RT.parse_sources(p)
    assert src["c1"]["sources"][0]["quotes"] == ["every container on a machine shares that machine's kernel"]
    assert src["c1"]["sources"][0]["tier"] == 1 and src["c1"]["sources"][1]["tier"] == 4
    lines = [{"text": "What's the difference?"},
             {"text": "Containers share the host's kernel.", "claims": ["c1"]},
             {"text": "VMs are dead.", "claims": ["c2"]},
             {"text": "Kubernetes runs your containers.", "claims": ["c3", "c9"]},
             {"text": "A VM boots its own kernel."}]
    cov = RT.coverage(lines, src)
    assert cov["uncited_factual_lines"] == [5]
    assert cov["unknown_ids"] == ["c9"] and cov["no_quote"] == ["c3"] and cov["tier3plus_only"] == ["c2"]
    assert not cov["ok"] and "c9" in RT.coverage_md(cov)


def test_quotes_checked_against_snapshot(tmp_path):
    p = tmp_path / "s.md"; p.write_text(MD, encoding="utf-8")
    src = RT.parse_sources(p)
    pages = {"https://docs.docker.com/get-started/x/": "… Every container on a machine shares that machine’s kernel. …"}
    def fetch(url):
        if url not in pages:
            raise OSError("offline")
        return {"text": pages[url]}
    res = RT.verify_quotes(src, fetch)
    ok = [r for r in res if r["claim"] == "c1" and "docker" in r["url"]][0]
    assert ok["found"] is True
    assert any(r["error"] == "offline" and r["found"] is None for r in res)


def test_snapshot_is_cached(tmp_path, monkeypatch):
    monkeypatch.setattr(RT, "SNAP", tmp_path)
    calls = []
    class R:
        headers = type("H", (), {"get_content_charset": staticmethod(lambda: "utf-8")})()
        def read(self): calls.append(1); return b"<html><body><p>Hello <b>world</b></p><script>x</script></body></html>"
        def __enter__(self): return self
        def __exit__(self, *a): return False
    monkeypatch.setattr(RT.urllib.request, "urlopen", lambda *a, **k: R())
    a = RT.snapshot("https://example.org/page")
    b = RT.snapshot("https://example.org/page")
    assert a["text"] == "Hello world" and b["sha256"] == a["sha256"] and len(calls) == 1


def test_review_schema_accepts_old_and_new_answers():
    schemas.Review(passed=True)
    r = schemas.Review(passed=False, rubric={k: 4 for k in RT.RUBRIC}, rubric_fixes={"hook": "open on the failure"},
                       quotes_checked=30, quotes_not_found=["c7"])
    assert r.rubric["hook"] == 4


def test_same_page_and_elided_quotes(tmp_path):
    p = tmp_path / "s.md"
    p.write_text('''**c1. A.** This backs a visual.
- Docker, What is it?: "alpha beta gamma". https://docs.docker.com/a/
- Microsoft, Other: "delta epsilon". https://learn.microsoft.com/b/

**c2. B.**
- Docker (same page): "alpha ... gamma".
- Microsoft (same page): "delta epsilon".
''', encoding="utf-8")
    src = RT.parse_sources(p)
    assert set(src) == {"c1", "c2"}
    assert [s["url"] for s in src["c2"]["sources"]] == ["https://docs.docker.com/a/", "https://learn.microsoft.com/b/"]
    pages = {"https://docs.docker.com/a/": "Alpha beta gamma.", "https://learn.microsoft.com/b/": "delta epsilon"}
    res = RT.verify_quotes(src, lambda u: {"text": pages[u]})
    assert all(r["found"] for r in res)
