"""Only call configured HTTPS services. Never follow a lead to an arbitrary host."""

import json, re, subprocess, threading, time
from collections import defaultdict
from urllib.parse import urlsplit, urljoin, unquote
from pathlib import Path
from urllib.robotparser import RobotFileParser

BOT = "OrbitDiscovery"
API = {
    "feeds.carpentries.org",
    "api.github.com",
    "hn.algolia.com",
    "boards-api.greenhouse.io",
    "api.ashbyhq.com",
    "api.lever.co",
}
allowed = API | {
    "www.amazon.jobs",
    "www.life-global.org",
    "learn.microsoft.com",
    "techcrunch.com",
    "www.theverge.com",
    "www.simplilearn.com",
    "www.freecodecamp.org",
}
for filename in ["ambassadors", "courses", "skillup"]:
    records = json.loads(Path("content/" + filename + ".json").read_text())
    allowed.update(
        urlsplit(r["u"]).hostname for r in (records.values() if isinstance(records, dict) else records)
    )
locks = defaultdict(threading.RLock)
next_at = defaultdict(float)
rules = {}
cache = {}
quota = {}
health = {}
counts = defaultdict(int)
blocked = set()


class Gone(OSError):
    pass


def host(url):
    p = urlsplit(url)
    if (
        p.scheme != "https"
        or p.netloc.lower() != p.hostname
        or p.hostname not in allowed
        or re.search(r"[\s\\\x00-\x1f]", url)
        or ".." in unquote(p.path).split("/")
    ):
        raise ValueError("Unapproved destination")
    return p.hostname


def raw(url, h, delay):
    bucket = "search" if url.startswith("https://api.github.com/search/") else "core"
    for attempt in range(2):
        if h in blocked:
            raise OSError("Host cooling down")
        if h == "api.github.com":
            if counts[bucket] >= ({"search": 8, "core": 46}[bucket]) or quota.get(bucket, 1) <= 0:
                raise OSError("GitHub request budget reached")
            counts[bucket] += 1
        time.sleep(max(0, next_at[h] - time.monotonic()))
        next_at[h] = time.monotonic() + delay
        proc = subprocess.run(
            [
                "curl",
                "-q",
                "-g",
                "--proto",
                "=https",
                "-s",
                "--compressed",
                "--connect-timeout",
                "6",
                "--max-time",
                "36" if h in ("learn.microsoft.com", "www.amazon.jobs") else "18",
                "--max-filesize",
                "60000000",
                "-A",
                BOT + "/1.0",
                "-w",
                "\n%{response_code}\t%{header_json}",
                "--",
                url,
            ],
            stdout=subprocess.PIPE,
        )
        if not proc.returncode:
            # curl header_json spans several lines
            match = re.search(rb"\n(\d{3})\t(\{[^\x00]*\})\s*$", proc.stdout[-65536:])
            if not match:
                raise OSError("Missing response headers")
            code = int(match[1])
            headers = json.loads(match[2])
            if h == "api.github.com" and "x-ratelimit-remaining" in headers:
                quota[bucket] = int(headers["x-ratelimit-remaining"][0])
            if code == 429 or "retry-after" in headers:
                blocked.add(h)
                raise OSError("Rate limited")
            if code in (404, 410):
                raise Gone(str(code))
            if 300 <= code < 400:
                return urljoin(url, headers["location"][0])
            if code == 200:
                return proc.stdout[: len(proc.stdout) - len(match[0])]
            if code < 500:
                raise OSError("HTTP " + str(code))
        time.sleep(1 + attempt)
    raise OSError("Network or server failure")


def policy(h):
    if h in API:
        return 0.85 if h == "boards-api.greenhouse.io" else 1.1
    if h not in rules:
        rules[h] = None
        parser = RobotFileParser()
        try:
            body = raw("https://" + h + "/robots.txt", h, 1)
        except Gone:
            body = b""
        if isinstance(body, str):
            raise OSError("Redirected robots policy")
        parser.parse(body.decode("utf8", "replace").splitlines())
        rules[h] = parser
    r = rules[h]
    if r is None:
        raise OSError("Robots unavailable")
    rate = r.request_rate(BOT)
    delay = max(1, r.crawl_delay(BOT) or 0, rate.seconds / rate.requests if rate else 0)
    if delay > 20:
        raise OSError("Source requires slower schedule")
    return delay


def get(url, depth=0):
    h = host(url)
    with locks[h]:
        if url in cache:
            return cache[url]
        try:
            delay = policy(h)
            if h in rules and not rules[h].can_fetch(BOT, url):
                raise OSError("Robots denied")
            body = raw(url, h, delay)
            if isinstance(body, str):
                if depth >= 3 or host(body) != h:
                    raise OSError("Unapproved redirect")
                body = get(body, depth + 1)
            if not body:
                raise OSError("Empty response")
            if len(body) < 400000 and len(cache) < 200:
                cache[url] = body
            health[url] = "ok"
            return body
        except Exception as e:
            health[url] = str(e)[:120]
            raise
