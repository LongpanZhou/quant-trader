#!/usr/bin/env python3
"""Daily data update: new Alpaca sessions -> rebuilt research data -> gates -> R2.

One orchestrator for both a local run and the GitHub Actions job
(.github/workflows/daily-update.yml). Steps run in order and stop at the first
failure (exit code 1), so CI never deploys a half-built or suspicious dataset.

  r2_download   (--r2-sync) pull the data archive from Cloudflare R2 into data/
  simcore       make sure the Rust simulator research/simcore is built (100x faster)
  alpaca        append new 1-minute sessions: research/fetch_alpaca_minutes.py
  refresh       daily/external data: fetch_external.py --update, live_data daily (both append only new sessions)
                files, history/build_from_1999.py
  longrun       README "Rebuilding the site data" step 1 (build_data .. earliest)
  website       README step 2 (export_compare_full .. export_param_schema/manifest)
  daytrade      new sessions for the day-trade strategies: SMH minutes, research/daytrade/live.py.
                A failure here is a warning: the page keeps the frozen research record
  gates         final_check.py, check_all_holdouts.py and the publish gate below
  forward       score the frozen rules on sessions from 2027 on (report only, never fails the run)
  r2_upload     (--r2-sync) push changed archive files, and web/public/data as
                snapshots/<asOf>/ (kept 30 days by an R2 lifecycle rule) and results/latest/

The R2 archive (archive/data/ mirrors data/) holds what cannot be cheaply or
reproducibly refetched:
  data/live/**        data/live/store/*-1m.parquet is the growing Alpaca minute archive
                      (2016-01-04 .. latest); the rest of data/live/ is rebuilt each run
  data/intraday-hf/*  frozen research minutes (through 2026-10-23) and frozen Yahoo daily files
  data/history/**     raw/ is the cached Yahoo/Treasury history from build_long_history.py --refresh
  data/round3/**      frozen Yahoo SPY daily file
data/external/ is committed to git and refetched; data/longrun/ and data/cache/ are
derived (about 2 GB) and never synced. Only files whose size+md5 changed move.

    python scripts/daily_update.py                  # local: fetch, rebuild, gate
    python scripts/daily_update.py --dry-run        # print the plan only
    python scripts/daily_update.py --skip-download  # rebuild + gate from local data only
    python scripts/daily_update.py --r2-sync        # CI: also pull/push the R2 archive
    python scripts/daily_update.py --r2-sync --only r2_upload   # seed R2 from a local data/
    python scripts/daily_update.py --r2-sync --only r2_latest   # site data <- R2 results/latest (if newer)

Environment: APCA_API_KEY_ID / APCA_API_SECRET_KEY (alpaca step);
R2_ACCOUNT_ID, R2_ACCESS_KEY_ID, R2_SECRET_ACCESS_KEY, R2_BUCKET (--r2-sync;
R2_BUCKET defaults to quant-trader-data).
"""
from __future__ import annotations

import argparse
import bisect
import hashlib
import json
import math
import os
import shutil
import subprocess
import sys
import time
from dataclasses import dataclass, field
from datetime import date, datetime, timezone
from pathlib import Path
from typing import Callable

ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT / "data"
WEB_DATA = ROOT / "web" / "public" / "data"
MANIFEST = WEB_DATA / "manifest.json"
ALL_LONG = WEB_DATA / "compare" / "all-long.min.json"
SIMCORE = ROOT / "research" / "simcore"
SIMCORE_LIBS = ("simcore.dll", "libsimcore.so", "libsimcore.dylib")

# Files kept in R2 under archive/data/<path relative to data/>, as glob patterns.
# data/external/ is committed and refetched; data/longrun/ and data/cache/ are derived
# (about 2 GB) and never synced.
ARCHIVE_GLOBS = (
    "intraday-hf/*",
    "live/**/*",
    "history/**/*",
    "round3/**/*",
)
ARCHIVE_PREFIX = "archive/data/"
ARCHIVE_DIRS = tuple(g.split("/")[0] + "/" for g in ARCHIVE_GLOBS)
RESULTS_PREFIX = "results/"
# Dated copies of web/public/data (~30 MB each). An R2 lifecycle rule deletes them after
# 30 days, so they never accumulate past the 10 GB free tier. Keep them out of results/:
# results/latest/ skips unchanged files, so an age rule there would delete live data.
SNAPSHOT_PREFIX = "snapshots/"
# Stay inside the R2 free tier (10 GB-month): warn early, fail before it is reached.
R2_WARN_BYTES = 6 * 10**9
R2_FAIL_BYTES = 9 * 10**9

# Gate settings.
# Wiped out in its 1999 long run: the site shows its frozen published curve
# (default_values, ends at the research freeze), so it is exempt from the
# ends-at-asOf and one-day-move checks.
KNOWN_WIPED_OUT = {"family-intraday-microstructure-day"}
MAX_DAILY_MOVE = 0.60
# Moves are checked from the first real-minute session: before 2016 the long-run
# curves use rebuilt minutes and a synthetic pre-2010 TQQQ (2001-01-03 is a
# +56..66% day for several strategies), and that history never changes.
MIN_BARS = 385       # regular session (390 one-minute bars)
MIN_BARS_HALF = 205  # NYSE 13:00 close (210)
INVERSE_SKIP = {"family-close-location", "family-intraday-microstructure-day",  # inverse_default.py ignores them
                "overnight-crash-filter", "intraday-momentum", "letf-rebalance-flow"}  # these three already go short


def log(msg: str) -> None:
    print(msg, flush=True)


class StepError(RuntimeError):
    pass


@dataclass
class Ctx:
    args: argparse.Namespace
    dry_run: bool
    baseline_asof: str | None = None
    timings: list[tuple[str, float]] = field(default_factory=list)
    warnings: list[str] = field(default_factory=list)
    _r2: object | None = None

    def warn(self, msg: str) -> None:
        self.warnings.append(msg)
        log(f"    WARNING: {msg}")


# --------------------------------------------------------------------------- helpers

def run(ctx: Ctx, cmd: list[str], *, fail_on: tuple[str, ...] = (), env: dict | None = None) -> list[str]:
    """Run a command from the repo root, stream its output, return its lines.

    Fails on a non-zero exit, or when an output line starts with one of
    fail_on (scripts that report per-strategy errors but still exit 0)."""
    shown = " ".join(str(c) if " " not in str(c) else f'"{c}"' for c in cmd)
    if ctx.dry_run:
        log(f"    [dry-run] {shown}")
        return []
    log(f"    $ {shown}")
    full_env = {**os.environ, "PYTHONUNBUFFERED": "1", "PYTHONIOENCODING": "utf-8", **(env or {})}
    t0 = time.time()
    proc = subprocess.Popen(cmd, cwd=ROOT, env=full_env, stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
                            text=True, encoding="utf-8", errors="replace")
    lines: list[str] = []
    assert proc.stdout is not None
    for line in proc.stdout:
        line = line.rstrip("\n")
        lines.append(line)
        print(f"      {line}", flush=True)
    code = proc.wait()
    log(f"    ({time.time() - t0:.0f}s, exit {code})")
    if code != 0:
        raise StepError(f"{shown} exited with {code}")
    bad = [ln for ln in lines if fail_on and ln.lstrip().startswith(fail_on)]
    if bad:
        raise StepError(f"{shown} reported {len(bad)} error(s), first: {bad[0][:300]}")
    return lines


def py(script: str, *args: str) -> list[str]:
    return [sys.executable, script, *args]


def md5_of(path: Path) -> str:
    h = hashlib.md5()
    with path.open("rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def archive_files() -> list[Path]:
    files: list[Path] = []
    for pattern in ARCHIVE_GLOBS:
        files.extend(p for p in DATA.glob(pattern) if p.is_file() and not p.name.endswith(".tmp"))
    return sorted(set(files))


def read_json(path: Path):
    return json.loads(path.read_text(encoding="utf-8"))


def manifest_asof(path: Path = MANIFEST) -> str | None:
    try:
        return read_json(path).get("asOf")
    except (OSError, ValueError):
        return None


# --------------------------------------------------------------------------- R2

def r2(ctx: Ctx):
    if ctx._r2 is not None:
        return ctx._r2
    missing = [k for k in ("R2_ACCOUNT_ID", "R2_ACCESS_KEY_ID", "R2_SECRET_ACCESS_KEY") if not os.environ.get(k)]
    if missing:
        raise StepError(f"--r2-sync needs {', '.join(missing)} in the environment")
    try:
        import boto3
        from botocore.config import Config
    except ImportError as exc:
        raise StepError("--r2-sync needs boto3: pip install -r scripts/requirements-daily.txt") from exc
    opts = dict(signature_version="s3v4", retries={"max_attempts": 8, "mode": "standard"})
    try:  # botocore >= 1.36 sends CRC checksums by default; R2 recommends "when_required"
        config = Config(**opts, request_checksum_calculation="when_required",
                        response_checksum_validation="when_required")
    except TypeError:
        config = Config(**opts)
    client = boto3.client(
        "s3",
        endpoint_url=f"https://{os.environ['R2_ACCOUNT_ID']}.r2.cloudflarestorage.com",
        aws_access_key_id=os.environ["R2_ACCESS_KEY_ID"],
        aws_secret_access_key=os.environ["R2_SECRET_ACCESS_KEY"],
        region_name="auto",
        config=config,
    )
    ctx._r2 = client
    return client


def bucket() -> str:
    return os.environ.get("R2_BUCKET") or "quant-trader-data"


def remote_index(ctx: Ctx, prefix: str) -> dict[str, tuple[int, str]]:
    """key -> (size, md5) for every object under prefix. Single-part uploads have
    ETag == md5; multipart ones carry it in the md5 metadata we set on upload."""
    client = r2(ctx)
    out: dict[str, tuple[int, str]] = {}
    for page in client.get_paginator("list_objects_v2").paginate(Bucket=bucket(), Prefix=prefix):
        for obj in page.get("Contents", []):
            etag = obj["ETag"].strip('"')
            if "-" in etag:
                head = client.head_object(Bucket=bucket(), Key=obj["Key"])
                etag = head.get("Metadata", {}).get("md5", etag)
            out[obj["Key"]] = (int(obj["Size"]), etag)
    return out


def _transfer_config():
    from boto3.s3.transfer import TransferConfig
    # Single PUTs up to 1 GiB so the ETag stays the file's md5.
    return TransferConfig(multipart_threshold=1 << 30, multipart_chunksize=64 << 20)


def upload_tree(ctx: Ctx, files: list[tuple[Path, str]], prefix: str, *, mirror: bool = False) -> None:
    """Upload (local, key-suffix) pairs under prefix, skipping objects whose size and
    md5 match. With mirror, delete remote keys under prefix that are not in files."""
    if ctx.dry_run:
        log(f"    [dry-run] upload {len(files)} file(s) to r2://{bucket()}/{prefix} (changed only"
            f"{'; delete keys no longer present' if mirror else ''})")
        return
    client = r2(ctx)
    remote = remote_index(ctx, prefix)
    sent = skipped = 0
    wanted = set()
    for path, rel in files:
        key = prefix + rel
        wanted.add(key)
        size = path.stat().st_size
        digest = md5_of(path)
        if remote.get(key) == (size, digest):
            skipped += 1
            continue
        client.upload_file(str(path), bucket(), key, ExtraArgs={"Metadata": {"md5": digest}},
                           Config=_transfer_config())
        sent += 1
        log(f"      put {key} ({size / 1e6:.1f} MB)")
    deleted = 0
    if mirror:
        stale = sorted(set(remote) - wanted)
        for i in range(0, len(stale), 1000):
            client.delete_objects(Bucket=bucket(), Delete={"Objects": [{"Key": k} for k in stale[i:i + 1000]]})
        deleted = len(stale)
    log(f"    r2://{bucket()}/{prefix}: {sent} uploaded, {skipped} unchanged, {deleted} deleted")


# --------------------------------------------------------------------------- steps

def step_r2_download(ctx: Ctx) -> None:
    if ctx.dry_run:
        log(f"    [dry-run] download changed r2://{bucket()}/{ARCHIVE_PREFIX}** into data/ "
            f"({', '.join(ARCHIVE_GLOBS)})")
        log(f"    [dry-run] read r2://{bucket()}/{RESULTS_PREFIX}latest/manifest.json as the previous asOf")
        return
    client = r2(ctx)
    remote = remote_index(ctx, ARCHIVE_PREFIX)
    if not remote:
        ctx.warn(f"r2://{bucket()}/{ARCHIVE_PREFIX} is empty; the alpaca step will download the full "
                 "history (seed it with: python scripts/daily_update.py --r2-sync --only r2_upload)")
    got = same = 0
    for key, (size, digest) in sorted(remote.items()):
        rel = key[len(ARCHIVE_PREFIX):]
        if not rel or rel.endswith("/") or not rel.startswith(ARCHIVE_DIRS):
            continue
        path = (DATA / rel).resolve()
        if DATA.resolve() not in path.parents:
            raise StepError(f"refusing to write outside data/: {key}")
        if path.exists() and path.stat().st_size == size and md5_of(path) == digest:
            same += 1
            continue
        path.parent.mkdir(parents=True, exist_ok=True)
        tmp = path.with_name(path.name + ".r2tmp")
        client.download_file(bucket(), key, str(tmp))
        tmp.replace(path)
        got += 1
    log(f"    archive: {got} downloaded, {same} already current")
    # The last published asOf, so the gate can tell a rollback from progress.
    try:
        obj = client.get_object(Bucket=bucket(), Key=f"{RESULTS_PREFIX}latest/manifest.json")
        prev = json.loads(obj["Body"].read()).get("asOf")
        if prev and (ctx.baseline_asof is None or prev > ctx.baseline_asof):
            ctx.baseline_asof = prev
        log(f"    previous published asOf (R2 results/latest): {prev}")
    except client.exceptions.NoSuchKey:
        log("    no results/latest/manifest.json in R2 yet")


def simcore_lib() -> Path | None:
    for name in SIMCORE_LIBS:
        p = SIMCORE / "target" / "release" / name
        if p.exists():
            return p
    return None


def step_simcore(ctx: Ctx) -> None:
    lib = simcore_lib()
    if lib and not ctx.args.rebuild_simcore:
        log(f"    using {lib.relative_to(ROOT)}")
        return
    if shutil.which("cargo") is None:
        if ctx.dry_run:
            log("    [dry-run] cargo not on PATH: would continue with the pure-Python simulator")
            return
        ctx.warn("research/simcore is not built and cargo is not installed: the backtests fall back "
                 "to the pure-Python simulator (about 100x slower)")
        return
    run(ctx, ["cargo", "build", "--release", "--manifest-path", str(SIMCORE / "Cargo.toml")])


def step_alpaca(ctx: Ctx) -> None:
    if not ctx.dry_run and not (os.environ.get("APCA_API_KEY_ID") and os.environ.get("APCA_API_SECRET_KEY")):
        raise StepError("APCA_API_KEY_ID and APCA_API_SECRET_KEY must be set (or use --skip-download)")
    run(ctx, py("research/fetch_alpaca_minutes.py"))


# live_data.py's __main__ also appends Yahoo minutes to data/live/store/ (refresh_minutes),
# which would mix Yahoo bars into the Alpaca archive. Here the store is Alpaca-only:
# publish the strategy-facing minute files from it and refresh the daily files.
LIVE_DAILY = (
    "import json, sys; sys.path.insert(0, 'research/paper'); sys.path.insert(0, 'research'); "
    "import live_data; live_data.publish(); "
    "print('daily:', json.dumps(live_data.refresh_daily(), indent=1))"
)


def step_refresh(ctx: Ctx) -> None:
    lines = run(ctx, py("research/fetch_external.py", "--update"))
    failed = [ln for ln in lines if "FAILED" in ln]
    if failed:
        msg = f"fetch_external: {len(failed)} symbol(s) failed: " + "; ".join(ln.strip()[:120] for ln in failed)
        if len(failed) > ctx.args.max_external_failures:
            raise StepError(msg + f" (more than --max-external-failures={ctx.args.max_external_failures})")
        ctx.warn(msg + " (kept the previous files)")
    run(ctx, [sys.executable, "-c", LIVE_DAILY])
    run(ctx, py("research/history/build_from_1999.py"))


def inverse_slugs() -> list[str]:
    folder = DATA / "longrun" / "results" / "hybrid"
    return sorted(p.stem for p in folder.glob("*.json") if p.stem not in INVERSE_SKIP)


def step_longrun(ctx: Ctx) -> None:
    run(ctx, py("research/longrun/build_data.py"))
    workers = ["--workers", str(ctx.args.workers)] if ctx.args.workers else []
    run(ctx, py("research/longrun/run.py", *workers), fail_on=("ERR ",))
    # inverse_check.py with no slugs runs only its four historical examples; the
    # /inverse page (inverse_default.py) needs every strategy's inverse curve.
    slugs = inverse_slugs()
    if ctx.dry_run:
        log(f"    [dry-run] inverse_check.py gets every slug in data/longrun/results/hybrid/ "
            f"except {sorted(INVERSE_SKIP)} ({len(slugs)} found now)")
    elif not slugs:
        raise StepError("no long-run results in data/longrun/results/hybrid/")
    run(ctx, py("research/longrun/inverse_check.py", *(slugs or ["<slugs>"])), fail_on=("ERR ",))
    run(ctx, py("research/longrun/export_web.py"))
    run(ctx, py("research/longrun/earliest.py"))
    # After export_web/earliest (not in the README's order): inverse_default.py reads
    # the end date from the freshly written compare/all-long.min.json.
    run(ctx, py("research/longrun/inverse_default.py"))


def step_website(ctx: Ctx) -> None:
    for script in ("research/export_compare_full.py", "research/export_research_rebuild.py",
                   "research/export_web_catalog.py", "research/export_research_detail.py",
                   "research/export_param_schema.py"):  # the last one also writes manifest.json
        run(ctx, py(script))


def step_daytrade(ctx: Ctx) -> None:
    """The day-trade pages are a side section: a problem there must not hold back the main site."""
    try:
        if not ctx.args.skip_download:
            run(ctx, py("research/fetch_alpaca_minutes.py", "--symbols", "SMH", "--no-publish"))
        # numba needs an older numpy than the main strategies use, so the workflow gives this script its own Python.
        run(ctx, [os.environ.get("DAYTRADE_PYTHON") or sys.executable, "research/daytrade/live.py"])
        last = daytrade_version(WEB_DATA / "daytrade")[1]
        if not ctx.dry_run and last < (manifest_asof() or ""):
            ctx.warn(f"day-trade pages end {last or 'nowhere'}, the main site {manifest_asof()}")
    except (StepError, OSError) as exc:  # OSError: that Python is missing
        ctx.warn(f"day-trade update failed, its pages keep the last committed data: {exc}")


def daytrade_version(folder: Path) -> tuple[str, str]:
    """(frozen research record, last session) of a day-trade site folder."""
    try:
        x = read_json(folder / "switch.json")
        return hashlib.md5(json.dumps([{k: v for k, v in r.items() if k not in ("curve", "yearly", "live", "last")} for r in x["rows"]],
                                      sort_keys=True).encode()).hexdigest(), x.get("asOf", "")
    except (OSError, ValueError, KeyError):
        return "", ""


def _finite(x) -> bool:
    return x is None or isinstance(x, (str, bool)) or (isinstance(x, (int, float)) and math.isfinite(x))


def _all_finite(obj) -> bool:
    if isinstance(obj, dict):
        return all(_all_finite(v) for v in obj.values())
    if isinstance(obj, list):
        return all(_all_finite(v) for v in obj)
    return _finite(obj)


def archive_sessions(after: str, through: str) -> dict[str, int] | None:
    """NY session date -> minimum bar count over QQQ/TQQQ/BIL in the Alpaca archive,
    for sessions in (after, through]. None when the archive is not present."""
    import pandas as pd

    ny = "America/New_York"
    lo = pd.Timestamp(after, tz=ny) + pd.Timedelta(days=1)
    hi = pd.Timestamp(through, tz=ny) + pd.Timedelta(days=1)
    per_symbol: list[dict[str, int]] = []
    for sym in ("QQQ", "TQQQ", "BIL"):
        path = DATA / "live" / "store" / f"{sym}-1m.parquet"
        if not path.exists():
            return None
        ts = pd.to_datetime(pd.read_parquet(path, columns=["ts"])["ts"], utc=True)
        ts = ts[(ts >= lo) & (ts < hi)]
        days = ts.dt.tz_convert(ny).dt.strftime("%Y-%m-%d")
        per_symbol.append({d: int(n) for d, n in days.value_counts().items()})
    every = set().union(*per_symbol)
    return {d: min(p.get(d, 0) for p in per_symbol) for d in every}


def publish_gate(ctx: Ctx) -> None:
    errors: list[str] = []
    man = read_json(MANIFEST)
    asof = man.get("asOf")
    log(f"    manifest asOf {asof} (previous {ctx.baseline_asof or 'unknown'})")
    if not asof:
        raise StepError("manifest.json has no asOf")
    if ctx.baseline_asof and asof < ctx.baseline_asof:
        errors.append(f"asOf went backwards: {asof} < previous {ctx.baseline_asof}")
    if not man.get("checks", {}).get("passed", False):
        errors.append(f"manifest checks failed: {man.get('checks', {}).get('notes')}")
    if asof > date.today().isoformat():
        errors.append(f"asOf {asof} is in the future")

    data = read_json(ALL_LONG)  # json accepts NaN/Infinity literals; they are caught below
    dates: list[str] = data["dates"]
    if dates[-1] != asof or data.get("end") != asof:
        errors.append(f"all-long.min.json ends {dates[-1]} (end={data.get('end')}), manifest asOf {asof}")
    i0 = bisect.bisect_left(dates, man.get("realMinutesStart", "2016-01-04"))
    for s in data["series"]:
        sid = s["id"]
        values = s["values"]
        for key in ("values", "default_values"):
            if key in s and not _all_finite(s[key]):
                errors.append(f"{sid}: NaN/Infinity in {key}")
        if sid in KNOWN_WIPED_OUT:
            continue
        if len(values) != len(dates):
            errors.append(f"{sid}: {len(values)} values for {len(dates)} dates")
            continue
        if values[-1] is None:
            errors.append(f"{sid}: no value on {asof}")
        first = next((i for i, v in enumerate(values) if v is not None), None)
        if first is None:
            errors.append(f"{sid}: empty curve")
            continue
        if any(v is None for v in values[first:]):
            errors.append(f"{sid}: gaps after its first value ({dates[first]})")
        worst, worst_day = 0.0, None
        for i in range(max(first + 1, i0), len(values)):
            a, b = values[i - 1], values[i]
            if a and b is not None and abs(b / a - 1) > worst:
                worst, worst_day = abs(b / a - 1), dates[i]
        if worst > MAX_DAILY_MOVE:
            errors.append(f"{sid}: one-day move of {worst:.0%} on {worst_day} (limit {MAX_DAILY_MOVE:.0%})")
        if s.get("default_values") is not None and s["default_values"][-1] is None:
            errors.append(f"{sid}: default_values has no value on {asof}")
    if not _all_finite(data.get("metrics", [])):
        errors.append("NaN/Infinity in all-long.min.json metrics")

    # Sessions added since the last publish must be exactly the archive's new
    # sessions, each a complete session, and not implausibly many.
    if ctx.baseline_asof and asof >= ctx.baseline_asof:
        new = [d for d in dates if d > ctx.baseline_asof]
        log(f"    {len(new)} new session(s) since {ctx.baseline_asof}: {', '.join(new[:12])}"
            f"{' ...' if len(new) > 12 else ''}")
        if len(new) > ctx.args.max_new_sessions:
            errors.append(f"{len(new)} new sessions since {ctx.baseline_asof} "
                          f"(more than --max-new-sessions={ctx.args.max_new_sessions})")
        sessions = archive_sessions(ctx.baseline_asof, asof)
        if sessions is None:
            ctx.warn("data/live/store/ not present: skipped the archive session check")
        else:
            sys.path.insert(0, str(ROOT / "research"))
            from dates import is_half_day  # noqa: E402

            if sorted(sessions) != new:
                errors.append(f"published sessions {new} != archive sessions {sorted(sessions)}")
            for day, n in sorted(sessions.items()):
                need = MIN_BARS_HALF if is_half_day(date.fromisoformat(day)) else MIN_BARS
                if n < need:
                    errors.append(f"{day}: only {n} one-minute bars in the archive (need {need})")
    import numpy as np

    stale = int(np.busday_count(asof, date.today().isoformat()))
    if stale > 4:
        ctx.warn(f"asOf {asof} is {stale} business days old")
    if errors:
        for e in errors:
            log(f"    GATE FAIL: {e}")
        raise StepError(f"publish gate: {len(errors)} problem(s)")
    log(f"    publish gate passed: {len(data['series'])} curves end on {asof}, no NaN, no move > "
        f"{MAX_DAILY_MOVE:.0%} since {dates[i0]}")


def step_gates(ctx: Ctx) -> None:
    run(ctx, py("research/strategies/final_check.py"))
    run(ctx, py("research/strategies/check_all_holdouts.py"))
    if ctx.dry_run:
        log("    [dry-run] publish gate: asOf >= previous, every curve ends at asOf, no NaN, no one-day "
            f"move > {MAX_DAILY_MOVE:.0%} from the first real-minute session (exempt: {sorted(KNOWN_WIPED_OUT)}), "
            f"new sessions == new archive sessions (complete, <= {ctx.args.max_new_sessions})")
        return
    publish_gate(ctx)


def step_forward(ctx: Ctx) -> None:
    """Score the frozen rules on sessions after the freeze. It only reports, so a problem is a warning."""
    try:
        lines = run(ctx, py("research/foundations/forward.py"))
        if lines and os.environ.get("GITHUB_STEP_SUMMARY"):
            with open(os.environ["GITHUB_STEP_SUMMARY"], "a", encoding="utf-8") as f:
                f.write("```\n" + "\n".join(line.rstrip() for line in lines) + "\n```\n")
    except (StepError, OSError) as exc:
        ctx.warn(f"forward test not scored: {exc}")


def step_r2_upload(ctx: Ctx) -> None:
    files = [(p, p.relative_to(DATA).as_posix()) for p in archive_files()]
    if not files and not ctx.dry_run:
        raise StepError("nothing to upload: no archive files under data/")
    upload_tree(ctx, files, ARCHIVE_PREFIX)
    asof = manifest_asof() or "unknown"
    web = [(p, p.relative_to(WEB_DATA).as_posix()) for p in sorted(WEB_DATA.rglob("*")) if p.is_file()]
    upload_tree(ctx, web, f"{SNAPSHOT_PREFIX}{asof}/")
    upload_tree(ctx, web, f"{RESULTS_PREFIX}latest/", mirror=True)
    check_r2_usage(ctx)


def check_r2_usage(ctx: Ctx) -> None:
    """Total bucket size against the free tier. Listing costs one Class A operation per
    1,000 objects, far inside the 1M free monthly operations."""
    if ctx.dry_run:
        log(f"    [dry-run] check bucket size (warn > {R2_WARN_BYTES / 1e9:.0f} GB, fail > {R2_FAIL_BYTES / 1e9:.0f} GB)")
        return
    total = sum(size for size, _ in remote_index(ctx, "").values())
    log(f"    r2://{bucket()}: {total / 1e9:.2f} GB stored (free tier 10 GB)")
    if total > R2_FAIL_BYTES:
        raise StepError(f"R2 bucket holds {total / 1e9:.2f} GB, close to the 10 GB free tier: "
                        "delete old snapshots/ or results before the next run")
    if total > R2_WARN_BYTES:
        ctx.warn(f"R2 bucket holds {total / 1e9:.2f} GB of the 10 GB free tier")


def step_r2_latest(ctx: Ctx) -> None:
    """Opt-in (--only r2_latest): replace web/public/data with r2://.../results/latest/
    when that is a newer publish. deploy-pages.yml uses it so a push to main does not
    redeploy the older data committed in git over the daily job's data."""
    if ctx.dry_run:
        log(f"    [dry-run] download r2://{bucket()}/{RESULTS_PREFIX}latest/ into web/public/data/ if its asOf is newer")
        return
    client = r2(ctx)
    prefix = f"{RESULTS_PREFIX}latest/"
    remote = remote_index(ctx, prefix)
    if f"{prefix}manifest.json" not in remote:
        log("    no results/latest/ in R2: keeping the committed data")
        return
    latest = json.loads(client.get_object(Bucket=bucket(), Key=f"{prefix}manifest.json")["Body"].read()).get("asOf")
    local = manifest_asof()
    if local and latest and latest <= local:
        log(f"    R2 latest asOf {latest} is not newer than the committed {local}: keeping the committed data")
        return
    staging = WEB_DATA.with_name("data.r2tmp")
    shutil.rmtree(staging, ignore_errors=True)
    for key in sorted(remote):
        rel = key[len(prefix):]
        path = (staging / rel).resolve()
        if staging.resolve() not in path.parents:
            raise StepError(f"refusing to write outside web/public/data: {key}")
        path.parent.mkdir(parents=True, exist_ok=True)
        client.download_file(bucket(), key, str(path))
    # Day-trade results are committed and the daily job only adds sessions to switch.json. The checkout's copy wins,
    # except a switch.json with the same research record and more sessions.
    if (WEB_DATA / "daytrade").is_dir():
        mine, theirs = daytrade_version(WEB_DATA / "daytrade"), daytrade_version(staging / "daytrade")
        newer = (staging / "daytrade" / "switch.json").read_bytes() if theirs[0] == mine[0] and theirs[1] > mine[1] else None
        shutil.copytree(WEB_DATA / "daytrade", staging / "daytrade", dirs_exist_ok=True)
        if newer:
            (staging / "daytrade" / "switch.json").write_bytes(newer)
    shutil.rmtree(WEB_DATA)
    staging.replace(WEB_DATA)
    log(f"    web/public/data replaced with R2 results/latest ({len(remote)} files, asOf {latest}, was {local})")


STEPS: list[tuple[str, str, Callable[[Ctx], None]]] = [
    ("r2_download", "Download the data archive from R2", step_r2_download),
    ("simcore", "Build the Rust research simulator if needed", step_simcore),
    ("alpaca", "Append new Alpaca minute sessions", step_alpaca),
    ("refresh", "Refresh daily and external data", step_refresh),
    ("longrun", "Rebuild the long-run data and results", step_longrun),
    ("website", "Export the website data and manifest", step_website),
    ("daytrade", "Add new sessions to the day-trade strategies", step_daytrade),
    ("gates", "Run the consistency and publish gates", step_gates),
    ("forward", "Score the frozen rules on new sessions", step_forward),
    ("r2_upload", "Upload the archive and results to R2", step_r2_upload),
    ("r2_latest", "Use R2 results/latest as web/public/data if newer", step_r2_latest),
]
OPT_IN_STEPS = {"r2_latest"}  # run only when named in --only
DOWNLOAD_STEPS = {"r2_download", "alpaca", "refresh"}
R2_STEPS = {"r2_download", "r2_upload", "r2_latest"}


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0],
                                 formatter_class=argparse.RawDescriptionHelpFormatter, epilog=__doc__)
    ap.add_argument("--dry-run", action="store_true", help="print the plan; run nothing")
    ap.add_argument("--skip-download", action="store_true",
                    help="skip r2_download, alpaca and refresh: rebuild and gate from local data only")
    ap.add_argument("--r2-sync", action="store_true", help="pull the archive from R2 first and push results last")
    ap.add_argument("--only", default="", help=f"comma-separated steps to run ({', '.join(s for s, _, _ in STEPS)})")
    ap.add_argument("--workers", type=int, default=0, help="research/longrun/run.py --workers (default: its own)")
    ap.add_argument("--max-new-sessions", type=int, default=10,
                    help="gate: most sessions one run may add (default 10)")
    ap.add_argument("--max-external-failures", type=int, default=2,
                    help="fetch_external symbols allowed to fail (default 2; their old files are kept)")
    ap.add_argument("--rebuild-simcore", action="store_true", help="cargo build even if the library exists")
    args = ap.parse_args()

    names = [s for s, _, _ in STEPS]
    only = [s.strip() for s in args.only.split(",") if s.strip()]
    unknown = sorted(set(only) - set(names))
    if unknown:
        ap.error(f"unknown step(s) {unknown}; choose from {names}")
    plan = []
    for name, title, fn in STEPS:
        if only and name not in only:
            continue
        if not only and name in OPT_IN_STEPS:
            continue
        if name in R2_STEPS and not args.r2_sync:
            continue
        if not only and args.skip_download and name in DOWNLOAD_STEPS:
            continue
        plan.append((name, title, fn))

    ctx = Ctx(args=args, dry_run=args.dry_run, baseline_asof=manifest_asof())
    started = time.time()
    log(f"daily_update {datetime.now(timezone.utc):%Y-%m-%d %H:%M:%SZ}  root={ROOT}")
    log(f"plan: {' -> '.join(n for n, _, _ in plan) or '(nothing)'}"
        f"{'  [dry run]' if args.dry_run else ''}")
    log(f"previous asOf (web/public/data/manifest.json): {ctx.baseline_asof}")
    for i, (name, title, fn) in enumerate(plan, 1):
        log(f"\n==> [{i}/{len(plan)}] {name}: {title}")
        t0 = time.time()
        try:
            fn(ctx)
        except StepError as exc:
            log(f"\nFAILED in step '{name}' after {time.time() - t0:.0f}s: {exc}")
            return 1
        ctx.timings.append((name, time.time() - t0))
        log(f"<== {name} done in {time.time() - t0:.1f}s")

    log("\nsummary:")
    for name, secs in ctx.timings:
        log(f"  {name:12s} {secs:8.1f}s")
    log(f"  {'total':12s} {time.time() - started:8.1f}s")
    for w in ctx.warnings:
        log(f"  warning: {w}")
    if not args.dry_run:
        log(f"published asOf: {manifest_asof()}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
