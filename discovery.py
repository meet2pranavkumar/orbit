"""Discovery via public search indexes and independently checked source adapters."""

import datetime as dt
import json, re, time
from urllib.parse import urlencode, urlsplit
import transport, refresh, certificates

GH = "https://api.github.com/"
HN = "https://hn.algolia.com/api/v1/search_by_date?"
TERMS = [
    "free certificate",
    "free certification course",
    "AI certification",
    "machine learning course",
    "data science certificate",
    "cloud certification",
    "cybersecurity certification",
    "government training",
    "student sponsorship",
    "paid internship",
    "unpaid internship",
    "campus ambassador",
    "virtual internship",
    "hackathon",
    "coding competition",
    "artificial intelligence",
    "developer student program",
    "free workshop",
    "free webinar",
    "free course with certificate",
    "technology news",
    "student developer program",
]
TOPICS = [
    "machine-learning",
    "data-science",
    "artificial-intelligence",
    "cloud",
    "cybersecurity",
    "python",
    "devops",
    "web-development",
]
EDU = re.compile(
    r"\b(course|courses|curriculum|lessons|tutorials?|training|workshop|bootcamp|certification|zoomcamp)\b",
    re.I,
)
IGNORE = re.compile(
    r"\b(awesome|answers?|dumps?|crack|torrent|pirated|airdrop|guaranteed|leaked|coupon|giveaway|solutions|unofficial)\b",
    re.I,
)
LICENSES = {
    "Apache-2.0",
    "MIT",
    "BSD-3-Clause",
    "CC0-1.0",
    "CC-BY-4.0",
    "CC-BY-SA-4.0",
    "GPL-3.0",
    "MPL-2.0",
    "BSD-2-Clause",
    "ISC",
}


def queries(day):
    now = dt.date.fromisoformat(day)
    n = now.toordinal()
    topic = TOPICS[n % len(TOPICS)]
    since = now - dt.timedelta(days=45)
    yield GH + "search/repositories?" + urlencode(
        dict(q="course in:description stars:>1000 archived:false", sort="stars")
    )
    for text in [
        f"course topic:{topic} archived:false stars:>15",
        f"training created:>={since} stars:>5",
        f"{TERMS[n%len(TERMS)]} {now.year} archived:false",
    ]:
        yield GH + "search/repositories?" + urlencode(dict(q=text, sort="updated"))
    cutoff = int(dt.datetime.combine(since, dt.time(), dt.timezone.utc).timestamp())
    for i in range(6):
        term = TERMS[(n * 5 + i) % len(TERMS)]
        yield HN + urlencode(
            dict(query=term, tags="story", numericFilters=f"created_at_i>{cutoff}", hitsPerPage=12)
        )


def public(url):
    if not refresh.safe_url(url):
        return False
    h = urlsplit(url).hostname
    return bool(
        re.fullmatch(r"[a-z0-9.-]+\.[a-z]{2,}", h)
        and "xn--" not in h
        and h not in {"bit.ly", "tinyurl.com", "t.co", "goo.gl", "localhost.localdomain"}
        and not IGNORE.search(url)
    )


def review(state, title, url, reason, day, origin):
    if (
        not public(url)
        or not title
        or len(url) > 1200
        or re.search(r"(?i)[?&](token|key|signature|email|auth|code)=", url)
    ):
        return
    state["review"][url] = dict(title=title[:200], reason=reason, date=day, source=origin)


def repos(state, day):
    orgs = state["registry"]
    checked = {}
    result = []

    def api(path):
        return json.loads(transport.get(GH + path))

    def consider(repo, origin):
        owner = repo["owner"]
        login = owner["login"]
        full = repo["full_name"]
        url = repo["html_url"]
        title = repo["name"].replace("-", " ").replace("_", " ").strip()
        desc = repo.get("description") or ""
        if (
            owner["type"] != "Organization"
            or repo.get("fork")
            or repo.get("archived")
            or repo.get("disabled")
            or not re.fullmatch("[a-zA-Z0-9-]+/[a-zA-Z0-9_.-]+", full)
            or full != login + "/" + repo["name"]
            or url != "https://github.com/" + full
            or not public(url)
            or not title
            or IGNORE.search(title + " " + desc)
            or not EDU.search(title + " " + desc)
        ):
            return
        if login not in checked:
            checked[login] = api("orgs/" + login)
        org = checked[login]
        name = org.get("name") or login
        site = org.get("blog") or ""
        if not (org.get("is_verified") is True and org["id"] == owner["id"] and public(site)):
            return review(state, title, url, "Organization or website unconfirmed", day, origin)
        entry = orgs.setdefault(login, dict(first=day, orgId=owner["id"], kind="github"))
        if entry["orgId"] != owner["id"]:
            return review(state, title, url, "Identity changed", day, origin)
        entry.update(
            name=name,
            website=site,
            checked=day,
            endpoint=GH + "orgs/" + login + "/repos",
            evidence=org["url"],
        )
        if (repo.get("license") or {}).get("spdx_id") not in LICENSES or repo["stargazers_count"] < 10:
            return review(state, title, url, "Check licensing and course scope", day, origin)
        # Re-read canonical repository metadata. No inferred course enrollment or certificate.
        live = api("repos/" + full)
        if (
            live["id"] != repo["id"]
            or live["html_url"] != url
            or live["owner"]["id"] != owner["id"]
            or live.get("archived")
            or live.get("disabled")
            or live.get("private")
            or not live.get("size")
            or (live.get("license") or {}).get("spdx_id") not in LICENSES
        ):
            return
        state["review"].pop(url, None)
        entry["resource"] = url
        if (
            len(title) > 25
            and live.get("description")
            and len(live["description"]) < 125
            and re.search("course", live["description"], re.I)
        ):
            title = live["description"]
        result.append(
            dict(
                x=name,
                t=title,
                u=url,
                k=1,
                id="repo-" + str(repo["id"]),
                tag="Free resource",
                description=(live.get("description") or "")[:450],
                d=live["created_at"][:10],
                l="Open learning material · " + live["license"]["spdx_id"],
                source=live["url"],
                verified=day,
                topics=" ".join(live.get("topics", [])),
                adapter="github",
                provider=login,
            )
        )

    def ingest(records, origin):
        for repo in records:
            if transport.counts["core"] >= (14 if "/orgs/" in origin else 40):
                break
            try:
                consider(repo, origin)
            except (ValueError, KeyError, TypeError, OSError) as exc:
                print("Repository check:", str(exc)[:90])

    # Oldest monitored organizations first, with room for new search hits.
    for login in sorted(orgs, key=lambda k: orgs[k].get("monitored", ""))[:6]:
        if not re.fullmatch("[a-zA-Z0-9-]+", login):
            continue
        path = "orgs/" + login + "/repos?sort=pushed&per_page=50"
        try:
            records = api(path)
            orgs[login]["monitored"] = day
            ingest([r for r in records if r["owner"]["login"] == login][:50], GH + path)
        except (ValueError, OSError) as exc:
            print("Registry:", exc)
    for url in queries(day):
        try:
            data = json.loads(transport.get(url))
            if url.startswith(GH):
                ingest(data["items"], url)
                time.sleep(6.1)
            else:
                for item in data["hits"]:
                    link = item.get("url") or ""
                    review(
                        state,
                        item.get("title"),
                        link,
                        "Confirm official publisher, terms and availability",
                        day,
                        url,
                    )
        except (KeyError, ValueError, OSError, TypeError) as exc:
            print("Search:", exc)
    return result


def carpentries(state, day):
    results = []
    for feed in ("all_upcoming_workshops", "community_lessons"):
        origin = "https://feeds.carpentries.org/" + feed + ".json"
        try:
            for event in json.loads(transport.get(origin)):
                if feed == "community_lessons":
                    if "stable" not in event["life_cycle_tag"]:
                        continue
                    org = event["carpentries_org"]
                    link = event["rendered_site"]
                    if (
                        org not in ("carpentries-incubator", "carpentries-lab")
                        or not public(link)
                        or urlsplit(link).hostname != org + ".github.io"
                    ):
                        continue
                    transport.allowed.add(urlsplit(link).hostname)
                    try:
                        text = transport.get(link).decode("utf8", "ignore")
                    except (OSError, ValueError):
                        continue
                    if not re.search(r"<title>[^<]+</title>", text, re.I) or not re.search(
                        "episode|lesson", text, re.I
                    ):
                        continue
                    results.append(
                        dict(
                            k=1,
                            x=event["org_full_name"],
                            u=link,
                            t=event["description"] or event["repo"],
                            id="lesson-" + event["full_name"],
                            d="",
                            tag="Free resource",
                            source=origin,
                            verified=day,
                            adapter="lessons",
                            topics=" ".join(event["lesson_tags"]),
                            l="Open lesson · The Carpentries",
                        )
                    )
                    continue
                link = event["url"]
                if not public(link) or event["start_date"] < day:
                    continue
                name = event["host_name"] or event["venue"]
                title = event["curriculum"].replace("-", " ") + " · " + event["start_date"]
                state["hosts"].setdefault(name, dict(first=day, feed=origin)).update(
                    workshop=link, checked=day
                )
                review(
                    state,
                    title,
                    link,
                    "Confirm attendance restrictions, fee and registration",
                    day,
                    origin,
                )
                if not re.fullmatch(r"https://[a-zA-Z0-9-]+\.github\.io/[a-zA-Z0-9_-]+/?", link):
                    continue
                transport.allowed.add(urlsplit(link).hostname)
                try:
                    page = certificates.clean(transport.get(link).decode("utf8", "ignore"))
                except (OSError, ValueError):
                    continue
                if not re.search(
                    r"registration is open|register now|register here", page, re.I
                ) or re.search("closed|sold out|waitlist|invite only|restricted to", page, re.I):
                    continue
                state["review"].pop(link, None)
                results.append(
                    dict(
                        k=4,
                        x=name,
                        t=title,
                        u=link,
                        d="",
                        tag="Workshop",
                        l=event["venue"] or name,
                        source=origin,
                        verified=day,
                        adapter="workshops",
                        start=event["start_date"],
                        endOfEvent=event["end_date"],
                        india=event["country"] == "IN",
                    )
                )
        except (OSError, KeyError, ValueError, TypeError) as e:
            print("Workshop or lesson feed:", e)
    return results
