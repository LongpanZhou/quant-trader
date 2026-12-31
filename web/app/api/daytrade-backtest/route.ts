import { createHash } from "node:crypto";
import { execFile } from "node:child_process";
import { promisify } from "node:util";
import fs from "node:fs";
import os from "node:os";
import path from "node:path";
import { NextResponse } from "next/server";
import { SWITCH_LAB, lastRerunDate } from "@/lib/daytrade";
import { loadDayDetail, loadDayIndex, loadSwitchIndex } from "@/lib/daytrade.server";

export const runtime = "nodejs";
export const dynamic = "force-dynamic";

const execFileAsync = promisify(execFile);
const CACHE = path.join(os.tmpdir(), "quant-trader-daytrade-cache");

type Body = {
  slug?: unknown;
  start?: unknown;
  end?: unknown;
  params?: unknown;
  costBps?: unknown;
};

function repoRoot() {
  const cwd = process.cwd();
  if (fs.existsSync(path.join(cwd, "research", "daytrade", "run.py"))) return cwd;
  return path.resolve(cwd, "..");
}

function python(root: string) {
  if (process.env.RESEARCH_PYTHON) return process.env.RESEARCH_PYTHON;
  const venv = path.join(root, "data", ".venv", "bin", "python");
  return fs.existsSync(venv) ? venv : "python";
}

/** Hash of the code a run executes: the strategy file plus the runner, engine and helpers it goes through.
 *  The session switches share code across many files, so for them it is every module. */
function codeHash(folder: string, slug: string, isSwitch: boolean) {
  const hash = createHash("sha256");
  const files = isSwitch
    ? [
        ...fs.readdirSync(folder).filter((name) => name.endsWith(".py")).sort(),
        path.join("strategies", "noise-area-momentum", "strategy.py"),
      ]
    : [path.join("strategies", slug, "strategy.py"), "engine.py", "features.py", "registry.py", "run.py"];
  for (const file of files.map((name) => path.join(folder, name))) {
    try {
      hash.update(fs.readFileSync(/* turbopackIgnore: true */ file));
    } catch {
      hash.update(`missing:${file}`);
    }
  }
  return hash.digest("hex");
}

function validDate(value: string) {
  if (!/^\d{4}-\d{2}-\d{2}$/.test(value)) return false;
  const date = new Date(`${value}T00:00:00Z`);
  return !Number.isNaN(date.getTime()) && date.toISOString().startsWith(value);
}

function bad(error: string) {
  return NextResponse.json({ ok: false, error }, { status: 400 });
}

export async function POST(request: Request) {
  let body: Body | null;
  try {
    body = (await request.json()) as Body | null;
  } catch {
    return bad("invalid JSON body");
  }
  if (!body || typeof body !== "object") return bad("invalid JSON body");

  const slug = String(body.slug ?? "").trim();
  const switches = loadSwitchIndex();
  const isSwitch = switches.rows.some((item) => item.slug === slug);
  const start = String(body.start ?? "").trim();
  const end = String(body.end ?? "").trim();
  const cost = body.costBps ?? (isSwitch ? 0 : 2);
  const params = (body.params ?? {}) as Record<string, unknown>;

  if (!/^[a-z0-9-]{2,80}$/.test(slug)) return bad("invalid strategy slug");
  const index = loadDayIndex();
  const row = index.strategies.find((item) => item.slug === slug);
  const defaults: Record<string, number> | undefined = isSwitch ? SWITCH_LAB.params : loadDayDetail(slug)?.params;
  if ((!row && !isSwitch) || !defaults) return bad("unknown strategy");
  if (!validDate(start) || !validDate(end) || start >= end) {
    return bad("start/end must be YYYY-MM-DD and start < end");
  }
  const first = isSwitch ? SWITCH_LAB.firstDate : index.full[0];
  const last = row && !isSwitch ? lastRerunDate(index, row) : switches.research_end;
  if (start < first || end > last) {
    return bad(`dates must be between ${first} and ${last}`);
  }
  if (typeof cost !== "number" || !Number.isFinite(cost) || cost < 0 || cost > 100) {
    return bad("cost must be 0..100 bp per side");
  }
  if (typeof params !== "object" || Array.isArray(params)) return bad("params must be an object");
  for (const [key, value] of Object.entries(params)) {
    if (!Object.hasOwn(defaults, key)) return bad(`unknown parameter: ${key}`);
    if (typeof value !== "number" || !Number.isFinite(value)) return bad(`${key} must be a number`);
    // A zero or negative window would index bars from the end of the day, i.e. look ahead.
    if (defaults[key] > 0 && value <= 0) return bad(`${key} must be greater than 0`);
    if (isSwitch) {
      const [low, high] = SWITCH_LAB.limits[key as keyof typeof SWITCH_LAB.limits];
      if (value < low || value > high) return bad(`${key} must be from ${low} to ${high}`);
    }
  }

  const root = repoRoot();
  const folder = path.join(root, "research", "daytrade");
  // Include the data description and the code that runs, so a rebuilt panel or an
  // edited strategy does not serve a stale cached result.
  const key = createHash("sha256")
    .update(JSON.stringify({ slug, start, end, params, cost, data: index.data, code: codeHash(folder, slug, isSwitch) }))
    .digest("hex");
  const cachePath = path.join(CACHE, `${key}.json`);
  if (fs.existsSync(cachePath)) {
    return NextResponse.json(JSON.parse(fs.readFileSync(cachePath, "utf8")));
  }

  const args = [
    path.join(folder, isSwitch ? "run_switch.py" : "run.py"),
    "--slug", slug,
    "--start", start,
    "--end", end,
    "--params", JSON.stringify(params),
    "--cost", String(cost),
  ];

  try {
    const { stdout } = await execFileAsync(python(root), args, {
      cwd: root,
      timeout: 300_000,
      maxBuffer: 64 * 1024 * 1024,
      windowsHide: true,
      env: { ...process.env, PYTHONIOENCODING: "utf-8" },
    });
    const payload = JSON.parse(stdout.trim().split("\n").pop() ?? "{}");
    if (!payload.ok) {
      return payload.input ? bad(payload.error) : NextResponse.json(payload, { status: 500 });
    }
    fs.mkdirSync(CACHE, { recursive: true });
    fs.writeFileSync(cachePath, JSON.stringify(payload));
    return NextResponse.json(payload);
  } catch (error) {
    const message = error instanceof Error ? error.message : String(error);
    return NextResponse.json({ ok: false, error: message }, { status: 500 });
  }
}
