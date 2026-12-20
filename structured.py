"""Official JSON-LD on reviewed paths. No crawling of unrestricted search results."""

import datetime as dt, re, json
from pathlib import Path
from urllib.parse import urlsplit, urljoin
import btech
import ambassadors, certificates, discovery, refresh, transport
from match import skills

OPEN = re.compile(
    r"\b(?:enroll? now|start course|apply now|applications (?:are )?open|register (?:now|here)|registration (?:is )?open)\b",
    re.I,
)
CLOSED = re.compile(
    r"\b(?:closed|sold out|waitlist|no longer available|applications ended|not accepting|enrollment paused)\b",
    re.I,
)


def extract(url, name, body, day):
    text = certificates.clean(re.sub(r"<(script|style)\b.*?</\1>", " ", body, flags=re.S | re.I))
    if not OPEN.search(text) or CLOSED.search(text):
        return
    for block in re.findall(r"<script[^>]+application/ld\+json[^>]*>(.*?)</script>", body, re.S | re.I):
        try:
            doc = json.loads(block)
        except ValueError:
            continue
        for obj in (
            doc if isinstance(doc, list) else doc.get("@graph", [doc]) if isinstance(doc, dict) else []
        ):
            if not isinstance(obj, dict):
                continue
            kind = obj.get("@type")
            if kind not in ("Course", "JobPosting", "Event", "EducationEvent", "Hackathon"):
                continue
            title = obj.get("name") or obj.get("title")
            if (
                not title
                or discovery.IGNORE.search(title)
                or obj.get("url", url).rstrip("/") != url.rstrip("/")
            ):
                continue
            desc = certificates.clean(obj.get("description") or "")
            dates = {}
            for field, label in [
                ("datePosted", "d"),
                ("datePublished", "d"),
                ("validThrough", "deadline"),
                ("endDate", "endOfEvent"),
                ("startDate", "start"),
            ]:
                if obj.get(field):
                    dates[label] = dt.date.fromisoformat(obj[field][:10]).isoformat()
            if (
                dates.get("d", "") > day
                or dates.get("deadline", day) < day
                or dates.get("start", day) < day
            ):
                continue
            if kind == "JobPosting" and not dates.get("deadline"):
                continue
            if kind not in ("JobPosting", "Course") and "start" not in dates:
                continue
            place = obj.get("location") or obj.get("jobLocation") or {}
            location = place.get("name") if isinstance(place, dict) else None
            mode = "Remote" if obj.get("jobLocationType") == "TELECOMMUTE" else None
            label = location or mode or obj.get("timeRequired") or "See official listing"
            row = dict(
                t=title,
                x=name,
                u=url,
                l=label,
                source=url,
                adapter="structured",
                verified=day,
                description=desc[:450],
                skills=skills(title, desc, name)[0],
                **dates
            )
            row.setdefault("d", "")
            if mode:
                row.update(mode=mode, remote=True)
            if obj.get("timeRequired"):
                row["duration"] = obj["timeRequired"]
            if obj.get("coursePrerequisites") and isinstance(obj["coursePrerequisites"], str):
                row["eligibility"] = obj["coursePrerequisites"][:350]
            offer = obj.get("offers", {})
            if isinstance(offer, dict) and "price" in offer:
                price = str(offer["price"])
                row["fees"] = (
                    "Free"
                    if re.fullmatch("0(?:[.]0+)?", price)
                    else (price + " " + offer.get("priceCurrency", "")).strip()
                )
                if "OutOfStock" in str(offer.get("availability")):
                    continue
            if kind == "Course":
                if row.get("fees") != "Free":
                    continue
                row.update(k=1, tag="Free course")
                # Require separate, course-specific certificate evidence.
                claim = re.search(
                    r"[^.!?]{0,65}\b(?:includes a free (?:completion )?certificate|earn a free (?:completion )?certificate|certificate at no (?:extra )?cost)\b[^.!?]{0,120}",
                    desc,
                    re.I,
                )
                if claim and not re.search(
                    r"paid|upgrade|fee|extra charge|not free|trial|subscription|purchase|optional|premium",
                    desc,
                    re.I,
                ):
                    row.update(
                        tag="Free certificate",
                        certificate=claim[0],
                        certificateCost="Free",
                        ai=bool(certificates.AI.search(title)),
                    )
                elif re.search(r"paid certificate|certificate (?:costs|fee)", desc, re.I):
                    row["certificateCost"] = "Paid"
            elif ambassadors.student_role(title):
                row.update(
                    ambassadors.board_program(
                        name, title, url, label, row["d"], desc, day, bool(refresh.INDIA.search(label))
                    )
                )
                row.update(tag="Open", timing="Applications open on the official listing.")
            elif kind == "JobPosting" and refresh.INTERN.search(title):
                qualifications=" ".join(certificates.clean(obj[field]) for field in ("educationRequirements","qualifications") if isinstance(obj.get(field),str))
                degree=btech.eligibility(title,qualifications+" "+desc,day)
                if not degree:
                    continue
                row.update(
                    **degree, k=0, tag="Posted" if row["d"] else "Open", india=bool(refresh.INDIA.search(label))
                )
                pay = obj.get("baseSalary")
                if (
                    isinstance(pay, dict)
                    and isinstance(pay.get("value"), dict)
                    and pay["value"].get("value")
                ):
                    row["stipend"] = " ".join(
                        [
                            str(pay["value"]["value"]),
                            pay.get("currency", ""),
                            pay["value"].get("unitText", ""),
                        ]
                    ).strip()
            elif kind != "JobPosting":
                for term, tag in [
                    ("hackathon", "Hackathon"),
                    ("competition|coding contest", "Competition"),
                    ("webinar", "Webinar"),
                    ("workshop", "Workshop"),
                    ("student|developer program", "Student program"),
                ]:
                    if re.search(term, title, re.I):
                        row.update(k=4, tag=tag)
                        break
            if "k" in row:
                return row


def collect(state, day):
    results = []
    pages = state.setdefault("pages", {})
    for source in json.loads(Path("content/permissions.json").read_text()):
        if not source.get("permission") or not discovery.public(source["prefix"]):
            continue
        prefix = source["prefix"]
        host = urlsplit(prefix).hostname
        if not prefix.endswith("/") or not urlsplit(prefix).path:
            continue
        transport.allowed.add(host)

        def permitted(url):
            return (
                discovery.public(url)
                and url.startswith(prefix)
                and urlsplit(url).hostname == host
                and "%" not in urlsplit(url).path
                and ".." not in url
            )

        for url in [*source["indexes"], *state["review"]]:
            if permitted(url):
                pages.setdefault(url, dict(checked=""))
        for url in sorted([u for u in pages if permitted(u)], key=lambda u: pages[u]["checked"])[:10]:
            pages[url]["checked"] = day
            try:
                text = transport.get(url).decode("utf8", "replace")
                if url in source["indexes"]:
                    for href in re.findall(r"""href=["']([^"' ]+)""", text, re.I):
                        link = urljoin(url, href).split("#")[0]
                        if permitted(link) and re.search(
                            "course|career|certif|intern|hackathon|workshop|student|ambassador|webinar|training|contest",
                            link,
                            re.I,
                        ):
                            pages.setdefault(link, dict(checked=""))
                row = extract(url, source["name"], text, day)
                if row:
                    results.append(row)
                    state["review"].pop(url, None)
                else:
                    discovery.review(
                        state, source["name"], url, "No conclusive structured listing", day, url
                    )
            except (ValueError, TypeError, KeyError, AttributeError, OSError) as e:
                print("Structured source:", host, type(e).__name__)
    return results
