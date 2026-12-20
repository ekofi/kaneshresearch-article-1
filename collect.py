#!/usr/bin/env python3
"""
Kanesh Research — AI Product Graveyard collector.

No API keys, no accounts, no installs: Python 3.9+ standard library only.

  python3 collect.py sample                 # 1) build the sample lists (once, before registering)
  python3 collect.py check --vantage home   # 2) check every website (run twice, at least 7 days apart)

Outputs go to data/. Nothing personal is stored (no usernames, names or emails).
"""
import argparse
import csv
import datetime as dt
import gzip
import hashlib
import html
import json
import os
import random
import re
import socket
import ssl
import sys
import time
import urllib.error
import urllib.parse
import urllib.request
import zlib
from concurrent.futures import ThreadPoolExecutor, as_completed

DATA = os.path.join(os.path.dirname(os.path.abspath(__file__)), "data")
SAMPLE_DIR = os.path.join(DATA, "sample")
CHECK_DIR = os.path.join(DATA, "checks")
UA = (
    "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) "
    "Chrome/131.0 Safari/537.36 KaneshResearch/1.0 (+https://kaneshresearch.com)"
)

# ---------------------------------------------------------------- definitions (match PREREGISTRATION.md §5)

AI_TERMS = [
    r"\bAI\b", r"\bA\.I\.", r"artificial intelligence", r"machine learning", r"\bML model", r"\bLLMs?\b",
    r"\bGPT", r"chatgpt", r"openai", r"\bclaude\b", r"anthropic", r"\bgemini\b", r"\bllama", r"\bmistral\b",
    r"generative", r"\bgenai\b", r"chatbot", r"\bAI agents?\b", r"agentic", r"copilot", r"\bRAG\b",
    r"embeddings?", r"vector database", r"diffusion", r"midjourney", r"text-to-", r"speech-to-text",
    r"\bneural", r"deep learning", r"fine-tun", r"\bprompts?\b",
]
AI_RE = re.compile("|".join(AI_TERMS), re.I)
YC_AI_RE = re.compile(r"\bAI\b|Artificial Intelligence|Machine Learning|Generative|LLM|Deep Learning|Computer Vision|NLP|AI-", re.I)

PLATFORM_HOSTS = {
    "github.com", "gitlab.com", "bitbucket.org", "apps.apple.com", "itunes.apple.com", "play.google.com",
    "chrome.google.com", "chromewebstore.google.com", "addons.mozilla.org", "npmjs.com", "www.npmjs.com",
    "pypi.org", "huggingface.co", "youtube.com", "www.youtube.com", "youtu.be", "x.com", "twitter.com",
    "medium.com", "substack.com", "news.ycombinator.com", "docs.google.com", "drive.google.com",
    "colab.research.google.com", "linkedin.com", "www.linkedin.com", "reddit.com", "www.reddit.com",
    "producthunt.com", "www.producthunt.com", "marketplace.visualstudio.com", "gist.github.com",
    "dev.to", "arxiv.org", "discord.com", "discord.gg", "t.me", "loom.com", "www.loom.com",
    "codepen.io", "replit.com", "kaggle.com", "www.kaggle.com", "figma.com", "www.figma.com",
}
PLATFORM_SUFFIXES = (".notion.site", ".substack.com", ".medium.com", ".blogspot.com", ".wordpress.com")

CHALLENGE_RE = re.compile(
    r"just a moment\.\.\.|cf-chl|challenge-platform|attention required! \| cloudflare|"
    r"checking your browser|ddos protection by|verify you are human|captcha-delivery|"
    r"access denied|request unsuccessful\. incapsula|px-captcha|enable javascript and cookies to continue", re.I)
PARKED_RE = re.compile(
    r"domain (?:name )?(?:is|may be) for sale|buy this domain|this domain is for sale|make an offer on this domain|"
    r"sedo(?:parking)?\.com|afternic|dan\.com|hugedomains|undeveloped\.com|parkingcrew|bodis\.com|"
    r"domain parking|parked (?:domain|free)|this domain has expired|domain has been registered|"
    r"godaddy\.com/forsale|is available for purchase|spaceship\.com/domain|atom\.com/name", re.I)
SHUTDOWN_RE = re.compile(
    r"(?:we(?:'re| are| have)?|has|have been|is being) (?:shut(?:ting)? down|sunset(?:ting|ted)?|discontinu)|"
    r"no longer (?:available|operating|in operation|maintained|accepting)|"
    r"thank you for (?:being part of|using) .{0,40}(?:journey|over the|these past)|"
    r"(?:service|product|app) (?:has been|is) (?:discontinued|retired|closed)|end of (?:life|service)", re.I)
ACQUIRED_RE = re.compile(r"(?:has been|was|we(?:'ve| have)? been) acquired by|(?:is|are) now part of|has joined|we(?:'re| are) joining|joined forces with", re.I)
ACTIVITY_YEAR_RE = re.compile(r"(?:©|&copy;|copyright)\s*(?:\d{4}\s*[-–]\s*)?(20\d\d)", re.I)


def log(msg):
    print(msg, flush=True)


def http_get_json(url, retries=4):
    for attempt in range(retries):
        try:
            req = urllib.request.Request(url, headers={"User-Agent": UA, "Accept": "application/json"})
            with urllib.request.urlopen(req, timeout=30) as r:
                return json.loads(r.read().decode("utf-8"))
        except Exception as e:  # noqa: BLE001
            if attempt == retries - 1:
                raise
            time.sleep(2 * (attempt + 1))
            log(f"  retry {url[:80]}… ({e})")


def norm_host(url):
    if not url:
        return ""
    if "://" not in url:
        url = "http://" + url
    try:
        host = urllib.parse.urlsplit(url).hostname or ""
    except ValueError:
        return ""
    host = host.lower().strip(".")
    if host.startswith("www."):
        host = host[4:]
    return host


def is_platform(host):
    if not host:
        return True
    return host in PLATFORM_HOSTS or ("www." + host) in PLATFORM_HOSTS or host.endswith(PLATFORM_SUFFIXES)


# ---------------------------------------------------------------- 1) SAMPLE

def sample_hn():
    """All Show HN posts of 2024 via the public Algolia API, one request per day."""
    posts = []
    start = dt.datetime(2024, 1, 1, tzinfo=dt.timezone.utc)
    for d in range(366):  # 2024 is a leap year
        a = start + dt.timedelta(days=d)
        b = a + dt.timedelta(days=1)
        url = (
            "https://hn.algolia.com/api/v1/search_by_date?tags=show_hn&hitsPerPage=1000"
            f"&numericFilters=created_at_i%3E%3D{int(a.timestamp())},created_at_i%3C{int(b.timestamp())}"
        )
        res = http_get_json(url)
        hits = res.get("hits", [])
        if res.get("nbHits", 0) > len(hits):
            log(f"  warning: {a.date()} has {res.get('nbHits')} posts, got {len(hits)}")
        for h in hits:
            text = re.sub(r"<[^>]+>", " ", html.unescape(h.get("story_text") or ""))
            title = h.get("title") or ""
            posts.append({
                "source": "hn",
                "id": f"hn-{h.get('objectID')}",
                "date": a.date().isoformat(),
                "title": title,
                "url": h.get("url") or "",
                "host": norm_host(h.get("url") or ""),
                "points": h.get("points") or 0,
                "comments": h.get("num_comments") or 0,
                "is_ai": bool(AI_RE.search(title) or AI_RE.search(text[:3000])),
                "text": text[:500],
            })
        if d % 30 == 0:
            log(f"  HN {a.date()}: {len(posts)} posts so far")
        time.sleep(0.35)
    return posts


def sample_yc():
    rows = []
    for batch in ("winter-2024", "summer-2024", "fall-2024"):
        url = f"https://raw.githubusercontent.com/yc-oss/api/gh-pages/batches/{batch}.json"
        for c in http_get_json(url):
            tags = c.get("tags") or []
            rows.append({
                "source": "yc",
                "id": f"yc-{c.get('id')}",
                "date": batch,
                "title": c.get("one_liner") or "",
                "url": c.get("website") or "",
                "host": norm_host(c.get("website") or ""),
                "points": "",
                "comments": "",
                "is_ai": any(YC_AI_RE.search(t) for t in tags),
                "text": (c.get("long_description") or "")[:500],
                "yc_name": c.get("name") or "",
                "yc_status": c.get("status") or "",
                "yc_batch": c.get("batch") or "",
                "yc_tags": "|".join(tags),
                "yc_team_size": c.get("team_size") or "",
            })
        log(f"  YC {batch}: {len(rows)} companies so far")
    return rows


def cmd_sample(args):
    os.makedirs(SAMPLE_DIR, exist_ok=True)
    if any(os.scandir(SAMPLE_DIR)) and not args.force:
        sys.exit("data/sample already exists. The sample must be built once, before checks. Use --force to rebuild.")

    log("Collecting Y Combinator 2024 batches…")
    yc = sample_yc()

    log("Collecting Hacker News Show HN 2024 (366 requests, ~3 minutes)…")
    hn = sample_hn()

    # One row per host, earliest post first. Platform-hosted posts kept aside.
    hn.sort(key=lambda r: (r["date"], int(r["id"][3:])))
    seen, uniq, platform, no_url = set(), [], [], []
    for r in hn:
        if not r["url"]:
            no_url.append(r)
        elif is_platform(r["host"]):
            platform.append(r)
        elif r["host"] not in seen:
            seen.add(r["host"])
            uniq.append(r)

    ai = [r for r in uniq if r["is_ai"]]
    non_ai = [r for r in uniq if not r["is_ai"]]
    rng = random.Random(2024)
    by_day = {}
    for r in non_ai:
        by_day.setdefault(r["date"], []).append(r)
    ai_per_day = {}
    for r in ai:
        ai_per_day[r["date"]] = ai_per_day.get(r["date"], 0) + 1
    control = []
    for day, n in sorted(ai_per_day.items()):
        pool = by_day.get(day, [])
        control += rng.sample(pool, min(n, len(pool)))
    for r in ai:
        r["group"] = "hn_ai"
    for r in control:
        r["group"] = "hn_control"
    for r in yc:
        r["group"] = "yc_ai" if r["is_ai"] else "yc_other"

    fields = ["group", "source", "id", "date", "title", "url", "host", "points", "comments", "is_ai", "text",
              "yc_name", "yc_status", "yc_batch", "yc_tags", "yc_team_size"]

    def write(name, rows):
        with open(os.path.join(SAMPLE_DIR, name), "w", newline="", encoding="utf-8") as f:
            w = csv.DictWriter(f, fieldnames=fields, extrasaction="ignore")
            w.writeheader()
            w.writerows(rows)

    write("sample.csv", ai + control + yc)
    write("hn_platform_hosted.csv", platform)
    write("hn_no_url.csv", no_url)
    meta = {
        "built_at": dt.datetime.now(dt.timezone.utc).isoformat(timespec="seconds"),
        "hn_show_posts_2024": len(hn),
        "hn_unique_hosts": len(uniq),
        "hn_ai": len(ai),
        "hn_control": len(control),
        "hn_platform_hosted": len(platform),
        "hn_no_url": len(no_url),
        "yc_total": len(yc),
        "yc_ai": sum(1 for r in yc if r["is_ai"]),
        "random_seed": 2024,
    }
    with open(os.path.join(SAMPLE_DIR, "meta.json"), "w") as f:
        json.dump(meta, f, indent=2)
    log("\nDone. " + json.dumps(meta, indent=2))
    log("\nNext: commit data/sample and PREREGISTRATION.md to GitHub BEFORE running any check.")


# ---------------------------------------------------------------- 2) CHECK

class NoRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, *a, **k):
        return None


def fetch(url, timeout):
    """Follow up to 8 redirects by hand so we can record the chain."""
    chain = []
    ctx = ssl.create_default_context()
    opener = urllib.request.build_opener(NoRedirect, urllib.request.HTTPSHandler(context=ctx))
    for _ in range(8):
        req = urllib.request.Request(url, headers={
            "User-Agent": UA, "Accept": "text/html,application/xhtml+xml;q=0.9,*/*;q=0.8",
            "Accept-Language": "en-US,en;q=0.9", "Accept-Encoding": "gzip, deflate"})
        try:
            r = opener.open(req, timeout=timeout)
            status, headers = r.status, r.headers
            body = r.read(400_000)
        except urllib.error.HTTPError as e:
            status, headers = e.code, e.headers
            try:
                body = e.read(400_000)
            except Exception:  # noqa: BLE001
                body = b""
        chain.append({"url": url, "status": status})
        if status in (301, 302, 303, 307, 308) and headers.get("Location"):
            url = urllib.parse.urljoin(url, headers["Location"])
            continue
        enc = (headers.get("Content-Encoding") or "").lower()
        try:
            if "gzip" in enc:
                body = gzip.decompress(body)
            elif "deflate" in enc:
                body = zlib.decompress(body)
        except Exception:  # noqa: BLE001
            pass
        return status, url, headers, body, chain
    return 0, url, {}, b"", chain + [{"url": url, "status": "too_many_redirects"}]


def page_text(body):
    s = body.decode("utf-8", errors="replace")
    title = re.search(r"<title[^>]*>(.*?)</title>", s, re.I | re.S)
    s2 = re.sub(r"(?is)<(script|style|noscript|svg)[^>]*>.*?</\1>", " ", s)
    s2 = html.unescape(re.sub(r"<[^>]+>", " ", s2))
    s2 = re.sub(r"\s+", " ", s2).strip()
    return (html.unescape(title.group(1)).strip()[:200] if title else ""), s2, s


def check_host(row, timeout):
    host = row["host"]
    out = {"id": row["id"], "group": row["group"], "host": host,
           "checked_at": dt.datetime.now(dt.timezone.utc).isoformat(timespec="seconds")}
    try:
        socket.getaddrinfo(host, 443)
        out["dns"] = "ok"
    except socket.gaierror as e:
        out["dns"] = f"fail:{e.errno}"
        out["result"] = "dns_fail"
        return out
    except Exception as e:  # noqa: BLE001
        out["dns"] = f"error:{type(e).__name__}"

    last_err = None
    for scheme in ("https", "http"):
        try:
            status, final_url, headers, body, chain = fetch(f"{scheme}://{host}/", timeout)
            title, text, raw = page_text(body)
            final_host = norm_host(final_url)
            out.update({
                "scheme": scheme, "status": status, "final_url": final_url[:300], "final_host": final_host,
                "redirected_off_host": bool(final_host) and final_host != host and not final_host.endswith("." + host)
                and not host.endswith("." + final_host),
                "chain": chain, "server": (headers.get("Server") or "")[:60] if headers else "",
                "title": title, "text_len": len(text), "text_sample": text[:1500],
                "text_sha1": hashlib.sha1(text.encode()).hexdigest() if text else "",
                "flag_challenge": bool(CHALLENGE_RE.search(raw[:60000])) or status in (403, 429, 503) and "cloudflare" in (out.get("server") or "").lower(),
                "flag_parked": bool(PARKED_RE.search(raw[:60000])),
                "flag_shutdown": bool(SHUTDOWN_RE.search(text[:20000])),
                "flag_acquired": bool(ACQUIRED_RE.search(text[:20000])),
                "flag_pricing": bool(re.search(r'href="[^"]*pric', raw, re.I)) or "pricing" in text.lower()[:20000],
                "flag_signup": bool(re.search(r"sign ?up|get started|start (?:free|for free)|try (?:it )?free|log ?in|sign ?in", text[:20000], re.I)),
                "latest_year_seen": max([int(y) for y in ACTIVITY_YEAR_RE.findall(raw)] or [0]) or "",
            })
            out["result"] = "http"
            if scheme == "http":
                out["https_error"] = last_err
            return out
        except ssl.SSLError as e:
            last_err = f"ssl:{type(e).__name__}:{str(e)[:120]}"
        except urllib.error.URLError as e:
            reason = e.reason
            last_err = f"url:{type(reason).__name__}:{str(reason)[:120]}"
        except (socket.timeout, TimeoutError):
            last_err = "timeout"
        except ConnectionError as e:
            last_err = f"conn:{type(e).__name__}"
        except Exception as e:  # noqa: BLE001
            last_err = f"other:{type(e).__name__}:{str(e)[:120]}"
    out["result"] = "no_http"
    out["error"] = last_err
    return out


def cmd_check(args):
    path = os.path.join(SAMPLE_DIR, "sample.csv")
    if not os.path.exists(path):
        sys.exit("Run `python3 collect.py sample` first.")
    with open(path, encoding="utf-8") as f:
        rows = [r for r in csv.DictReader(f) if r["host"]]
    if args.limit:
        rows = rows[: args.limit]
    os.makedirs(CHECK_DIR, exist_ok=True)
    stamp = dt.datetime.now(dt.timezone.utc).strftime("%Y%m%dT%H%MZ")
    out_path = os.path.join(CHECK_DIR, f"check_{stamp}_{args.vantage}.jsonl")
    log(f"Checking {len(rows)} websites with {args.workers} workers → {out_path}")
    done = 0
    t0 = time.time()
    with open(out_path, "w", encoding="utf-8") as f, ThreadPoolExecutor(max_workers=args.workers) as ex:
        futs = [ex.submit(check_host, r, args.timeout) for r in rows]
        for fut in as_completed(futs):
            try:
                res = fut.result()
            except Exception as e:  # noqa: BLE001
                res = {"result": "crash", "error": repr(e)[:200]}
            res["vantage"] = args.vantage
            f.write(json.dumps(res, ensure_ascii=False) + "\n")
            done += 1
            if done % 200 == 0:
                log(f"  {done}/{len(rows)}  ({time.time() - t0:.0f}s)")
    log(f"Done in {time.time() - t0:.0f}s. Send me this file: {out_path}")


def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = p.add_subparsers(dest="cmd", required=True)
    s = sub.add_parser("sample", help="build the sample lists (run once)")
    s.add_argument("--force", action="store_true")
    c = sub.add_parser("check", help="check every website in the sample")
    c.add_argument("--vantage", default="home", help="label for where this runs: home, actions, …")
    c.add_argument("--workers", type=int, default=24)
    c.add_argument("--timeout", type=float, default=15)
    c.add_argument("--limit", type=int, default=0, help="only for testing")
    a = p.parse_args()
    {"sample": cmd_sample, "check": cmd_check}[a.cmd](a)


if __name__ == "__main__":
    main()
