"""Check new destinations and rotate rechecks without crawling arbitrary domains."""

import json, re, concurrent.futures
from pathlib import Path
from urllib.parse import urlsplit
import transport, discovery, refresh, certificates


def check(old, feed, extra, state):
    day = feed["date"]
    before = {r["u"]: r for r in old["items"]}
    audit = state.setdefault("links", {})
    known = json.loads(Path("content/destinations.json").read_text())
    for record in state["boards"].values():
        domain = urlsplit(record["website"]).hostname.removeprefix("www.")
        known[record["name"]] = [
            domain,
            "www." + domain,
            "careers." + domain,
            "jobs." + domain,
            "job-boards.greenhouse.io",
            "boards.greenhouse.io",
        ]
    transport.allowed.update(h for hosts in known.values() for h in hosts)
    protected = {p[k] for p in old["paths"].values() for k in ("start", "apply")}

    def inspect(r):
        url = r["u"]
        if not discovery.public(url):
            return "invalid"
        host = urlsplit(url).hostname
        if r.get("adapter") == "github":
            if not re.fullmatch(r"https://github.com/[\w.-]+/[\w.-]+", url):
                return "invalid"
            try:
                live = json.loads(transport.get(discovery.GH + "repos/" + url.split(".com/")[1]))
                if live["archived"] or live["disabled"] or live["html_url"] != url:
                    return "gone"
                if live["owner"]["id"] != state["registry"][r["provider"]]["orgId"]:
                    return "invalid"
                return "ok"
            except transport.Gone:
                return "gone"
            except Exception:
                return "unknown"
        if host not in known.get(r["x"], []) and not r.get("adapter"):
            return "unapproved"
        try:
            data = transport.get(url).decode("utf8", "ignore")
            body = certificates.clean(re.sub(r"<(script|style)\b.*?</\1>", " ", data, flags=re.S | re.I))
            if re.search(
                r"no longer accepting applications|this (?:job|position|course) (?:is no longer available|has been filled)|applications (?:are |have )?closed|registration (?:is )?closed|page not found",
                body,
                re.I,
            ):
                return "gone"
            if len(body) < 60 or re.search(
                "access denied|just a moment|captcha|verify you are human", body[:350], re.I
            ):
                return "unknown"
            tokens = set(re.findall(r"\w{4,}", r["t"].lower()))
            if tokens and not tokens.intersection(re.findall(r"\w{4,}", body.lower())):
                return "unknown"
            return "ok"
        except transport.Gone:
            return "gone"
        except (OSError, ValueError):
            return "unknown"

    fresh = [r for r in feed["items"] if r["u"] not in before]
    present = {r["u"] for r in extra}
    # Revisit previously discovered resources even if they rotated out of search.
    older = [r for r in old["items"] if r.get("adapter") and r["u"] not in present]
    candidates = [
        r for r in feed["items"] if r["u"] in before and r["x"] not in feed["failed"] and r["k"] != 2
    ]

    def last(r):
        return audit.get(r["u"], {}).get("date", "")

    fresh.sort(key=lambda r: (last(r), r["u"]))
    targets = fresh[:50] + sorted(candidates, key=last)[:24]
    for r in fresh[50:]:
        r["linkWarning"] = "deferred"
    for r in sorted(older, key=last)[:6]:
        copy = r.copy()
        targets.append(copy)
        extra.append(copy)
    with concurrent.futures.ThreadPoolExecutor(6) as pool:
        for r, status in zip(targets, pool.map(inspect, targets)):
            u = r["u"]
            past = audit.get(u, {})
            misses = past.get("misses", 0)
            if status == "gone" and past.get("date") != day:
                misses += 1
            if status == "ok":
                misses = 0
            audit[u] = dict(date=day, status=status, misses=misses)
    for r in feed["items"] + extra:
        record = audit.get(r["u"])
        if not record or r.get("linkWarning") == "deferred":
            continue
        status = record["status"]
        if status == "ok":
            r.pop("linkWarning", None)
            if state["review"].get(r["u"], {}).get("reason", "").startswith("Destination "):
                state["review"].pop(r["u"], None)
            r["linkChecked"] = record["date"]
            if r.get("adapter") and record["date"] == day:
                r["verified"] = day
            continue
        r["linkWarning"] = status
        if record["misses"] >= 2 and r.get("id") not in protected:
            r["rejected"] = True
        discovery.review(state, r["t"], r["u"], "Destination " + status, day, r.get("source", r["u"]))
