# tender-lv-relay

GitHub Actions relay for `open.iub.gov.lv` (Latvia), used by the
DriveLock/idgard Tender Intelligence pipeline.

## Why this exists

The production server (Strato shared hosting) cannot reach
`open.iub.gov.lv` at all — confirmed 2026-11-04 via a raw
`curl -4 -v -k` run directly from the server itself. Unlike the Belgium and
Lithuania cases (a silent TCP-connect-level timeout), this host responds
immediately with an explicit `HTTP/2 403` and a **CrowdSec Access
Forbidden** page — confirmed on `robots.txt`, the homepage (`/`), and the
actual data API path alike, i.e. a blanket per-IP block applied by a
CrowdSec instance in front of the site, not a path- or header-specific
rule. CrowdSec is a community IP-reputation firewall; it's very plausible
that Strato's shared-hosting IP range has been flagged there (shared
hosting IPs are commonly blocklisted after unrelated abuse by other
tenants on the same IP range). This is not something fixable by changing
request headers or retry logic — the fix is the same pattern already used
twice in this project: run the fetch on GitHub's own infrastructure
instead (not flagged in CrowdSec's blocklists), and have the production
server read the *result* back over a plain HTTPS GET to
`raw.githubusercontent.com` (which is not blocked).

## How it works

1. `.github/workflows/relay.yml` runs daily at 05:20 UTC (and on manual
   "Run workflow" dispatch), executing:
   ```
   python3 fetch_open_iub_lv.py --days 90 --out latest_lv.json --dataset ted_shaped_final_snapshot.json
   ```
2. The workflow commits `latest_lv.json` back to this repo (using the
   built-in `GITHUB_TOKEN`, no extra secrets needed).
3. The production server's `run_daily_digest.py` reads
   `https://raw.githubusercontent.com/<your-account>/tender-lv-relay/main/latest_lv.json`
   on every cron cycle via a plain `urllib` GET (see `fetch_lv_via_github_relay()`
   in `run_daily_digest.py`).

## About `ted_shaped_final_snapshot.json`

A **one-time snapshot** (taken 2026-11-04), committed here only so
`fetch_open_iub_lv.py` has *something* to dedupe against when it runs in
isolation on GitHub. It will go stale over time and this workflow does
**not** refresh it automatically — that's fine and intentional, same
accepted limitation as every other relay in this project: the real,
authoritative dedup against the live master happens centrally in
`run_daily_digest.py` itself *after* reading this relay's output.

## Setup (one-time, by hand)

1. Create a new **public** GitHub repo under the same account as the
   existing relays — e.g. `tenderdiscovery/tender-lv-relay`.
2. Push the contents of this folder to that repo's `main` branch,
   unchanged.
3. Actions should be enabled by default for a new repo. If not: repo
   Settings → Actions → General → "Allow all actions and reusable workflows".
4. Confirm `contents: write` permission is available to the workflow (repo
   Settings → Actions → General → "Workflow permissions" → "Read and write
   permissions" — needed for the `git push` step in `relay.yml`).
5. Trigger the workflow once manually (Actions tab → "Latvia
   (open.iub.gov.lv) relay" → "Run workflow") and confirm it completes
   successfully and `latest_lv.json` appears in the repo.
6. Tell Claude the exact final repo URL (account/org name may differ from
   `tenderdiscovery`) so `GITHUB_LV_RELAY_URL` in `run_daily_digest.py` can
   be set to the correct
   `https://raw.githubusercontent.com/<account>/<repo>/main/latest_lv.json`
   value before that file is uploaded to the production server.

## Maintenance

Nothing regular is required. If `open.iub.gov.lv`'s CrowdSec configuration
ever changes (e.g. the Strato IP range gets delisted) direct access could
become viable again, but there is no reliable way to monitor that
automatically — the relay is a permanent-until-noticed workaround, same
status as the Belgium and Lithuania relays.
