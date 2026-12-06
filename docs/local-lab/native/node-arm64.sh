#!/bin/sh
# LAB: --post script of rebase.py for the Node front ends (sd-tooling-fe, catalogue-client-fe).
# Their node_modules were installed on amd64, so the native packages (sharp, rollup, tailwind oxide,
# lightningcss, esbuild) are there only as *-linux-x64[-gnu]. For each one this adds the arm64 build of the
# same package at the same version next to it, from the npm registry. The x64 builds stay (unused on arm64).
set -eu
cd "${APP_DIR:-/app}"
node - <<'EOF'
const fs = require("fs"), path = require("path"), cp = require("child_process"), os = require("os");
const tmp = fs.mkdtempSync(path.join(os.tmpdir(), "arm64-"));
let added = 0;
function walk(dir) {
  for (const e of fs.readdirSync(dir, { withFileTypes: true })) {
    if (!e.isDirectory() || e.name === ".bin") continue;
    const p = path.join(dir, e.name);
    if (e.name.startsWith("@")) { walk(p); continue; }
    const pj = path.join(p, "package.json");
    if (fs.existsSync(pj)) {
      const { name, version } = JSON.parse(fs.readFileSync(pj, "utf8"));
      if (/linux-x64(-gnu)?$/.test(name || "")) {
        const arm = name.replace("linux-x64", "linux-arm64");
        const target = path.join(path.dirname(p), e.name.replace("linux-x64", "linux-arm64"));
        if (!fs.existsSync(target)) {
          const tgz = cp.execSync(`npm pack ${arm}@${version} --silent`, { cwd: tmp }).toString().trim().split("\n").pop();
          fs.mkdirSync(target, { recursive: true });
          cp.execSync(`tar xzf ${path.join(tmp, tgz)} -C ${target} --strip-components=1`);
          console.log(`added ${arm}@${version}`);
          added++;
        }
      }
    }
    const nm = path.join(p, "node_modules");
    if (fs.existsSync(nm)) walk(nm);
  }
}
walk("node_modules");
fs.rmSync(tmp, { recursive: true, force: true });
console.log(`${added} arm64 packages added`);
EOF
rm -rf "${HOME:-/root}/.npm"
