"""Render aggregate counts, never untrusted HTML from search results."""

from pathlib import Path
import json

p = Path("daily-report.json")
if p.exists():
    report = json.loads(p.read_text())
    print("## Orbit discovery ·", report["day"], report["status"])
    print("\n| Metric | Result |\n| --- | ---: |")
    for k, v in report.items():
        if isinstance(v, (int, list)):
            print("|", k.replace("_", " ").capitalize(), "|", len(v) if isinstance(v, list) else v, "|")
    print("\nRemaining quotas", report["quota"])
    print("\nSee the workflow log for unavailable sources and the discovery step status.")
else:
    print("No discovery report was produced.")
