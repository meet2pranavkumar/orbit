# B.Tech update · 20 December 2026

Rechecked all 444 original internship URLs against full employer descriptions from 48 boards. Of 124 retained roles, one explicitly names B.Tech and 123 list related undergraduate degrees. Three are in the India filter. The remaining 320 roles were excluded by the eligibility screen. All 1,184 other listings were preserved. The original daily report and the following earlier discovery results describe collection before this eligibility update.

All 26 Python tests, TypeScript, frontend tests, production asset checks and Chromium checks at mobile and desktop widths passed. The hosted deployment remains pending.

# Orbit validation · 20 December 2026 IST

The workspace contained an independent GitHub Pages package and a separate hosted starter. The GitHub Pages package was upgraded in place. It had React/Vite, version 3 static JSON, Python collection from a fixed employer list, reviewed learning and campus catalogs, RSS, browser storage and a daily Pages workflow that depended on Actions cache. The upgraded package retains the schema and storage keys and persists data through Git.

## Evidence from real collection

Live source collection ran in batches. The new adapters and existing refreshers used public data. The feed and daily report were assembled by passing these collected responses and link checks through the reconciliation and validation code. This was a local run, not a GitHub-hosted workflow. No synthetic opportunities were added.

- Starting feed included 444 internships, 1,113 learning listings, 30 headlines and 23 campus programs.
- Final feed includes 444 internships, 1,133 learning listings, 30 headlines and 21 campus programs. Five headlines rotated in and five rotated out. Twenty learning items were added, including five with explicit free certificate evidence, four Microsoft modules and eleven public learning resources. Two expired campus programs were archived.
- Five new provider names entered the registry or feed. The SmartContract organization was absent from the starting providers. GitHub repository search surfaced [its course](https://github.com/smartcontractkit/full-blockchain-solidity-course-py). The [organization API](https://api.github.com/orgs/smartcontractkit) returned a verified organization, ID 25111032, with https://chain.link/ as its profile website. The [repository API](https://api.github.com/repos/smartcontractkit/full-blockchain-solidity-course-py) returned repository 389803219 and the MIT license. The material dates from 2021. Orbit labels it newly discovered and does not claim a new launch or a certificate.
- The Carpentries provided ten stable learning resources. Several workshops lacked sufficient registration evidence. No new event, internship or ambassador listing passed this particular run. Three new employer board probes returned 404. The directory discovery mechanism did not add a new employer board in this sample.
- Four duplicates were suppressed. Real cross-domain overlaps included Google's Comprehensive Rust and Hugging Face's Agents Course. A second reconciliation of the collected batches preserved the URL set, produced zero new listings and did not archive the same expired items again.
- Seven original feed requests initially failed. Six succeeded when retried independently. The Verge rate limited access, so previous headlines were retained. The final report records 236 endpoint checks and 64 review entries, including uncertain links. The GitHub remaining quota values are snapshots from the last returned headers. The optional broader web API was not run.
- The registry is stored outside the site artifact. It is visible to anyone reading a public repository.

## Checks completed locally

The Python suite passed 22 tests covering validation, metadata updates, duplicate handling, expiration, missing sources and failed writes. TypeScript checks, JavaScript model tests, actionlint, npm ci, Vite build and nested repository asset checks passed. Headless Chromium tested a site served under /orbit/ at 390 and 1360 pixel widths, including filters, search and bookmarks after reload. A clean extraction used a temporary local Git repository to exercise the same-day push path, commit and non-force push to a local bare remote. The remote feed matched the deployed build bytes.

No remote GitHub repository was connected. GitHub branch permissions, scheduled execution, hosted deployment and the public URL remain unverified. Public source access and publisher terms can change. The collectors cannot guarantee fresh openings or verify arbitrary third-party domains without evidence.
