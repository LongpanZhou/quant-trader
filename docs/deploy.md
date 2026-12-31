# Deployment and the daily data update

The public site is a static export of `web/` on GitHub Pages:
https://longpanzhou.github.io/quant-trader/

## Architecture

```
Alpaca (1-minute SIP bars) ─┐
Yahoo (daily, external)  ───┤
                            ▼
R2 archive ──► daily job (GitHub Actions, scripts/daily_update.py)
  archive/data/**   download → append sessions → rebuild research data → gates
                            │                                         │ fail: stop, no deploy
                            ▼                                         ▼ pass
                  R2 upload (changed files only)          build:static → GitHub Pages
                  archive/data/**, snapshots/<asOf>/, results/latest/
```

- **R2 bucket** (default `quant-trader-data`):
  - `archive/data/` mirrors `data/intraday-hf/`, `data/live/` (the growing
    minute archive is `data/live/store/*-1m.parquet`), `data/history/` and
    `data/round3/`. `data/external/` is committed and refetched;
    `data/longrun/` and `data/cache/` are derived and never synced.
  - `snapshots/<asOf>/` is a dated copy of `web/public/data/` (about 30 MB),
    deleted after 30 days by the bucket's `expire-snapshots` lifecycle rule;
    `results/latest/` is the current one.
- **`.github/workflows/daily-update.yml`**: weekdays at 21:40 UTC (16:40 New
  York in winter, 17:40 in summer) and on demand. Job `update` builds
  `research/simcore`, runs `python scripts/daily_update.py --r2-sync` and uploads
  `web/public/data` as an artifact. Job `deploy` builds the static site from
  that artifact (`bun run build:static`) and deploys it to Pages.
- **`.github/workflows/deploy-pages.yml`**: on every push to `main`, or on
  demand; on a pull request it only builds the site (no deploy) as a check. It rebuilds the site from the committed data, or from
  R2 `results/latest/` when that is newer, so a push never rolls the data back.
- **`.github/workflows/keepalive.yml`**: monthly. It re-enables the scheduled
  workflows, since GitHub disables them after 60 days without repository
  activity.

## Secrets and variables

Repository → Settings → Secrets and variables → Actions:

| Name | Kind | Where to create it |
|---|---|---|
| `APCA_API_KEY_ID` | secret | Alpaca dashboard → API keys (a free market-data key is enough) |
| `APCA_API_SECRET_KEY` | secret | Shown once when the Alpaca key is created |
| `R2_ACCOUNT_ID` | secret | Cloudflare dashboard → R2 → account details |
| `R2_ACCESS_KEY_ID` | secret | Cloudflare → R2 → Manage API tokens → create a token with Object Read & Write on the bucket |
| `R2_SECRET_ACCESS_KEY` | secret | Shown once with that R2 token |
| `R2_BUCKET` | variable | Optional; defaults to `quant-trader-data` |

Settings → Pages → Source must be **GitHub Actions**.

## Run locally

```bash
pip install -r scripts/requirements-daily.txt
cargo build --release --manifest-path research/simcore/Cargo.toml   # optional, ~100x faster backtests
export APCA_API_KEY_ID=... APCA_API_SECRET_KEY=...

python scripts/daily_update.py --dry-run         # print the plan
python scripts/daily_update.py                   # fetch, rebuild, gate (local data/)
python scripts/daily_update.py --skip-download   # rebuild + gate from local data only
python scripts/daily_update.py --only gates      # just the gates
python scripts/daily_update.py --r2-sync --only r2_upload   # seed or refresh R2 from local data/
```

Then preview the static site: `cd web && bun run build:static` and serve
`web/out/` under `/quant-trader/`.

## Trigger manually

GitHub → Actions → **Daily data update** → Run workflow (or
`gh workflow run daily-update.yml`). After a pause longer than two weeks,
raise the `max_new_sessions` input, otherwise the gate refuses the jump.
**Deploy site** redeploys without touching the data
(`gh workflow run deploy-pages.yml`).

## The day-trade pages

The `daytrade` step downloads SMH minutes and runs `research/daytrade/live.py`, which first
reproduces the last 60 research sessions and then adds the new ones to
`web/public/data/daytrade/switch.json`. It has its own Python environment
(`scripts/requirements-daytrade.txt`, `DAYTRADE_PYTHON`), because numba needs an older numpy. A failure
there is a warning in the job log and never stops the main site: those pages keep their last data. It
stops on purpose when the Fed calendar in `research/daytrade/families6.py` (`LATER_FOMC`) runs out, at the end of 2027.
The Fed calls those dates tentative, so compare them with its calendar now and then (last done 2026-12-30).

## When a gate fails

`daily_update.py` stops at the first failing step with exit code 1. The
`deploy` job does not run, the site keeps the last good data, and nothing is
uploaded to R2 (the upload is the last step). The gates are:

- `research/strategies/final_check.py` and `check_all_holdouts.py`;
- the manifest `asOf` is not older than the previous publish (the committed
  manifest, or R2 `results/latest/`), and its consistency checks passed;
- every curve in `compare/all-long.min.json` ends on `asOf`, with no NaN or
  gaps, and no one-day move above 60% from 2016-01-04 on. The exception is
  `family-intraday-microstructure-day`, which is wiped out in its long run, so the
  site shows its frozen curve;
- the sessions added since the last publish are exactly the new sessions in the
  minute archive, each complete (at least 385 bars, or 205 on a half day), and no
  more than `--max-new-sessions` (default 10).

Read the job log, fix the cause (a Yahoo or Alpaca outage usually clears by the
next run), then rerun the workflow. If `fetch_alpaca_minutes.py` stops because
stored prices moved by more than 0.5% (usually a split), run it locally with
`--full`, then upload with `--r2-sync --only r2_upload`.

## Rotate keys

**Alpaca.** Regenerating a key turns the old one off at once, so the daily update fails with
"Alpaca refused the keys (HTTP 401)" until GitHub has the new one. Run
`scripts/update_github_keys.command` straight away: it asks for the key and secret, checks them
with Alpaca, saves both repository secrets and this Mac's Keychain (which the day-trade launchers
read) and offers to run the update. A paper account other than
the one GitHub uses has its own key, so changing that one breaks nothing.

**Cloudflare R2.**

1. Create a new API token (Object Read & Write on the bucket).
2. Update the `R2_*` repository secrets.
3. Run **Daily data update** by hand and check that it passes.
4. Revoke the old token.
