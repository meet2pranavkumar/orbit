"""Reconcile snapshots, keeping durable identities separate from public cards."""

import json, re, datetime as dt, hashlib, os
from pathlib import Path
from urllib.parse import urlsplit, parse_qsl, urlencode
from difflib import SequenceMatcher
from collections import defaultdict
import structured, search, refresh, discovery, transport, ambassadors

FEED = Path("public/feed.json")
STATE = Path("orbit-data/state.json")
REPORT = Path("daily-report.json")
IST = dt.timezone(dt.timedelta(hours=5, minutes=30))


def write(path, data):
    path.parent.mkdir(exist_ok=True, parents=True)
    temp = path.with_suffix(".tmp")
    temp.write_text(
        json.dumps(data, sort_keys=True, ensure_ascii=False, separators=(",", ":")), encoding="utf8"
    )
    temp.replace(path)


def normalize(url):
    p = urlsplit(url)
    fields = sorted(
        (k, v)
        for k, v in parse_qsl(p.query, keep_blank_values=True)
        if not k.lower().startswith(("utm_", "gh_src", "gclid", "fbclid", "mc_"))
    )
    return p._replace(
        netloc=p.hostname,
        path=p.path.rstrip("/"),
        query=urlencode(fields),
        fragment=p.fragment if p.fragment.startswith("/") else "",
    ).geturl()


def words(value):
    return " ".join(re.findall(r"[\w+#]+", value.casefold()))


def identity(row):
    return hashlib.sha256(normalize(row["u"]).encode()).hexdigest()[:24]


def similar(a, b):
    if a["k"] != b["k"] or words(a["x"]) != words(b["x"]):
        return False
    # Different job IDs can represent separate seats with the very same title.
    if a["k"] in (0, 3, 4):
        return False
    if (
        a["k"] == 1
        and a.get("tag") == "Free certificate"
        and b.get("tag") != "Free certificate"
        and a.get("curated")
    ):
        return False
    left, right = words(a["t"]), words(b["t"])
    if left == right:
        return True
    return (
        min(len(left), len(right)) > 18
        and re.findall(r"\d+", left) == re.findall(r"\d+", right)
        and abs(len(left) - len(right)) < 5
        and SequenceMatcher(None, left, right).ratio() >= 0.955
    )


def expired(row, now):
    if row.get("until"):
        return dt.datetime.fromisoformat(row["until"]) < now
    return row.get("tag") == "Closed" or any(
        row.get(f) and row[f] < now.astimezone(IST).date().isoformat()
        for f in ("deadline", "endOfEvent", "start")
    )


def initial():
    return {
        k: {}
        for k in (
            "history",
            "providers",
            "registry",
            "review",
            "hosts",
            "archive",
            "health",
            "missing",
            "boards",
        )
    }


def evidence(row, feed, day):
    x = row["x"]
    if row.get("adapter"):
        return row
    if x in refresh.sources:
        kind, _, source = refresh.sources[x]
        row["source"] = source
        if x in feed["ok"] and (row["k"] != 3 or row.get("board")) and not row.get("curated"):
            row["verified"] = day
    if row.get("checked") == day and row["tag"] in ("Free certificate", "Open"):
        row["verified"] = day
    if row["k"] == 0:
        body = row.get("description", "")
        for key, rule in [
            ("stipend", r"\bstipend\s*(?:of|:)?\s*(?:₹|\$|INR|USD)\s*[\d,.]+(?:\s*(?:per|/)\s*\w+)?"),
            ("duration", r"\d+[- ](?:months?|weeks?)\s+internship"),
        ]:
            m = re.search(rule, body, re.I)
            if m:
                row[key] = m[0]
        m = re.search(r"\b(remote|hybrid|on[- ]?site)\b", row["l"] + " " + row["t"], re.I)
        if m:
            row["mode"] = m[0]
    return row


def reconcile(old, feed, extra, state, report, now):
    day = feed["date"]
    history = state["history"]
    providers = state["providers"]
    for name in old["companies"]:
        providers.setdefault(words(name), "")
    previous = {identity(r): r for r in old["items"]}
    for uid, r in previous.items():
        history.setdefault(uid, r.get("first", ""))
        providers.setdefault(words(r["x"]), r.get("companyFirst", ""))
    for org in [*state["registry"].values(), *state["boards"].values()]:
        key = words(org["name"])
        if key not in providers:
            providers[key] = day
            report["new_companies"].append(org["name"])
    output = {}
    buckets = defaultdict(list)
    ids = {}

    def archive(uid, r, reason):
        if uid not in state["archive"]:
            state["archive"][uid] = dict(date=day, reason=reason, row=r)
            report["expired_archived" if reason == "expired" else "withdrawn"] += 1

    rows = feed["items"] + extra
    seen = {identity(r) for r in rows}
    for uid, r in previous.items():
        if uid in seen:
            continue
        if expired(r, now):
            archive(uid, r, "expired")
            continue
        if (
            r.get("adapter")
            or r["x"] in feed["failed"]
            or r["x"] not in feed["ok"]
            and r["x"] != "Simplilearn"
        ):
            rows.append(r)
        elif r["k"] == 0:
            # If the employer responded but no longer lists a qualifying role,
            # remove it from the active feed. Failed boards retain their last good data.
            archive(uid, r, "withdrawn")
        elif r["k"] == 2:
            archive(uid, r, "rotated")
        else:
            miss = state["missing"].get(uid, [])
            if day not in miss:
                miss.append(day)
            state["missing"][uid] = miss
            if len(miss) < 2:
                rows.append(dict(r, pending=True))
            else:
                archive(uid, r, "withdrawn")
    # Existing URLs/roadmap IDs take priority over alternative search hits.
    rows.sort(key=lambda r: identity(r) not in previous)
    for item in rows:
        r = item.copy()
        uid = identity(r)
        oldrow = previous.get(uid, {})
        if r.get("rejected"):
            if oldrow:
                archive(uid, oldrow, "withdrawn")
            continue
        if expired(r, now):
            archive(uid, r, "expired")
            continue
        if uid in seen:
            state["missing"].pop(uid, None)
        if (
            uid in state["archive"]
            and state["archive"][uid]["reason"] == "expired"
            and not (r.get("deadline") or r.get("start"))
        ):
            continue
        if uid in seen and not r.get("pending") and not r.get("linkWarning"):
            evidence(r, feed, day)
        if not oldrow and r["k"] == 3 and r.get("tag") == "Check dates":
            discovery.review(
                state, r["t"], r["u"], "Check student program dates", day, r.get("source", r["u"])
            )
            continue
        if not oldrow and (r.get("linkWarning") or (not r.get("verified") and not r.get("curated"))):
            discovery.review(state, r["t"], r["u"], "Check active listing", day, r.get("source", r["u"]))
            continue
        if not oldrow and not discovery.public(r["u"]):
            continue
        org = words(r["x"])
        bucket = buckets[(org, r["k"])]
        if uid in output or (r.get("id") and r["id"] in ids):
            report["duplicates"] += 1
            continue
        if not oldrow and any(similar(r, b) for b in bucket):
            discovery.review(
                state, r["t"], r["u"], "Possible alternate URL", day, r.get("source", r["u"])
            )
            report["duplicates"] += 1
            continue
        if oldrow:
            r["u"] = oldrow["u"]
        if r["u"] in state["review"] and r.get("verified") and not r.get("linkWarning"):
            state["review"].pop(r["u"], None)
        if not r.get("verified") and oldrow.get("verified"):
            r["verified"] = oldrow["verified"]
        if uid not in history:
            history[uid] = day

            report[
                ["new_internships", "new_courses", "new_news", "new_ambassadors", "new_events"][r["k"]]
            ] += 1
            if r["tag"] == "Free certificate" or r.get("exam"):
                report["new_certifications"] += 1
        if org not in providers:
            providers[org] = day
            if r["k"] != 2:
                report["new_companies"].append(r["x"])
        if providers[org]:
            r["companyFirst"] = providers[org]
        if history[uid]:
            r["first"] = history[uid]
        if r.get("id"):
            ids[r["id"]] = uid
        if r.get("linkWarning") or r["x"] in feed["failed"]:
            r.pop("verified", None)
            r["pending"] = True
        if r.get("tag") == "Free certificate" and not r.get("exam"):
            r["certificateCost"] = "Free"
        if r["k"] == 1 and r["tag"] in ("Free course", "Free module", "Free resource"):
            r["fees"] = "Free"
        if r["tag"] in ("Published", "Posted") or r.get("adapter") == "github":
            r["published"] = r["d"]
        r.setdefault("source", r.get("info") or r["u"])
        r["uid"] = uid
        state["archive"].pop(uid, None)
        bucket.append(r)
        output[uid] = r
    feed.update(items=list(output.values()), updated=now.astimezone(IST).isoformat(timespec="seconds"))
    feed["companies"] = sorted(set(feed["companies"]) | {r["x"] for r in output.values() if r["k"] == 0})
    for k in (0, 1):
        before = sum(r["k"] == k for r in previous.values())
        if sum(r["k"] == k for r in output.values()) < 0.70 * before:
            raise refresh.CoverageError("Unexpected category loss")
    return refresh.validate(feed)


def report_for(day):
    return dict(
        day=day,
        status="failed",
        new_companies=[],
        sources_checked=0,
        failed_sources=[],
        quota={},
        **dict.fromkeys(
            "new_courses new_certifications new_internships new_ambassadors new_events new_news duplicates expired_archived withdrawn".split(),
            0,
        )
    )


def run():
    day = refresh.india_today()
    report = report_for(day)
    state = initial()
    try:
        old = refresh.read_feed(FEED)
        if STATE.exists():
            state.update(json.loads(STATE.read_text()))
        elif old.get("updated"):
            raise ValueError("Restore orbit-data/state.json alongside feed.json")
        if state.get("snapshot") and state["snapshot"] != old.get("updated"):
            raise ValueError("Registry and feed snapshots differ. Restore both from one commit.")
        if os.environ.get("GITHUB_EVENT_NAME") == "push" and old["date"] == day and old.get("updated"):
            report["status"] = "reused"
            return
        search.web(state, day)
        extras = (
            discovery.repos(state, day)
            + discovery.carpentries(state, day)
            + structured.collect(state, day)
        )
        search.boards(state, day)
        feed = refresh.refresh(old)
        import verify_links

        verify_links.check(old, feed, extras, state)
        report["failed_sources"] = feed["failed"].copy()
        feed = reconcile(old, feed, extras, state, report, dt.datetime.now(IST))
        state["review"] = dict(sorted(state["review"].items(), key=lambda p: p[1]["date"])[-1500:])
        for url, status in transport.health.items():
            record = state["health"].setdefault(url, {})
            record.update(
                last=day, status=status, failures=0 if status == "ok" else record.get("failures", 0) + 1
            )
        state["health"] = {
            k: v
            for k, v in state["health"].items()
            if (dt.date.fromisoformat(day) - dt.date.fromisoformat(v["last"])).days <= 30
        }
        write(Path(".orbit-cache/backup.json"), old)
        state["snapshot"] = feed["updated"]
        write(STATE, state)
        refresh.save_snapshot(FEED, feed)
        report["status"] = "validated"
    except Exception as e:
        report["error"] = str(e)[:200]
        raise
    finally:
        report["quota"] = transport.quota
        report["new_company_count"] = len(report["new_companies"])
        report["sources_checked"] = len(transport.health)
        report["failed_sources"] += [k for k, v in transport.health.items() if v != "ok"]
        report["review_pending"] = len(state["review"])
        write(REPORT, report)
        print(json.dumps(report, indent=2))


if __name__ == "__main__":
    run()
