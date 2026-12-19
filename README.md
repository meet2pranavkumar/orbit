# Orbit

Orbit brings internships, free courses, certificates, student ambassador programs and tech news into one searchable site. GitHub Actions checks the configured sources each day at **8:00 AM India time** and deploys the result to GitHub Pages. Your laptop can stay off.

## Publish from a laptop

1. Extract the ZIP. Open the folder that contains `index.html`, `package.json` and `README.md`.
2. [Create a new GitHub repository](https://github.com/new), for example `orbit`. Choose **Public** for GitHub Free. Use a public repository only if you want to share the site and its source code with everyone. This copy is independent of any private version.
3. In the new repository, click **uploading an existing file** or **Add file → Upload files**. Select all the files and folders **inside** the extracted folder, drag them together onto the upload page and click **Commit changes** on the default branch. Keep the folder structure intact. Uploading just the ZIP or the enclosing folder will prevent the workflow from running.
4. Check the **Code** tab. You should see `index.html`, `app`, `public`, `content`, `tests` and `.github` at the top level. Open `.github/workflows/orbit-pages.yml` to confirm the workflow is present. If the browser skipped this hidden folder, see the recovery option below.
5. In **Settings → Pages**, under **Build and deployment**, set **Source** to **GitHub Actions**. The project already contains a workflow. You can leave any suggested templates alone.
6. Open **Actions → Orbit daily refresh and deploy → Run workflow**. Choose the default branch and click **Run workflow**. This performs a live refresh. The first upload can show a failed run if it started before you enabled Pages. Starting this new run after step 5 fixes that setup issue.
7. Wait for **build** and **deploy** to turn green. Use the link under **deploy** or **Settings → Pages → Visit site**. A repository named `orbit` usually gets a URL like `https://YOUR-USERNAME.github.io/orbit/`.

You do not need to provide a token, API key, paid database or separate server. The GitHub workflow uses built-in permissions. The project works under a repository name of your choice.

<details>
<summary>Missing .github folder or no workflow in Actions?</summary>

Use **Add file → Create new file** on the repository's Code tab. Type the full path `.github/workflows/orbit-pages.yml` in the filename box. Copy the entire text from that file in your extracted folder or from the backup below. Paste it into GitHub and commit it to the default branch. Then complete steps 5–7. If Actions is disabled, enable it in your repository settings.

The following backup is for the initial upload. After setup, edit the actual workflow file to change the schedule.

```yaml
name: Orbit daily refresh and deploy

on:
  push:
  workflow_dispatch:
  schedule:
    # GitHub interprets this in UTC. 02:30 UTC is 08:00 in India.
    - cron: '30 2 * * *'

permissions:
  contents: read

concurrency:
  group: orbit-pages
  cancel-in-progress: false

jobs:
  build:
    if: github.ref == format('refs/heads/{0}', github.event.repository.default_branch)
    runs-on: ubuntu-latest
    timeout-minutes: 35
    permissions:
      contents: read
      pages: read
    steps:
      - uses: actions/checkout@v6
        with:
          persist-credentials: false
      - name: Check GitHub Pages configuration
        uses: actions/configure-pages@v6
      - uses: actions/setup-python@v6
        with:
          python-version: '3.12'
      - uses: actions/setup-node@v6
        with:
          node-version: '24'
          cache: npm
      - name: Restore the last validated snapshot
        uses: actions/cache@v5
        with:
          path: .orbit-cache/feed.json
          key: orbit-feed-v3-${{ github.run_id }}-${{ github.run_attempt }}
          restore-keys: |
            orbit-feed-v3-
      - name: Install the locked dependencies
        run: npm ci --no-audit --no-fund
      - name: Refresh the public listings
        run: |
          if [ "$GITHUB_EVENT_NAME" = push ]; then
            python3 refresh.py --cache .orbit-cache/feed.json --on-push
          else
            python3 refresh.py --cache .orbit-cache/feed.json
          fi
      - name: Verify data, filters, dates and asset paths
        run: |
          python3 refresh.py --check
          python3 -m unittest discover -s tests -v
          npm run check
          npm test
          npm run build
          python3 tests/check_build.py
      - name: Keep the validated snapshot for future refreshes
        run: |
          mkdir -p .orbit-cache
          cp public/feed.json .orbit-cache/feed.json
          python3 tests/summary.py >> "$GITHUB_STEP_SUMMARY"
      - name: Upload only the static site
        uses: actions/upload-pages-artifact@v5
        with:
          path: ./dist

  deploy:
    needs: build
    runs-on: ubuntu-latest
    timeout-minutes: 12
    permissions:
      pages: write
      id-token: write
    environment:
      name: github-pages
      url: ${{ steps.deployment.outputs.page_url }}
    steps:
      - name: Publish Orbit
        id: deployment
        uses: actions/deploy-pages@v5
```

</details>

## Check that the daily job is working

Open **Actions → Orbit daily refresh and deploy** to see the latest run. Each successful build reports the number of listings and any unavailable sources. On the website, select the date or refresh icon to see the last feed date. An open tab requests the latest deployed file every hour. Reload the page to check immediately.

GitHub runs `30 2 * * *` at 02:30 UTC, which is **08:00 IST**. A run can start late or be skipped when GitHub is busy. In public repositories, GitHub disables schedules after 60 days without repository activity. Re-enable the workflow in **Actions** if this happens. You can use **Run workflow** at any time.

The workflow also publishes code pushed to your default branch. On a push, it can reuse a validated snapshot from the same day. Manual and scheduled runs always request live listings. GitHub keeps the generated feed in the deployment and a workflow cache. The project does not make daily commits. The copy in the Code tab is the starting snapshot. To check the live data, open `feed.json` under your published website URL.

## What changes automatically

| Section | Daily checks |
| --- | --- |
| Internships | Reads the configured Greenhouse, Lever, Ashby and Amazon listings. New matching roles appear. Listings missing from a successful employer response drop out. |
| Certificates and courses | Reads HP LIFE and Microsoft Learn. Checks the Simplilearn SkillUp catalogue and rotates through a limited set of new and previously approved courses. A free module has a separate label from a free certificate. |
| Campus programs | Checks employer boards for student roles and looks for known application notices on supported program pages. A role without a confirmed intake shows **Check dates**. Expired programs are marked **Closed**. |
| Tech news | Fetches headlines and article links from TechCrunch and The Verge. |

The refresh only covers configured sources. Some company courses and campus details are reviewed by hand. A new certificate or program is not guaranteed every day. Check the provider's requirements, availability and fees before applying. Saved items, individual skills and progress stay in that visitor's browser. They do not transfer from another domain or device.

## Reliability and maintenance

- A failed source can use its previous listings. If fewer than 60% of employer boards respond, a scheduled or manual run stops before deployment. The existing site stays up. On a code push, a validated snapshot can still be published with its original date.
- The cache can expire. The packaged snapshot provides a starting point on a fresh run. Invalid links, broken roadmap references, duplicate listings and missing certificate rules stop the build.
- To edit the monitored employers, see `content/companies.json`. Hand-picked learning entries are in `content/courses.json`. Student program details live in `content/ambassadors.json`. After changing the content, use **Run workflow** for a fresh check.
- GitHub Pages publishes the contents of `dist`. Copying this output to another host gives you a snapshot. This workflow deploys future changes to GitHub Pages only.

## Optional local development

Use Node.js 24, npm, Python 3.12 and curl. From the extracted folder, run `npm ci` then `npm run dev`. You can use the bundled data without downloading listings. Run `python3 refresh.py` for a live refresh. On Windows, use `py -3` in place of `python3` and `npm.cmd` if PowerShell blocks npm scripts.

### Offline checks after installing dependencies

```sh
python3 refresh.py --check
python3 -m unittest discover -s tests -v
npm run check
npm test
npm run build
python3 tests/check_build.py
```

[Pages setup](https://docs.github.com/en/pages/getting-started-with-github-pages/configuring-a-publishing-source-for-your-github-pages-site) · [Manual workflow runs](https://docs.github.com/en/actions/how-tos/manage-workflow-runs/manually-run-a-workflow) · [GitHub schedule rules](https://docs.github.com/en/actions/reference/workflows-and-actions/events-that-trigger-workflows#schedule)
