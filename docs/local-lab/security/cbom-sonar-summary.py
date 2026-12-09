#!/usr/bin/env python3
"""Summarise the per-repo CBOMs written by cbom-sonar.sh (sonar-cryptography via CBOMkit-action).

Usage: cbom-sonar-summary.py <scan-dir> [-o summary.md] [--json]

Prints one row per repo (findings, assets) and one row per asset with its source
locations. Only names, types and file:line are printed, never values.
"""
import argparse, glob, json, os, re, sys

def assets(path):
    d = json.load(open(path))
    meta = {p["name"]: p["value"] for p in (d.get("metadata", {}).get("properties") or [])}
    out = []
    for c in d.get("components") or []:
        cp = c.get("cryptoProperties", {})
        kind = cp.get("assetType", "")
        name = c.get("name", "")
        if kind == "related-crypto-material":
            name = (cp.get("relatedCryptoMaterialProperties") or {}).get("type", name.split("@")[0])
        ap = cp.get("algorithmProperties") or {}
        locs = []
        for o in c.get("evidence", {}).get("occurrences", []) or []:
            loc = re.sub(r"^.*?/src/main/java/", "", o.get("location", ""))
            locs.append(f"{os.path.basename(loc)}:{o.get('line')}")
        out.append({"name": name, "type": kind, "primitive": ap.get("primitive", ""),
                    "functions": ap.get("cryptoFunctions", []), "locations": locs})
    return meta, out

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("scan_dir"); ap.add_argument("-o"); ap.add_argument("--json", action="store_true")
    a = ap.parse_args()
    repos = {}
    for f in sorted(glob.glob(os.path.join(a.scan_dir, "*", "cbom.json"))):
        repo = os.path.basename(os.path.dirname(f))
        log = os.path.join(a.scan_dir, repo + ".log")
        m = re.search(r"Scanned (\d+) files with (\d+) lines", open(log).read()) if os.path.exists(log) else None
        meta, items = assets(f)
        repos[repo] = {"revision": meta.get("revision", ""), "files": int(m.group(1)) if m else None,
                       "lines": int(m.group(2)) if m else None, "assets": items}
    if a.json:
        json.dump(repos, sys.stdout, indent=1); return
    L = ["| Repo | Tag | Assets found |", "|---|---|---|"]
    for r, v in repos.items():
        L.append(f"| {r} | {v['revision']} | {', '.join(x['name'] for x in v['assets']) or '-'} |")
    L += ["", "| Repo | Asset | Type | Where |", "|---|---|---|---|"]
    for r, v in repos.items():
        for x in v["assets"]:
            t = x["primitive"] or x["type"]
            L.append(f"| {r} | {x['name']} | {t} | {', '.join(sorted(set(x['locations'])))} |")
    txt = "\n".join(L) + "\n"
    if a.o: open(a.o, "w").write(txt)
    print(txt, end="")

if __name__ == "__main__":
    main()
