#!/usr/bin/env python3
"""CBOM gate (roadmap A5): fails when the CBOM holds a quantum-vulnerable or unencrypted asset that the allowlist
does not cover, or when an allowlist entry is past its target date.

    local-lab/security/cbom-gate.py cbom.cdx.json [--allowlist cbom-allowlist.yaml] [-o cbom-gate.md]
                                        [--today YYYY-MM-DD] [--strict]

What it checks (classes, as used in the allowlist):
  algorithm  every algorithm with nistQuantumSecurityLevel 0 (RSA, ECDSA, ECDHE, X25519, Ed25519, 3DES, ...).
             A new leaf certificate or key on an allowlisted algorithm passes; one on a new algorithm fails.
  ca         every CA certificate with a quantum-vulnerable key, matched by subject (survives re-issue).
  key        every key or secret (related crypto material) on a quantum-vulnerable algorithm, matched by bom-ref.
  tls        every TLS protocol component that is not hybrid on all its endpoints, matched by bom-ref.
  plaintext  every listener without encryption (Kafka SASL_PLAINTEXT, Redis, OpenBao listener), matched by bom-ref.

Exit code: 0 pass, 1 fail (unlisted asset, overdue entry, invalid entry), 2 usage error.
Entries that match nothing are reported as stale (a fail only with --strict): remove them once the asset is gone.
"""
import argparse, datetime as dt, fnmatch, json, re, sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
ap.add_argument("cbom")
ap.add_argument("--allowlist", default=str(HERE / "cbom-allowlist.yaml"))
ap.add_argument("-o", "--out", default=None, help="Markdown report (default: stdout)")
ap.add_argument("--today", default=dt.date.today().isoformat(), help="date the target dates are checked against")
ap.add_argument("--strict", action="store_true", help="stale entries fail too")
ap.add_argument("--json", default=None, help="also write the result as JSON (for cbom-dashboard.py)")
a = ap.parse_args()
CLASSES = ("algorithm", "ca", "key", "tls", "plaintext")


# ---------------------------------------------------------------- allowlist (YAML, or the simple subset below without PyYAML)
def scalar(v):
    v = v.strip()
    if len(v) >= 2 and v[0] == v[-1] and v[0] in "'\"": return v[1:-1]
    if v.startswith("[") and v.endswith("]"):   # flow list; commas inside quotes stay
        return [scalar(x) for x in re.findall(r'\s*("[^"]*"|\'[^\']*\'|[^,]+)', v[1:-1]) if x.strip()]
    return v


def mini_yaml(text):
    """A list of flat mappings: '- key: value' starts an entry, '  key: value' continues it, '    - item' extends a list."""
    out, cur, last = [], None, None
    for n, raw in enumerate(text.splitlines(), 1):
        line = re.sub(r"\s+#.*$", "", raw) if not raw.lstrip().startswith("#") else ""
        if not line.strip(): continue
        m = re.match(r"^-\s+(\w+):\s*(.*)$", line)
        if m:
            cur = {}; out.append(cur); last = m[1]; cur[m[1]] = scalar(m[2]) if m[2] else []; continue
        if re.match(r"^\s{4,}\S", line) and not re.match(r"^\s+-\s", line) and cur is not None and isinstance(cur.get(last), str):
            cur[last] += " " + line.strip(); continue   # folded continuation of a plain scalar
        m = re.match(r"^\s+(\w+):\s*(.*)$", line)
        if m and cur is not None:
            last = m[1]; cur[m[1]] = scalar(m[2]) if m[2] else []; continue
        m = re.match(r"^\s+-\s+(.*)$", line)
        if m and cur is not None and isinstance(cur.get(last), list):
            cur[last].append(scalar(m[1])); continue
        sys.exit(f"{a.allowlist}:{n}: can't read this line (install PyYAML for full YAML): {raw}")
    return out


text = Path(a.allowlist).read_text()
try:
    import yaml
    entries = yaml.safe_load(text) or []
except ImportError:
    entries = mini_yaml(text)
problems = []
for i, e in enumerate(entries):
    e["_id"] = e.get("id") or f"entry {i + 1}"
    e["match"] = [str(x) for x in (e.get("match") if isinstance(e.get("match"), list) else [e.get("match")]) if x]
    e["target"] = str(e.get("target", ""))
    miss = [k for k in ("class", "match", "owner", "target", "reason") if not e.get(k)]
    if miss: problems.append(f"allowlist {e['_id']}: missing {', '.join(miss)}")
    if e.get("class") not in CLASSES: problems.append(f"allowlist {e['_id']}: class must be one of {', '.join(CLASSES)}")
    if not re.fullmatch(r"\d{4}-\d{2}-\d{2}", e["target"]): problems.append(f"allowlist {e['_id']}: target must be YYYY-MM-DD")
    e["_hits"] = []

# ---------------------------------------------------------------- assets that need an entry
d = json.loads(Path(a.cbom).read_text())
comps = d.get("components", [])
props = lambda c: {p["name"].removeprefix("simpl:"): p["value"] for p in c.get("properties", [])}
vuln = {c["bom-ref"] for c in comps
        if c.get("cryptoProperties", {}).get("assetType") == "algorithm"
        and c["cryptoProperties"].get("algorithmProperties", {}).get("nistQuantumSecurityLevel") == 0}
assets = []   # (class, key matched by the allowlist, label)
for c in comps:
    cp = c.get("cryptoProperties", {}); at = cp.get("assetType"); ref = c["bom-ref"]; p = props(c)
    if at == "algorithm" and ref in vuln:
        assets.append(("algorithm", ref, c.get("name", ref)))
    elif at == "certificate" and p.get("ca") == "True":
        ce = cp.get("certificateProperties", {})
        if ce.get("subjectPublicKeyRef") in vuln:
            subj = ce.get("subjectName") or c.get("name", ref)
            assets.append(("ca", subj, f"{subj} ({ce.get('subjectPublicKeyRef', '').removeprefix('alg-')}, to {ce.get('notValidAfter', '?')[:10]})"))
    elif at == "related-crypto-material" and cp.get("relatedCryptoMaterialProperties", {}).get("algorithmRef") in vuln:
        assets.append(("key", ref, c.get("name", ref)))
    elif at == "protocol":
        pp = cp.get("protocolProperties", {})
        if pp.get("version") == "plaintext" or p.get("tls") == "False" or p.get("listener-tls-disabled") == "True":
            assets.append(("plaintext", ref, c.get("name", ref)))
        elif pp.get("type") == "tls":
            refs = pp.get("cryptoRefArray", [])
            n, h = p.get("endpoints"), p.get("hybrid-endpoints")
            classical = (n is not None and h is not None and int(h) < int(n)) or not any("mlkem" in r for r in refs)
            if classical:
                assets.append(("tls", ref, f"{c.get('name', ref)}" + (f" ({h} of {n} endpoints hybrid)" if n else "")))

# ---------------------------------------------------------------- match
unlisted, covered = [], []
for cls, key, label in assets:
    hit = next((e for e in entries if e.get("class") == cls and any(fnmatch.fnmatchcase(key, m) for m in e["match"])), None)
    if hit:
        hit["_hits"].append(label); covered.append((cls, key, label, hit))
    else:
        unlisted.append((cls, key, label))
overdue = [e for e in entries if e["_hits"] and e["target"] < a.today]
stale = [e for e in entries if not e["_hits"]]
soon = [e for e in entries if e["_hits"] and a.today <= e["target"] <= (dt.date.fromisoformat(a.today) + dt.timedelta(days=90)).isoformat()]
failed = bool(unlisted or overdue or problems or (a.strict and stale))

# ---------------------------------------------------------------- report
ts = d.get("metadata", {}).get("timestamp", "?")
L = [f"# CBOM gate: {'FAIL' if failed else 'PASS'}", "",
     f"CBOM `{Path(a.cbom).name}` ({ts}), allowlist `{Path(a.allowlist).name}` ({len(entries)} entries), checked against {a.today}.", "",
     f"- {len(assets)} assets need an entry: " + ", ".join(f"{sum(1 for x in assets if x[0] == k)} {k}" for k in CLASSES),
     f"- {len(unlisted)} not in the allowlist" + (" ❌" if unlisted else ""),
     f"- {len(overdue)} entries past their target date" + (" ❌" if overdue else ""),
     f"- {len(soon)} entries due within 90 days",
     f"- {len(stale)} stale entries (match nothing; remove them)" + (" ❌" if a.strict and stale else ""), ""]
if problems:
    L += ["## Invalid allowlist entries ❌", ""] + [f"- {x}" for x in problems] + [""]
if unlisted:
    L += ["## Not in the allowlist ❌", "",
          "New quantum-vulnerable or unencrypted assets. Either replace them, or add an entry with owner, target date and reason "
          f"to `{Path(a.allowlist).name}`.", "", "| Class | Match key | Asset |", "|---|---|---|"]
    L += [f"| {c} | `{k}` | {l} |" for c, k, l in unlisted] + [""]
if overdue:
    L += ["## Past the target date ❌", "", "| Entry | Owner | Target | Roadmap | Still present |", "|---|---|---|---|---|"]
    L += [f"| {e['_id']} | {e['owner']} | {e['target']} | {e.get('roadmap', '')} | {'; '.join(e['_hits'][:5])}{' …' if len(e['_hits']) > 5 else ''} |" for e in overdue] + [""]
if soon:
    L += ["## Due within 90 days", "", "| Entry | Owner | Target | Roadmap |", "|---|---|---|---|"]
    L += [f"| {e['_id']} | {e['owner']} | {e['target']} | {e.get('roadmap', '')} |" for e in soon] + [""]
if stale:
    L += ["## Stale entries", "", "These match nothing in this CBOM: the asset is gone (or the lab runs an experiment that removes it, "
          "e.g. JDK 25 on tier-2). Remove the entry once that is the normal state.", ""]
    L += [f"- {e['_id']} ({e['class']}: {', '.join(e['match'])})" for e in stale] + [""]
L += ["## Allowlist coverage", "", "| Entry | Class | Owner | Target | Roadmap | Assets |", "|---|---|---|---|---|---|"]
L += [f"| {e['_id']} | {e['class']} | {e['owner']} | {e['target']} | {e.get('roadmap', '')} | {len(e['_hits'])} |" for e in entries if e["_hits"]]
if a.json:
    Path(a.json).write_text(json.dumps({
        "verdict": "FAIL" if failed else "PASS", "today": a.today, "cbom_timestamp": ts,
        "assets": [{"class": c, "key": k, "label": l} for c, k, l in assets],
        "unlisted": [{"class": c, "key": k, "label": l} for c, k, l in unlisted],
        "problems": problems,
        "entries": [{"id": e["_id"], "class": e.get("class"), "owner": e.get("owner"), "target": e["target"],
                     "roadmap": str(e.get("roadmap", "")), "assets": e["_hits"],
                     "status": "stale" if not e["_hits"] else "overdue" if e in overdue else "due-soon" if e in soon else "ok"}
                    for e in entries]}, indent=1, ensure_ascii=False) + "\n")
text = "\n".join(L) + "\n"
if a.out:
    Path(a.out).write_text(text)
else:
    sys.stdout.write(text)
print(f"CBOM gate {'FAIL' if failed else 'PASS'}: {len(assets)} assets, {len(unlisted)} unlisted, {len(overdue)} overdue, "
      f"{len(stale)} stale, {len(problems)} invalid entries", file=sys.stderr)
sys.exit(1 if failed else 0)
