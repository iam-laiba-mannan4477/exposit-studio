"""Reviewer upgrade (pro upgrade 11, 2026-12-11): tools for the independent Quality Reviewer.

  tier(url) -> 1..4   1 official docs, standards, RFCs, papers; 2 vendor / engineering blogs; 3 news; 4 forums,
                      Q&A, personal blogs. Every claim needs at least one tier 1-2 source (policy in AGENTS.md).
  parse_sources(*md_paths) -> {claim_id: {"claim", "sources": [{"name", "quotes", "url", "tier"}]}}
                      reads the "**cN. claim**" blocks of sources.md files ("- Name: "quote"; "quote". URL").
  coverage(lines, sources) -> report: every spoken factual line -> its claim ids -> quote + URL + best tier; lists
                      factual lines with no claim id, unknown claim ids, claims with no quote or URL, tier 3-4 only.
  snapshot(url) -> the page text (GitHub blob links: the raw file, string pieces joined), cached in data/sources/<sha1(url)>.txt with the fetch date and a content hash,
                      so re-reviews see the page as it was checked. verify_quotes(sources) checks every quote
                      against its snapshot (whitespace, case and curly quotes normalised).
  RUBRIC              hook, clarity, pacing, interrupts, payoff, cta: each scored 1-5 with one concrete fix
                      (schemas.Review.rubric / rubric_fixes). It informs; it does not gate.
"""
from __future__ import annotations
import datetime, hashlib, html, json, re, urllib.request
from pathlib import Path
from urllib.parse import urlparse
from . import config

RUBRIC = ("hook", "clarity", "pacing", "interrupts", "payoff", "cta")
SNAP = config.DATA / "sources"

T1 = ("kubernetes.io", "docs.docker.com", "learn.microsoft.com", "docs.aws.amazon.com", "aws.amazon.com",
      "cloud.google.com", "rfc-editor.org", "datatracker.ietf.org", "ietf.org", "w3.org", "owasp.org",
      "cheatsheetseries.owasp.org", "openid.net", "sre.google", "kafka.apache.org", "apache.org", "nist.gov",
      "iso.org", "arxiv.org", "acm.org", "ieee.org", "usenix.org", "developer.mozilla.org", "python.org",
      "postgresql.org", "redis.io", "nginx.org", "docker.com", "kernel.org", "github.com")
T3 = ("techcrunch.com", "theverge.com", "wired.com", "arstechnica.com", "zdnet.com", "infoq.com", "theregister.com",
      "bbc.co.uk", "reuters.com", "bloomberg.com", "cnbc.com")
T4 = ("stackoverflow.com", "stackexchange.com", "reddit.com", "medium.com", "dev.to", "quora.com", "x.com",
      "twitter.com", "hashnode.com", "substack.com", "youtube.com", "linkedin.com", "geeksforgeeks.org")


def _host(url):
    h = (urlparse(url).hostname or "").lower()
    return h[4:] if h.startswith("www.") else h


def _match(h, doms):
    return any(h == d or h.endswith("." + d) for d in doms)


def tier(url: str) -> int:
    h, path = _host(url), urlparse(url).path.lower()
    if _match(h, T4):
        return 4
    if _match(h, T3):
        return 3
    if _match(h, T1):
        return 2 if ("/blog" in path or h.startswith("blog.")) else 1
    if "/blog" in path or h.startswith(("blog.", "engineering.")):
        return 2
    return 3


QUOTE = re.compile(r"[\"“]([^\"”]{6,})[\"”]|'([^']{12,})'")
URL = re.compile(r"https?://\S+?(?=[\s)>\]]|$)")


def parse_sources(*paths) -> dict:
    """"(same page)" / "Same page" sources take the URL of the last source with the same name (or the last URL)."""
    out, by_name, last_url = {}, {}, None
    for p in paths:
        cur = None
        for line in Path(p).read_text(encoding="utf-8").splitlines():
            m = re.match(r"\*\*(c\d+)\.\s*(.+?)\*\*", line.strip())
            if m:
                cur = m.group(1)
                out.setdefault(cur, {"claim": m.group(2), "sources": []})
                continue
            if cur and line.strip().startswith("- "):
                body = line.strip()[2:]
                name = re.split(r"[:(]", body, 1)[0].strip()
                urls = URL.findall(line)
                quotes = [a or b for a, b in QUOTE.findall(line)]
                url = urls[-1].rstrip(".,;") if urls else None
                key = re.sub(r"\W", "", name.split()[0].lower()) if name else ""
                if not url and re.search(r"same page", body, re.I):
                    url = (by_name.get(key) if key and key != "same" else None) or last_url
                if url:
                    out[cur]["sources"].append({"name": name, "quotes": quotes, "url": url, "tier": tier(url)})
                    if key and urls:
                        by_name[key] = url
                    last_url = url
            elif line.startswith("## "):
                cur = None
    return out


NOT_FACT = ("cta", "q", "story", "opinion", "joke", "transition")


def coverage(lines: list[dict], sources: dict) -> dict:
    """lines: [{"text", "claims": [ids], "kind"?}]. Every declarative line of 4+ words counts as factual (it is safer
    to over-flag: the reviewer decides) unless its kind is one of NOT_FACT; questions never count."""
    rows, uncited, unknown = [], [], set()
    used = set()
    for i, ln in enumerate(lines):
        txt, ids = ln["text"], list(ln.get("claims") or [])
        factual = (len(txt.split()) >= 4 and not txt.rstrip().endswith("?") and ln.get("kind") not in NOT_FACT)
        for c in ids:
            used.add(c)
            if c not in sources:
                unknown.add(c)
        best = min((s["tier"] for c in ids if c in sources for s in sources[c]["sources"]), default=None)
        rows.append({"line": i + 1, "text": txt, "claims": ids, "factual": factual, "best_tier": best})
        if factual and not ids:
            uncited.append(i + 1)
    no_quote = [c for c in sorted(used) if c in sources and not any(s["quotes"] for s in sources[c]["sources"])]
    no_url = [c for c in sorted(used) if c in sources and not sources[c]["sources"]]
    weak = [c for c in sorted(used) if c in sources and sources[c]["sources"]
            and min(s["tier"] for s in sources[c]["sources"]) >= 3]
    return {"rows": rows, "uncited_factual_lines": uncited, "unknown_ids": sorted(unknown), "no_quote": no_quote,
            "no_url": no_url, "tier3plus_only": weak, "claims_used": len(used),
            "ok": not (unknown or no_quote or no_url or weak)}


def _text(raw: str) -> str:
    raw = re.sub(r"(?is)<(script|style|noscript)[^>]*>.*?</\1>", " ", raw)
    t = re.sub(r"\s+", " ", html.unescape(re.sub(r"(?s)<[^>]+>", " ", raw))).strip()
    return re.sub(r" ([,.;:!?)])", r"\1", t)                   # tag stripping leaves "word ," -> "word,"


def snapshot(url: str, refresh: bool = False, timeout: float = 20.0) -> dict:
    SNAP.mkdir(parents=True, exist_ok=True)
    key = hashlib.sha1(url.encode()).hexdigest()[:16]
    txt, meta = SNAP / f"{key}.txt", SNAP / f"{key}.json"
    if txt.exists() and not refresh:
        return dict(json.loads(meta.read_text()), text=txt.read_text(encoding="utf-8"))
    fetch_url = url
    m = re.match(r"https://github\.com/([^/]+/[^/]+)/blob/(.+)$", url)
    if m:                                                    # the GitHub page is rendered by JavaScript: use the raw file
        fetch_url = f"https://raw.githubusercontent.com/{m.group(1)}/{m.group(2)}"
    req = urllib.request.Request(fetch_url, headers={"User-Agent": "Mozilla/5.0 (research snapshot)"})
    with urllib.request.urlopen(req, timeout=timeout) as r:
        raw, cs = r.read(), r.headers.get_content_charset()
    try:
        body = raw.decode(cs or "utf-8")
    except (UnicodeDecodeError, LookupError):
        body = raw.decode("cp1252", "replace")                # pages that are not UTF-8 and do not say so
    if m:                                                    # source code: join "..." + "..." string pieces
        text = html.unescape(re.sub(r'"\s*\+\s*"', "", body))
        text = re.sub(r"\s+", " ", text)
    else:
        text = body if url.endswith(".txt") else _text(body)
    info = {"url": url, "fetched": datetime.date.today().isoformat(), "sha256": hashlib.sha256(text.encode()).hexdigest()}
    txt.write_text(text, encoding="utf-8")
    meta.write_text(json.dumps(info, indent=1))
    return dict(info, text=text)


def _norm(s: str) -> str:
    s = s.replace("’", "'").replace("‘", "'").replace("“", '"').replace("”", '"').replace("–", "-").replace("—", "-")
    s = s.replace("`", "").replace("\ufffd", "-")
    s = re.sub(r"\s*-\s*", "-", s)                            # dashes with or without spaces round them
    s = re.sub(r" ([,.;:!?)])", r"\1", s)
    return re.sub(r"\s+", " ", s).strip().lower()


def verify_quotes(sources: dict, fetch=snapshot) -> list[dict]:
    """For every quote: found / not found in its source's snapshot (or the fetch error)."""
    out = []
    for cid, c in sources.items():
        for s in c["sources"]:
            try:
                page = _norm(fetch(s["url"])["text"])
                err = None
            except Exception as e:
                page, err = "", str(e)[:80]
            for q in s["quotes"]:                                # "..." marks an elision: check each part
                parts = [x for x in (_norm(y).strip(" .") for y in re.split(r"\.\.\.|…", q)) if len(x) >= 4]
                out.append({"claim": cid, "url": s["url"], "quote": q[:90],
                            "found": all(x in page for x in parts) if not err else None, "error": err})
    return out


def coverage_md(cov: dict) -> str:
    rows = ["## Claim coverage: " + ("PASS" if cov["ok"] and not cov["uncited_factual_lines"] else "CHECK"), "",
            f"{cov['claims_used']} claim ids used.", "",
            f"- Factual lines with no claim id: {cov['uncited_factual_lines'] or 'none'}",
            f"- Unknown claim ids: {cov['unknown_ids'] or 'none'}",
            f"- Claims with no quote: {cov['no_quote'] or 'none'}",
            f"- Claims with no URL: {cov['no_url'] or 'none'}",
            f"- Claims backed only by tier 3-4 sources: {cov['tier3plus_only'] or 'none'}", ""]
    return "\n".join(rows)
