# Orbit · automatic discovery for GitHub Pages

This is the existing Orbit Vite/React Pages project with a Python discovery pipeline. The static site reads public/feed.json. It has no chat subscription, model inference, server, database or always-on computer dependency. This package does not change a separate ChatGPT-hosted site.

## B.Tech internship eligibility

The internship section shows postings that mention B.Tech students or accept current undergraduate students in engineering, computing or a related technical field. Use **B.Tech named** to require direct evidence of that degree. A related degree match is an inference. Read the employer excerpt and check branch, graduation cohort, work authorization, location and degree equivalence. Saved roles remain in browser storage even if removed from active results.

The daily employer board and structured-job adapters run btech.py on full descriptions before shortening them. Missing degree evidence, unrelated qualifications and postgraduate-only roles are excluded. The feed validator requires a match basis and eligibility excerpt. A successful board check drops nonqualifying roles, while unavailable boards keep previously accepted roles. The general coverage guard still stops a sudden loss of more than 30 percent of internships.

## Activate the daily job

1. Extract the ZIP. In the intended **public** GitHub repository, commit the contents at the repository root on its default branch. Include hidden .github/workflows/orbit-pages.yml, the lockfile, public/feed.json and orbit-data/state.json. Do not upload the ZIP itself. Keep the original repository name, URL and browser profile to keep local bookmarks. If the remote already has newer data, merge the changes first. Do not overwrite that data with this snapshot.
2. Enable GitHub Actions in Settings → Actions → General. Allow the included GitHub-owned actions. The build needs contents write to commit validated snapshots. Organization rules and protected branches can block it. No personal access token is required. Use a dedicated public Pages repository if the current repository cannot allow automation writes. All committed files, including the review queue, are public.
3. Under Settings → Pages → Build and deployment choose **GitHub Actions**. A setup push can fail if Pages has not yet been enabled.
4. Open Actions → **Orbit daily refresh and deploy** → **Run workflow**, select the default branch and run. This performs live collection. Review the job summary and the deploy job URL. Open the site, check the timestamp and test the course and bookmark tabs. Only the contents of dist are uploaded as the Pages artifact.
5. Check the next scheduled run. The cron is 30 2 * * * UTC, about 08:00 India time. GitHub may delay or drop a scheduled invocation. Scheduled workflows on public repositories can be disabled after 60 days of inactivity. Check Actions if updates stop. The workflow commits data using the built-in token and deploys explicitly in the same workflow. Its own commit does not recursively trigger push runs.

For an existing checkout, review git status and git diff before committing. Never commit .env, API tokens, private applications, CVs or personal data. Only run code you trust on the default branch. There is no pull-request trigger with write permissions.

## Cost and optional web search

As checked on 20 December 2026, GitHub Free supports Pages on public repositories, and standard GitHub-hosted runners are free there. Pages has a 1 GB site size limit and soft monthly bandwidth limit of 100 GB. This project builds on ubuntu-latest, uses no paid runners and hosts only static files. Usage policies and free plans can change. Do not enable paid overages. A commercial SaaS deployment requires checking Pages restrictions.

Default operation is keyless. GitHub repository search allows 10 anonymous searches per minute and core REST allows 60 requests per hour per IP. Orbit caps itself at 8 search and 46 core attempts per process, spaces search requests and checks returned rate headers. Shared runner IPs may already be limited. HN Search and publisher feeds are best-effort public endpoints. No guaranteed quotas are assumed. A 429 or Retry-After pauses the host for this run. The report contains the last remaining counts returned, never an invented provider balance.

For broader general web searches, optionally create a free development key at https://app.tavily.com/ on the no-card plan. Use Settings → Secrets and variables → Actions → New repository secret. Name it TAVILY_API_KEY and paste the key as its value. Never place a key in the frontend, commit or report. Leave billing disabled. The published free allowance is 1,000 credits per month. Orbit requests basic search only, with answers disabled, at most 24 queries per successful discovery day and a local 800-attempt monthly ceiling. The local count only persists on a successful commit. A failed or repeated run and other clients can consume credits. The dashboard is authoritative. Delete the secret to turn off this adapter. It was not exercised in this package because no key was provided.

## What runs

- pipeline.py coordinates source discovery, refresh, verification, reconciliation, backups, history and reporting. refresh.py --check is offline. Running refresh.py with no arguments uses the full pipeline.
- discovery.py searches the GitHub repository API with a broad query and date/topic searches. It checks organization identity, the platform verification flag, HTTPS profile website, canonical repository ID, license, stars and accessibility. The organization website is self-reported on a verified profile. This does not independently prove control of every linked domain. Monitoring stays on the public API. Six least recently visited organizations are sampled per run. A resource repository is labeled Free resource, with no enrollment or certificate promise. Original repository creation is independent of discovery time.
- The Carpentries feeds supply stable public lessons and scheduled workshops, including previously unknown hosts. Orbit checks supported GitHub Pages URLs and requires open registration text for workshops. Event dates are not application deadlines. Hosts can be recorded even when enrollment is uncertain.
- HN Search rotates date-filtered keyword groups covering certificates, internships, technology, government training, ambassador programs, programs for developers, hackathons, AI, webinars and workshops. Optional broader searches rotate technology and month. Search results are leads. Search ranking alone cannot authorize publication.
- search.py checks Greenhouse board leads and rotates through a public third-party directory of hiring YC companies. Admission requires a matching board name and a current job URL under the independently listed company domain. The board is then rechecked by the same refresh process as the existing boards. A guessed or unavailable endpoint is not a provider. Many employers use other systems or hosted-only job pages, so some will not qualify.
- The existing employer adapters, Microsoft Learn modules, HP LIFE, Simplilearn, curated courses, campus signals and TechCrunch and Verge feeds remain. The Simplilearn parser checks separate course and certificate evidence. Existing manually reviewed certificate labels remain subject to periodic human review. New unsupported websites never get an automatic free certificate label based on a snippet.
- structured.py reads only explicitly approved publisher paths. It supports single-listing JSON-LD for courses, jobs and events. The optional permissions file starts empty. No automated system can determine arbitrary website terms from robots.txt. Unsupported sources enter review instead of being crawled. New organizations on supported APIs require no manual company list. A search for a category does not guarantee an automatic publication or a result every day.
- transport.py uses HTTPS curl, fixed API destinations, approved web hosts, same-host redirects, status checks, size and time limits, two attempts, per-host pacing, in-run caching, robots checks for web pages and host cooldowns. The published APIs use separate access policies. Monitor terms, feeds and licensing changes. Only prepackaged logos are displayed. Unknown providers use initials.
- verify_links.py checks up to 50 new feed links and rotates 24 existing destinations and six previously discovered resources. Catalog and job-board checks are separate from testing every destination. Some browser-only pages, challenge screens and redirects cannot be verified. These are marked uncertain. Two distinct days of positive removal evidence are required for normal link withdrawal. Roadmap dependencies are protected. A deadline can retire a listing immediately.
- The application keeps existing hashes, local storage keys, skill profiles, bookmarks and roadmap IDs. A new domain or repository path has separate browser storage. Discovery windows apply inside each tab. Added This Week covers today and the preceding six India calendar days. Closing Soon covers the next seven days. The global opportunity count excludes news. Existing listings have no fabricated first-discovery date. Verified Source means that a supported source supplied evidence in the last seven days, not a guarantee of admission or an endorsement.

## Files and review

The source-of-truth snapshot pair is public/feed.json and orbit-data/state.json. The latter includes registry, boards, hosts, review, links, history, providers, missing, archive, health and optional query budget. Only public/feed.json is fetched by the site. Review holds up to 1,500 recent leads. Dashboard data and state are public in a public repository. For readable JSON use python -m json.tool orbit-data/state.json locally.

Rows keep the original short names x (organization), t (title), k (0 internship, 1 learning, 2 news, 3 ambassador, 4 event/program), u (official destination), l (location or label), d (publisher date according to tag) and tag. Additional fields include uid, source, first, companyFirst, verified, published, linkChecked, description, skills, eligibility, duration, deadline, until, mode, stipend, fees, certificate and certificateCost when available. Missing values stay unknown. Free resources are not certificates. The certificate total overlaps learning totals. A new provider means new to the registry or feed, not a newly founded company.

To review a lead, check the issuer, domain, registration, cost, geographic eligibility, permitted use and current deadlines. Keep uncertain items in review. For an approved structured publisher, add an object to content/permissions.json with name, prefix (absolute HTTPS path ending in a slash), permission (reference to permission or publisher policy) and indexes (array of allowed index URLs below the prefix). Choose narrowly scoped paths without user-generated content. The adapter follows matching opportunity links on future runs. To add a reviewed campus listing use content/review.json with the same fields as content/ambassadors.json and an accurate current checked date. For reviewed learning entries use content/courses.json with a unique stable ID, accurate label and evidence. Review new destinations in content/destinations.json. Do not whitelist an entire hosting service for arbitrary submissions.

daily-report.json holds per-run figures. sources_checked counts distinct endpoint URLs including probes. Failed sources can include both a named provider and individual URLs. Search misses, network restrictions and publisher outages have different meanings. Registry health shows the last status. A push on an already current snapshot reports reuse. Manual and scheduled runs refresh. Failed pipelines log the report without committing bad data. Review history through Git rather than assuming the newest local report has deployed.

## Local checks and recovery

Use Python 3.12, curl 8 with header_json support, Node 24, npm and Git. The discovery engine uses the Python standard library. On Windows use a Linux runner or WSL with the same tool versions.

```sh
npm ci
python3 refresh.py --check
python3 -m unittest discover -s tests -v
npm run check
npm test
npm run build
python3 tests/check_build.py
npm run preview
```

Run python3 pipeline.py for a live update in a working copy, then repeat the checks. Optional browser tests use Python Playwright and Chromium. Install Playwright and run python3 -m playwright install chromium, then python3 tests/browser_smoke.py. CHROMIUM can point to an existing executable.

- If the build is red, examine the first failing step. Less than 60 percent employer coverage, a drop of over 30 percent in internships or learning items, invalid dates, missing categories, broken roadmap IDs, tests or build failures prevent deployment. Individual outages reuse prior listings. Look at the summary and health before retrying. Respect cooldowns. Repeated 403 errors require policy review.
- A successful run writes a local .orbit-cache/backup.json and commits validated data to Git. Git history is durable across hosted runners. To roll back, restore **both** snapshot files and daily-report.json from the same known-good commit. Run offline checks before committing. Never force push. If another change wins a push race, run the workflow again from the latest default branch.
- For a write failure, check branch rules and Actions token settings. For deployment errors check Settings → Pages, github-pages environment permissions and that the workflow is on the default branch. A failed deployment can leave the repository newer than the public site. Re-run and compare the displayed timestamp.
- To pause, disable the workflow in Actions. Re-enable it and run manually to restart. Periodically inspect expired programs, licensing, API changes, review backlog, archive growth and repository size. The archive is retained for duplicate checking. A browser bookmark can still refer to an archived listing.

## References

[GitHub Actions billing](https://docs.github.com/en/actions/concepts/billing-and-usage) · [Pages usage and limits](https://docs.github.com/en/pages/getting-started-with-github-pages/github-pages-limits) · [Schedule behavior](https://docs.github.com/en/actions/reference/workflows-and-actions/events-that-trigger-workflows#schedule) · [Core limits](https://docs.github.com/en/rest/using-the-rest-api/rate-limits-for-the-rest-api) · [Search limits](https://docs.github.com/en/rest/search/search) · [Tavily](https://docs.tavily.com/) · [HN Search](https://hn.algolia.com/api) · [Greenhouse](https://developers.greenhouse.io/job-board.html) · [YC directory](https://github.com/yc-oss/api) · [Carpentries data](https://feeds.carpentries.org/)
