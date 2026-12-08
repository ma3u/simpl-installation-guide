#!/usr/bin/env python3
"""Compares two CBOMs from cbom.py and writes what changed as Markdown (CBOM roadmap A4).

    local-lab/security/cbom-diff.py old.cdx.json new.cdx.json [-o cbom-diff.md]

Shows the readiness measures side by side, then cryptographic assets, libraries and containers that appeared,
disappeared or changed (by bom-ref). A renewed certificate shows as one removed and one added (the ref is the fingerprint).
Exit code 0 always; the Markdown says "no change" when nothing moved.
"""
import argparse, json, sys
from pathlib import Path

ap = argparse.ArgumentParser()
ap.add_argument("old"); ap.add_argument("new")
ap.add_argument("-o", "--out", default=None)
a = ap.parse_args()


def load(p):
    d = json.loads(Path(p).read_text())
    props = {x["name"].removeprefix("simpl:"): x["value"] for x in d.get("metadata", {}).get("properties", [])}
    comps = {c["bom-ref"]: c for c in d.get("components", []) if "bom-ref" in c}
    return d, props, comps


def kind(c):
    if c.get("type") == "cryptographic-asset":
        cp = c.get("cryptoProperties", {})
        t = cp.get("assetType", "crypto")
        if t == "related-crypto-material":
            return "key or secret"
        return {"algorithm": "algorithm", "certificate": "certificate", "protocol": "protocol"}.get(t, t)
    return c.get("type", "component")


def label(c):
    n = c.get("name", c.get("bom-ref"))
    if c.get("version"): n += f" {c['version']}"
    cp = c.get("cryptoProperties", {})
    if cp.get("assetType") == "certificate":
        ce = cp.get("certificateProperties", {})
        if ce.get("notValidAfter"): n += f" (to {ce['notValidAfter'][:10]})"
    return n


def essence(c):
    """The parts of a component whose change matters: crypto properties, version and our own properties."""
    props = sorted((p["name"], p["value"]) for p in c.get("properties", []) if not p["name"].endswith(("checked", "collected")))
    return json.dumps({"v": c.get("version"), "cp": c.get("cryptoProperties"), "p": props}, sort_keys=True)


def short_change(o, n):
    out = []
    if o.get("version") != n.get("version"): out.append(f"version {o.get('version')} → {n.get('version')}")
    po = {p["name"]: p["value"] for p in o.get("properties", [])}
    pn = {p["name"]: p["value"] for p in n.get("properties", [])}
    for k in sorted(set(po) | set(pn)):
        if k.endswith(("checked", "collected")) or po.get(k) == pn.get(k): continue
        out.append(f"{k.removeprefix('simpl:')}: {po.get(k, '–')} → {pn.get(k, '–')}")
    co, cn = o.get("cryptoProperties", {}), n.get("cryptoProperties", {})
    for k in sorted(set(co) | set(cn)):
        if co.get(k) != cn.get(k) and k != "assetType":
            if isinstance(co.get(k), dict) and isinstance(cn.get(k), dict):
                for kk in sorted(set(co[k]) | set(cn[k])):
                    if co[k].get(kk) != cn[k].get(kk):
                        out.append(f"{kk}: {json.dumps(co[k].get(kk))[:80]} → {json.dumps(cn[k].get(kk))[:80]}")
            else:
                out.append(f"{k} changed")
    return "; ".join(out)[:400] or "details changed"


do, po, co = load(a.old)
dn, pn, cn = load(a.new)
def rel(p):   # no home paths in the report
    import os
    r = os.path.relpath(os.path.abspath(p))
    return r if not r.startswith("..") else Path(p).name
ts = lambda d: d.get("metadata", {}).get("timestamp", "?")
L = [f"# CBOM diff", "", f"Old: `{rel(a.old)}` ({ts(do)}, {len(co)} components)  ", f"New: `{rel(a.new)}` ({ts(dn)}, {len(cn)} components)", ""]

skip = {"probe-client", "warnings", "CAs valid after 2035 (list)"}
rows = [(k, po.get(k, "–"), pn.get(k, "–")) for k in list(pn) + [k for k in po if k not in pn] if k not in skip]
L += ["## Readiness measures", "", "| Measure | Old | New |", "|---|---|---|"]
L += [f"| {k} | {o} | {'**' + n + '**' if o != n else n} |" for k, o, n in rows]
if po.get("warnings", "none") != "none" or pn.get("warnings", "none") != "none":
    L += ["", f"Collector warnings: old {po.get('warnings')}, new {pn.get('warnings')}"]

added = sorted(set(cn) - set(co)); removed = sorted(set(co) - set(cn))
changed = sorted(r for r in set(co) & set(cn) if essence(co[r]) != essence(cn[r]))
L += ["", f"## Components: {len(added)} added, {len(removed)} removed, {len(changed)} changed", ""]
if not (added or removed or changed):
    L.append("No change.")


def section(title, refs, comps, fmt):
    if not refs: return
    by = {}
    for r in refs: by.setdefault(kind(comps[r]), []).append(r)
    L.append(f"### {title}")
    L.append("")
    for k in sorted(by):
        L.append(f"- **{k}** ({len(by[k])})")
        for r in by[k][:40]: L.append(f"  - {fmt(r)}")
        if len(by[k]) > 40: L.append(f"  - … and {len(by[k]) - 40} more")
    L.append("")


section("Added", added, cn, lambda r: f"{label(cn[r])} `{r}`")
section("Removed", removed, co, lambda r: f"{label(co[r])} `{r}`")
section("Changed", changed, cn, lambda r: f"{label(cn[r])}: {short_change(co[r], cn[r])}")

text = "\n".join(L) + "\n"
if a.out:
    Path(a.out).write_text(text)
    print(f"{a.out}: {len(added)} added, {len(removed)} removed, {len(changed)} changed", file=sys.stderr)
else:
    sys.stdout.write(text)
