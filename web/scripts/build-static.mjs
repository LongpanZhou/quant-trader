// Static export for GitHub Pages: `npm run build:static`.
//
// output: "export" cannot build route handlers (app/api/**), and Next has no switch to
// leave a route out of one build mode. So this script builds from a throwaway copy of
// web/ that has no app/api, and leaves the real tree (and a running `next dev`) alone:
//
//   1. copy web/ to a temp dir, minus node_modules, build output and app/api
//   2. link node_modules into the copy (a junction on Windows, a symlink elsewhere)
//   3. in the copy, turn `dynamic = "force-dynamic"` into "force-static" (export
//      rejects force-dynamic; the server build keeps it)
//   4. run split-compare and `next build` there with STATIC_EXPORT=1
//   5. copy the copy's out/ to web/out/ (gitignored) and add .nojekyll
//
// Next writes its build files to the copy's .next and the export to the copy's out/;
// web/.next is never touched.
//
// Env: NEXT_BASE_PATH (default /quant-trader; "" for a root deploy),
//      STATIC_BUILD_DIR (temp copy location), KEEP_STATIC_BUILD=1 (keep the copy).
import { spawnSync } from "node:child_process";
import fs from "node:fs";
import os from "node:os";
import path from "node:path";
import { fileURLToPath } from "node:url";

const web = path.resolve(path.dirname(fileURLToPath(import.meta.url)), "..");
const work = path.resolve(process.env.STATIC_BUILD_DIR || path.join(os.tmpdir(), "quant-trader-web-static"));
const outDir = path.join(web, "out");

// Top-level entries that are never copied. app/api is excluded separately.
// Lockfiles stay behind too: Next tries (and, offline, fails) to "patch" a lockfile it finds.
const SKIP_TOP = new Set([
  "node_modules",
  ".next",
  ".next-static",
  "out",
  "tsconfig.tsbuildinfo",
  "package-lock.json",
  "bun.lock",
]);

function log(message) {
  console.log(`[build-static] ${message}`);
}

function removeLink(target) {
  try {
    const stat = fs.lstatSync(target);
    if (!stat.isSymbolicLink()) return;
  } catch {
    return;
  }
  // Remove only the link itself, never what it points at.
  try {
    fs.unlinkSync(target);
  } catch {
    fs.rmdirSync(target);
  }
}

function clean(dir) {
  if (!fs.existsSync(dir)) return;
  removeLink(path.join(dir, "node_modules"));
  fs.rmSync(dir, { recursive: true, force: true });
}

function run(args, env) {
  const result = spawnSync(process.execPath, args, { cwd: work, stdio: "inherit", env: { ...process.env, ...env } });
  if (result.status !== 0) {
    throw new Error(`${args.join(" ")} exited with ${result.status ?? result.signal}`);
  }
}

function patchForceDynamic(dir) {
  let patched = 0;
  for (const entry of fs.readdirSync(dir, { withFileTypes: true })) {
    const file = path.join(dir, entry.name);
    if (entry.isDirectory()) {
      patched += patchForceDynamic(file);
    } else if (/\.(tsx?|jsx?)$/.test(entry.name)) {
      const text = fs.readFileSync(file, "utf8");
      const next = text.replace(
        /export const dynamic = (["'])force-dynamic\1;?/g,
        'export const dynamic = "force-static";',
      );
      if (next !== text) {
        fs.writeFileSync(file, next);
        patched += 1;
      }
    }
  }
  return patched;
}

if (path.relative(web, work) === "" || !path.relative(web, work).startsWith("..")) {
  throw new Error(`STATIC_BUILD_DIR must be outside web/ (got ${work})`);
}
if (!fs.existsSync(path.join(web, "node_modules", "next"))) {
  throw new Error("web/node_modules is missing: run npm ci (or npm install) in web/ first");
}

const started = Date.now();
log(`copying ${web} -> ${work}`);
clean(work);
fs.mkdirSync(work, { recursive: true });
const apiDir = path.join(web, "app", "api");
for (const entry of fs.readdirSync(web)) {
  if (SKIP_TOP.has(entry)) continue;
  fs.cpSync(path.join(web, entry), path.join(work, entry), {
    recursive: true,
    filter: (src) => {
      const rel = path.relative(apiDir, src);
      return rel.startsWith("..") || path.isAbsolute(rel); // drop app/api and everything in it
    },
  });
}
fs.symlinkSync(path.join(web, "node_modules"), path.join(work, "node_modules"), process.platform === "win32" ? "junction" : "dir");
const patched = patchForceDynamic(path.join(work, "app"));
log(`app/api left out; ${patched} force-dynamic page(s) set to force-static in the copy`);

const env = {
  STATIC_EXPORT: "1",
  STATIC_EXPORT_COPY: "1", // next.config.mjs refuses STATIC_EXPORT without it
  NEXT_TELEMETRY_DISABLED: "1",
  NEXT_IGNORE_INCORRECT_LOCKFILE: "1",
};
run([path.join("scripts", "split-compare.mjs")], env);
run([path.join(web, "node_modules", "next", "dist", "bin", "next"), "build"], env);

const builtOut = path.join(work, "out");
if (!fs.existsSync(path.join(builtOut, "index.html"))) {
  throw new Error(`next build finished but ${builtOut}/index.html is missing`);
}
fs.rmSync(outDir, { recursive: true, force: true });
fs.cpSync(builtOut, outDir, { recursive: true });
// GitHub Pages: never run Jekyll (it hides _next/).
fs.writeFileSync(path.join(outDir, ".nojekyll"), "");

if (process.env.KEEP_STATIC_BUILD !== "1") clean(work);
const base = process.env.NEXT_BASE_PATH ?? "/quant-trader";
log(`done in ${((Date.now() - started) / 1000).toFixed(0)}s: ${outDir} (serve it under ${base || "/"}/)`);
