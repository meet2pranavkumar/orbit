"""Rotating index searches. No arbitrary result URL is fetched."""

import datetime as dt, json, os, re, time
import urllib.request, urllib.error
from urllib.parse import urlsplit, urlencode
import discovery, transport, refresh

YC = "https://yc-oss.github.io/api/companies/hiring.json"
transport.API.add("yc-oss.github.io")
transport.allowed.add("yc-oss.github.io")
TOKEN = re.compile(r"https://(?:job-boards|boards)\.greenhouse\.io/([A-Za-z0-9_-]{2,60})(?:/|$)")


def key(name):
    return re.sub("[^a-z0-9]", "", name.lower())


def web(state, day):
    secret = os.environ.get("TAVILY_API_KEY", "")
    if not secret:
        return
    budget = state.setdefault("budget", {})
    month = day[:7]
    if budget.get("day") == day:
        return
    date = dt.date.fromisoformat(day)
    budget["day"] = day
    domains = [
        urlsplit(v["website"]).hostname
        for v in state["registry"].values()
        if discovery.public(v["website"])
    ]
    topic = discovery.TOPICS[date.toordinal() % len(discovery.TOPICS)].replace("-", " ")
    queries = [
        f'{term} {topic if i%3==0 else "students"} {date:%B %Y} official apply'
        for i, term in enumerate(discovery.TERMS)
    ]
    queries += ["site:job-boards.greenhouse.io internship India " + str(date.year)]
    if domains:
        queries.append(
            "site:" + domains[date.toordinal() % len(domains)] + " careers courses certifications"
        )

    class NoRedirect(urllib.request.HTTPRedirectHandler):
        def redirect_request(self, *args):
            return None

    client = urllib.request.build_opener(NoRedirect())
    for q in queries:
        if budget.get(month, 0) >= 800:
            break
        url = "https://api.tavily.com/search"
        request = urllib.request.Request(
            url,
            data=json.dumps(
                dict(
                    query=q,
                    search_depth="basic",
                    max_results=6,
                    include_answer=False,
                    include_usage=True,
                )
            ).encode(),
            headers={"Authorization": "Bearer " + secret, "Content-Type": "application/json"},
        )
        budget[month] = budget.get(month, 0) + 1
        label = url + "?" + urlencode({"q": q})
        try:
            with client.open(request, timeout=12) as response:
                data = json.load(response)
            for item in data["results"]:
                discovery.review(
                    state,
                    item.get("title"),
                    item["url"],
                    "Search lead. Verify domain, terms and open enrollment",
                    day,
                    label,
                )
            transport.health[label] = "ok"
        except (OSError, ValueError, KeyError, TypeError):
            transport.health[label] = "Search unavailable or quota exhausted"
            break
        time.sleep(1)
    transport.quota["optional_search_local_budget"] = 800 - budget.get(month, 0)


def boards(state, day):
    # Indexes only supply leads. Require an independent directory match AND a live
    # first-party job destination on the corresponding Greenhouse board.
    tokens = set()
    for url in state["review"]:
        m = TOKEN.match(url)
        if m:
            tokens.add(m[1])
    url = discovery.HN + urlencode(dict(query="greenhouse.io", tags="comment", hitsPerPage=80))
    try:
        for post in json.loads(transport.get(url))["hits"]:
            tokens.update(TOKEN.findall(post.get("comment_text") or ""))
    except (ValueError, OSError, KeyError, TypeError):
        pass
    directory = {}
    try:
        for co in json.loads(transport.get(YC)):
            if co["status"] == "Active" and discovery.public(co["website"]):
                directory[key(co["name"])] = co
    except (ValueError, OSError, KeyError, TypeError):
        pass
    registry = state["boards"]
    existing = set(refresh.boards["greenhouse"].values()) | set(registry)
    # Rotate through hiring organizations even if no index linked directly to a job.
    candidates = sorted(k for k in directory if len(k) >= 5 and k not in existing)
    if candidates:
        n = dt.date.fromisoformat(day).toordinal() * 3 % len(candidates)
        tokens.update((candidates[n:] + candidates[:n])[:3])
    for token in sorted(tokens - existing, key=lambda t: t in candidates)[:10]:
        if key(token) not in directory:
            continue
        co = directory[key(token)]
        name = co["name"]
        if name in refresh.sources:
            continue
        base = "https://boards-api.greenhouse.io/v1/boards/" + token
        try:
            meta = json.loads(transport.get(base))
            if key(meta["name"]) != key(name):
                continue
            host = urlsplit(co["website"]).hostname.removeprefix("www.")
            jobs = json.loads(transport.get(base + "/jobs"))["jobs"]
            if not any(
                discovery.public(j["absolute_url"])
                and ("." + urlsplit(j["absolute_url"]).hostname).endswith("." + host)
                for j in jobs
            ):
                continue
            registry[token] = dict(
                name=name,
                website=co["website"],
                first=day,
                endpoint=base + "/jobs?content=true",
                evidence=co["url"],
            )
        except (ValueError, OSError, KeyError, TypeError):
            continue
    for token, record in registry.items():
        if not re.fullmatch("[A-Za-z0-9_-]+", token) or record["name"] in refresh.sources:
            continue
        name = record["name"]
        refresh.sources[name] = (
            "greenhouse",
            token,
            "https://boards-api.greenhouse.io/v1/boards/" + token + "/jobs?content=true",
        )
        refresh.companies.append(name)
