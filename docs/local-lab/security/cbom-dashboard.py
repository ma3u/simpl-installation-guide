#!/usr/bin/env python3
"""CBOM dashboard: readiness charts from a CBOM, as SVG files (for Markdown on GitHub) and one HTML page with hover
tooltips and table views.

    local-lab/security/cbom-dashboard.py cbom.cdx.json [-d out-dir] [--gate cbom-gate.json]
        [--tls tls-groups.tsv] [--tls-compare 'LABEL=tls-groups.tsv' ...] [--history 'tests/reports/*/cbom.cdx.json' ...]

Writes to out-dir (default: next to the CBOM):
    cbom-kpi.svg          stat tiles: crypto assets, quantum-vulnerable, hybrid key exchange, post-quantum certificates, gate
    cbom-vulnerable.svg   quantum-vulnerable or unencrypted assets by category
    cbom-deadlines.svg    allowlisted assets by target date (needs --gate, the JSON of cbom-gate.py --json)
    cbom-ca-lifetimes.svg CA certificates: valid until, against NIST's 2030 and 2035 dates
    cbom-trend.svg        readiness per inventory run (needs --history with at least two CBOMs)
    cbom-handshakes.svg   TLS handshakes hybrid vs classical (needs --tls, from cbom-tls-groups.sh)
    cbom-dashboard.html   all of the above on one page, with tooltips and tables
    (--html-only PATH writes just the page, e.g. presentation/cbom-dashboard.html for GitHub Pages)

Colours: the dataviz reference palette (one series hue, status colours only for state, always with a label).
Light and dark mode follow the viewer's system setting.
"""
import argparse, datetime as dt, glob, html, json, re
from pathlib import Path

ap = argparse.ArgumentParser()
ap.add_argument("cbom")
ap.add_argument("-d", "--out-dir", default=None)
ap.add_argument("--gate", default=None, help="JSON from cbom-gate.py --json")
ap.add_argument("--tls", default=None, help="tls-groups.tsv from cbom-tls-groups.sh")
ap.add_argument("--tls-compare", nargs="*", default=[], metavar="LABEL=TSV",
                help="handshake captures to compare side by side, e.g. 'JDK 21=a/tls-groups.tsv' 'JDK 25=b/tls-groups.tsv'")
ap.add_argument("--history", nargs="*", default=[], help="globs of earlier CBOMs for the trend")
ap.add_argument("--title", default="Simpl-Open CBOM: post-quantum readiness")
ap.add_argument("--cbom-link", default="cbom.cdx.json", help="link to the CBOM in the HTML page")
ap.add_argument("--html-only", default=None, help="write only the HTML page, to this path (e.g. for GitHub Pages)")
a = ap.parse_args()
OUT = Path(a.out_dir or Path(a.cbom).parent); OUT.mkdir(parents=True, exist_ok=True)
esc = lambda s: html.escape(str(s), quote=True)
W = 720
FONT = 'system-ui,-apple-system,"Segoe UI",sans-serif'
STYLE = f"""<style>
.cbv{{--surface:#ffffff;--ink:#191919;--ink2:#666666;--grid:#e7e7e7;--axis:#c2c2c2;--ring:rgba(11,11,11,.10);
--s1:#257de0;--s2:#f47230;--good:#0aac23;--warn:#fbb315;--crit:#dc3c3d;font-family:{FONT}}}
@media (prefers-color-scheme:dark){{.cbv{{--surface:#191919;--ink:#efefef;--ink2:#9c9c9c;--grid:#303030;--axis:#474747;
--ring:rgba(255,255,255,.10);--s1:#338ced;--s2:#e76624}}}}
.cbv .bg{{fill:var(--surface)}} .cbv .t1{{fill:var(--ink)}} .cbv .t2{{fill:var(--ink2)}} .cbv .grid{{stroke:var(--grid)}}
.cbv .axis{{stroke:var(--axis)}} .cbv .s1{{fill:var(--s1)}} .cbv .s2{{fill:var(--s2)}} .cbv .good{{fill:var(--good)}}
.cbv .warn{{fill:var(--warn)}} .cbv .crit{{fill:var(--crit)}} .cbv .tile{{fill:var(--surface);stroke:var(--ring)}}
.cbv [data-tip]:hover{{opacity:.8}}
</style>"""


def svg(h, body, label):
    return (f'<svg class="cbv" xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {W} {h}" width="{W}" height="{h}" '
            f'role="img" aria-label="{esc(label)}">{STYLE}<rect class="bg" width="{W}" height="{h}" rx="8"/>{body}</svg>')


def text(x, y, s, cls="t1", size=12, anchor="start", weight=400):
    return f'<text x="{x:.1f}" y="{y:.1f}" class="{cls}" font-size="{size}" text-anchor="{anchor}" font-weight="{weight}">{esc(s)}</text>'


def bar_h(x, y, w, h, cls, tip):
    """Horizontal bar anchored at x, 4px rounded at the data end only."""
    w = max(w, 0.0)
    if w < 4:
        return f'<rect x="{x:.1f}" y="{y:.1f}" width="{w:.1f}" height="{h}" class="{cls}" data-tip="{esc(tip)}"><title>{esc(tip)}</title></rect>'
    r = 4
    d = f"M{x:.1f},{y:.1f} h{w - r:.1f} a{r},{r} 0 0 1 {r},{r} v{h - 2 * r:.1f} a{r},{r} 0 0 1 -{r},{r} h-{w - r:.1f} z"
    return f'<path d="{d}" class="{cls}" data-tip="{esc(tip)}"><title>{esc(tip)}</title></path>'


def bar_v(x, base, w, h, cls, tip):
    """Vertical column on baseline `base`, 4px rounded at the top only."""
    if h < 4:
        return f'<rect x="{x:.1f}" y="{base - h:.1f}" width="{w}" height="{h:.1f}" class="{cls}" data-tip="{esc(tip)}"><title>{esc(tip)}</title></rect>'
    r = 4; y = base - h
    d = f"M{x:.1f},{base:.1f} v-{h - r:.1f} a{r},{r} 0 0 1 {r},-{r} h{w - 2 * r:.1f} a{r},{r} 0 0 1 {r},{r} v{h - r:.1f} z"
    return f'<path d="{d}" class="{cls}" data-tip="{esc(tip)}"><title>{esc(tip)}</title></path>'


def nice_max(v):
    if v <= 0: return 1
    for e in range(0, 7):
        for m in (1, 2, 2.5, 5):
            c = m * 10 ** e
            if c >= v: return c
    return v


# ---------------------------------------------------------------- facts from the CBOM
def facts(path):
    d = json.loads(Path(path).read_text())
    C = d.get("components", [])
    props = lambda c: {p["name"].removeprefix("simpl:"): p["value"] for p in c.get("properties", [])}
    meta = {p["name"].removeprefix("simpl:"): p["value"] for p in d.get("metadata", {}).get("properties", [])}
    vuln = {c["bom-ref"] for c in C if c.get("cryptoProperties", {}).get("assetType") == "algorithm"
            and c["cryptoProperties"].get("algorithmProperties", {}).get("nistQuantumSecurityLevel") == 0}
    crypto = [c for c in C if c.get("type") == "cryptographic-asset"]
    cat = {"Certificates": 0, "Keys and secrets": 0, "Algorithms": 0, "Classical TLS": 0, "Unencrypted listeners": 0}
    certs, certs_pq, cas = 0, 0, []
    for c in crypto:
        cp = c["cryptoProperties"]; at = cp.get("assetType"); p = props(c)
        if at == "algorithm" and c["bom-ref"] in vuln: cat["Algorithms"] += 1
        elif at == "certificate":
            certs += 1
            ce = cp.get("certificateProperties", {})
            if ce.get("subjectPublicKeyRef") in vuln: cat["Certificates"] += 1
            else: certs_pq += 1
            if p.get("ca") == "True":
                cas.append({"subject": ce.get("subjectName") or c.get("name"), "until": (ce.get("notValidAfter") or "")[:10],
                            "key": (ce.get("subjectPublicKeyRef") or "").removeprefix("alg-"), "vulnerable": ce.get("subjectPublicKeyRef") in vuln})
        elif at == "related-crypto-material":
            if cp.get("relatedCryptoMaterialProperties", {}).get("algorithmRef") in vuln: cat["Keys and secrets"] += 1
        elif at == "protocol":
            pp = cp.get("protocolProperties", {})
            if pp.get("version") == "plaintext" or p.get("tls") == "False" or p.get("listener-tls-disabled") == "True":
                cat["Unencrypted listeners"] += 1
            elif pp.get("type") == "tls":
                n, h = p.get("endpoints"), p.get("hybrid-endpoints")
                if (n and h and int(h) < int(n)) or not any("mlkem" in r for r in pp.get("cryptoRefArray", [])):
                    cat["Classical TLS"] += 1
    m = re.match(r"(\d+) of (\d+)", meta.get("TLS endpoints offering hybrid ML-KEM", ""))
    ep_h, ep_n = (int(m[1]), int(m[2])) if m else (0, 0)
    return {"timestamp": d.get("metadata", {}).get("timestamp", ""), "crypto": len(crypto),
            "libraries": sum(1 for c in C if c.get("type") == "library"),
            "containers": sum(1 for c in C if c.get("type") == "container"),
            "vulnerable": sum(cat.values()), "cat": cat, "certs": certs, "certs_pq": certs_pq, "cas": cas,
            "ep_h": ep_h, "ep_n": ep_n, "meta": meta}


F = facts(a.cbom)
G = json.loads(Path(a.gate).read_text()) if a.gate and Path(a.gate).exists() else None
TLS = None
if a.tls and Path(a.tls).exists():
    rows = [l.split("\t") for l in Path(a.tls).read_text().splitlines()[1:] if l.strip()]
    TLS = {"hybrid": sum(int(r[3]) for r in rows if "MLKEM" in r[2]), "classical": sum(int(r[3]) for r in rows if "MLKEM" not in r[2]),
           "rows": [r for r in rows if "MLKEM" not in r[2]]}
today = dt.date.today()
pct = lambda x, n: round(100 * x / n) if n else 0
charts = {}   # name -> (title, subtitle, svg, table html)


def table(head, rows):
    return ("<table><thead><tr>" + "".join(f"<th>{esc(h)}</th>" for h in head) + "</tr></thead><tbody>" +
            "".join("<tr>" + "".join(f"<td>{esc(c)}</td>" for c in r) + "</tr>" for r in rows) + "</tbody></table>")


# ---------------------------------------------------------------- 1. stat tiles
tiles = [
    ("Crypto assets", f"{F['crypto']}", f"plus {F['libraries']} crypto libraries", None, None),
    ("Vulnerable or unencrypted", f"{F['vulnerable']}", f"{pct(F['vulnerable'], F['crypto'])} % of crypto assets",
     pct(F['vulnerable'], F['crypto']), "crit"),
    ("Hybrid key exchange", f"{pct(F['ep_h'], F['ep_n'])} %", f"{F['ep_h']} of {F['ep_n']} TLS endpoints",
     pct(F['ep_h'], F['ep_n']), "good" if pct(F['ep_h'], F['ep_n']) >= 90 else "warn"),
    ("Post-quantum certificates", f"{pct(F['certs_pq'], F['certs'])} %", f"{F['certs_pq']} of {F['certs']} certificates",
     pct(F['certs_pq'], F['certs']), "crit" if pct(F['certs_pq'], F['certs']) < 50 else "warn"),
]
if TLS:
    n = TLS["hybrid"] + TLS["classical"]
    tiles.append(("Hybrid handshakes", f"{pct(TLS['hybrid'], n)} %", f"{TLS['hybrid']} of {n} in the test run",
                  pct(TLS['hybrid'], n), "good" if pct(TLS['hybrid'], n) >= 90 else "warn"))
if G:
    due = sorted({e["target"] for e in G["entries"] if e["status"] in ("due-soon", "ok") and e["assets"]})
    nxt = dt.date.fromisoformat(due[0]).strftime("%b %Y") if due else "–"
    tiles.append(("CBOM gate", ("✓ " if G["verdict"] == "PASS" else "✗ ") + G["verdict"],
                  f"{len(G['assets'])} allowlisted · next due {nxt}", None, "good" if G["verdict"] == "PASS" else "crit"))
cols = 3; tw = (W - 16 * (cols + 1)) / cols; th = 112
nrows = (len(tiles) + cols - 1) // cols
body = ""
for i, (lab, val, sub, meter, status) in enumerate(tiles):
    x = 16 + (i % cols) * (tw + 16); y = 16 + (i // cols) * (th + 16)
    body += f'<rect x="{x:.1f}" y="{y}" width="{tw:.1f}" height="{th}" rx="8" class="tile"/>'
    body += text(x + 16, y + 28, lab, "t2", 12)
    vcls = "t1"
    body += text(x + 16, y + 64, val, vcls, 30, weight=600)
    body += text(x + 16, y + 84, sub, "t2", 12)
    if meter is not None:
        mw = tw - 32
        body += f'<rect x="{x + 16:.1f}" y="{y + 96}" width="{mw:.1f}" height="6" rx="3" class="{status}" opacity=".2"/>'
        if meter > 0:
            body += f'<rect x="{x + 16:.1f}" y="{y + 96}" width="{max(mw * meter / 100, 6):.1f}" height="6" rx="3" class="{status}" data-tip="{esc(lab)}: {meter} %"><title>{esc(lab)}: {meter} %</title></rect>'
kpi_h = 16 + nrows * (th + 16)
charts["kpi"] = ("At a glance", f"CBOM of {F['timestamp'][:10]}: {F['crypto']} crypto assets, {F['libraries']} crypto libraries in {F['containers']} container images",
                 svg(kpi_h, body, "Stat tiles: " + "; ".join(f"{t[0]} {t[1]}" for t in tiles)),
                 table(["Measure", "Value", "Detail"], [(t[0], t[1], t[2]) for t in tiles]))

# ---------------------------------------------------------------- 2. vulnerable by category (horizontal bars, one series)
items = sorted(F["cat"].items(), key=lambda kv: -kv[1])
lw = 170; x0 = 16 + lw; x1 = W - 56; bh = 18; gap = 14; top = 16
mx = nice_max(max(v for _, v in items))
h = top + len(items) * (bh + gap) + 28
body = ""
for t in range(0, 5):
    v = mx * t / 4; xx = x0 + (x1 - x0) * v / mx
    body += f'<line x1="{xx:.1f}" x2="{xx:.1f}" y1="{top - 4}" y2="{h - 24}" class="grid"/>' + text(xx, h - 8, f"{v:g}", "t2", 11, "middle")
for i, (k, v) in enumerate(items):
    y = top + i * (bh + gap)
    body += text(16, y + 13, k, "t1", 12)
    body += bar_h(x0, y, (x1 - x0) * v / mx, bh, "s1", f"{k}: {v}")
    body += text(x0 + (x1 - x0) * v / mx + 6, y + 13, v, "t1", 12)
body += f'<line x1="{x0}" x2="{x0}" y1="{top - 4}" y2="{h - 24}" class="axis"/>'
charts["vulnerable"] = ("Quantum-vulnerable or unencrypted assets by category",
                        "Every asset here needs a post-quantum or encrypted replacement (CBOM gate classes)",
                        svg(h, body, "Bar chart: " + "; ".join(f"{k} {v}" for k, v in items)),
                        table(["Category", "Assets"], items))

# ---------------------------------------------------------------- 3. deadlines (columns by target date, status colours)
if G:
    by = {}
    for e in G["entries"]:
        if not e["assets"]: continue
        b = by.setdefault(e["target"], {"n": 0, "status": "ok", "steps": set(), "ids": []})
        b["n"] += len(e["assets"]); b["steps"].update(s.split("(")[0].strip() for s in e["roadmap"].split(",") if s.split("(")[0].strip() not in ("", "-"))
        b["ids"].append(e["id"])
        if e["status"] == "overdue" or (e["status"] == "due-soon" and b["status"] != "overdue"): b["status"] = e["status"]
    keys = sorted(by)
    left, right, top, base_pad = 40, 16, 28, 58
    h = 280; base = h - base_pad
    mx = nice_max(max(b["n"] for b in by.values()))
    slot = (W - left - right) / len(keys); cw = min(56, slot * 0.6)
    body = ""
    for t in range(0, 5):
        v = mx * t / 4; yy = base - (base - top) * v / mx
        body += f'<line x1="{left}" x2="{W - right}" y1="{yy:.1f}" y2="{yy:.1f}" class="grid"/>' + text(left - 6, yy + 4, f"{v:g}", "t2", 11, "end")
    for i, k in enumerate(keys):
        b = by[k]; cx = left + slot * i + (slot - cw) / 2; hh = (base - top) * b["n"] / mx
        cls = {"overdue": "crit", "due-soon": "warn"}.get(b["status"], "s1")
        d = dt.date.fromisoformat(k)
        tip = f"{d.strftime('%-d %b %Y')}: {b['n']} assets ({', '.join(b['ids'])})"
        body += bar_v(cx, base, cw, hh, cls, tip)
        body += text(cx + cw / 2, base - hh - 6, b["n"], "t1", 12, "middle")
        body += text(cx + cw / 2, base + 16, d.strftime("%b %Y"), "t1", 12, "middle")
        steps = ", ".join(sorted(b["steps"]))[:18]
        body += text(cx + cw / 2, base + 31, steps, "t2", 11, "middle")
        if b["status"] in ("overdue", "due-soon"):
            body += text(cx + cw / 2, base + 46, "✗ overdue" if b["status"] == "overdue" else "⚠ due ≤ 90 days", "t1", 11, "middle")
    body += f'<line x1="{left}" x2="{W - right}" y1="{base}" y2="{base}" class="axis"/>'
    charts["deadlines"] = ("When the assets must be gone",
                           f"Allowlisted assets by target date in cbom-allowlist.yaml (gate {G['verdict']}, checked {G['today']})",
                           svg(h, body, "Column chart of allowlisted assets per target date: " + "; ".join(f"{k} {by[k]['n']}" for k in keys)),
                           table(["Target", "Assets", "Status", "Roadmap", "Entries"],
                                 [(k, by[k]["n"], by[k]["status"], ", ".join(sorted(by[k]["steps"])), ", ".join(by[k]["ids"])) for k in keys]))

# ---------------------------------------------------------------- 4. CA lifetimes against 2030 / 2035
cas = sorted(F["cas"], key=lambda c: c["until"], reverse=True)
if cas:
    lw = 250; x0 = 16 + lw; x1 = W - 70; rh = 22; top = 34
    y0 = today.year; y1 = max(2040, max(int(c["until"][:4]) for c in cas if c["until"]) + 1)
    X = lambda dte: x0 + (x1 - x0) * ((dte - dt.date(y0, 1, 1)).days / ((dt.date(y1, 1, 1) - dt.date(y0, 1, 1)).days))
    h = top + len(cas) * rh + 30
    body = ""
    step = 5 if y1 - y0 > 20 else 2
    for yy in range(y0 - y0 % step + step, y1 + 1, step):
        xx = X(dt.date(yy, 1, 1))
        body += f'<line x1="{xx:.1f}" x2="{xx:.1f}" y1="{top - 6}" y2="{h - 26}" class="grid"/>' + text(xx, h - 10, yy, "t2", 11, "middle")
    for yy, lab in ((2031, "2030: deprecated"), (2036, "2035: disallowed")):
        xx = X(dt.date(yy, 1, 1))
        body += f'<line x1="{xx:.1f}" x2="{xx:.1f}" y1="{top - 14}" y2="{h - 26}" class="axis" stroke-width="2" stroke-dasharray="4 3"/>'
        body += text(xx - 4 if yy == 2031 else xx + 4, top - 16, lab, "t2", 11, "end" if yy == 2031 else "start")
    for i, c in enumerate(cas):
        y = top + i * rh
        subj = c["subject"] if len(c["subject"]) <= 38 else c["subject"][:36] + "…"
        body += text(16, y + 12, subj, "t1", 12)
        if not c["until"]: continue
        end = dt.date.fromisoformat(c["until"]); late = end > dt.date(2035, 12, 31)
        cls = "crit" if late else "s1"
        tip = f"{c['subject']}: {c['key']}, valid until {c['until']}" + (" (past NIST's 2035 cut-off)" if late else "")
        body += bar_h(X(today), y + 4, X(end) - X(today), 10, cls, tip)
        body += text(X(end) + 6, y + 12, c["until"][:4] + (" ✗" if late else ""), "t1", 11)
    charts["cas"] = ("CA certificates: how long they stay valid",
                     f"From today to the end of validity; {sum(1 for c in cas if c['until'] > '2035-12-31')} of {len(cas)} CAs outlive NIST's 2035 cut-off (red, ✗)",
                     svg(h, body, "Timeline of CA certificate validity: " + "; ".join(f"{c['subject']} until {c['until']}" for c in cas)),
                     table(["CA", "Key", "Valid until", "Past 2035"], [(c["subject"], c["key"], c["until"], "yes" if c["until"] > "2035-12-31" else "no") for c in cas]))

# ---------------------------------------------------------------- 5. trend over inventory runs
hist = {}
for g in a.history:
    for p in glob.glob(g):
        try:
            f = facts(p)
            if f["timestamp"]: hist[f["timestamp"]] = f
        except Exception:
            pass
hist[F["timestamp"]] = F
runs = [hist[k] for k in sorted(hist)]
if len(runs) >= 2:
    left, right, top = 44, 130, 20; h = 240; base = h - 36
    series = [("TLS endpoints with hybrid key exchange", "s1", "--s1", lambda f: pct(f["ep_h"], f["ep_n"])),
              ("Post-quantum certificates", "s2", "--s2", lambda f: pct(f["certs_pq"], f["certs"]))]
    X = lambda i: left + (W - left - right) * (i / (len(runs) - 1))
    Y = lambda v: base - (base - top) * v / 100
    body = ""
    for v in (0, 25, 50, 75, 100):
        body += f'<line x1="{left}" x2="{W - right}" y1="{Y(v):.1f}" y2="{Y(v):.1f}" class="grid"/>' + text(left - 6, Y(v) + 4, f"{v} %", "t2", 11, "end")
    for i, f in enumerate(runs):
        if len(runs) <= 12 or i % 2 == 0:
            body += text(X(i), base + 18, f["timestamp"][5:16].replace("T", " "), "t2", 11, "middle")
    for name, cls, var, fn in series:
        pts = [(X(i), Y(fn(f))) for i, f in enumerate(runs)]
        body += f'<polyline points="{" ".join(f"{x:.1f},{y:.1f}" for x, y in pts)}" fill="none" style="stroke:var({var})" stroke-width="2"/>'
        for (x, y), f in zip(pts, runs):
            tip = f"{f['timestamp'][:16].replace('T', ' ')}: {name} {fn(f)} %"
            body += f'<circle cx="{x:.1f}" cy="{y:.1f}" r="4" class="{cls}" style="stroke:var(--surface)" stroke-width="2" data-tip="{esc(tip)}"><title>{esc(tip)}</title></circle>'
        body += text(pts[-1][0] + 8, pts[-1][1] + 4, f"{fn(runs[-1])} % {name.split(' ')[0] if cls == 's2' else 'TLS hybrid'}", "t1", 11)
    body += f'<line x1="{left}" x2="{W - right}" y1="{base}" y2="{base}" class="axis"/>'
    lg = "".join(f'<rect x="{left + i * 260}" y="{h - 14}" width="10" height="10" rx="2" class="{cls}"/>' + text(left + 14 + i * 260, h - 5, name, "t2", 11)
                 for i, (name, cls, _, _) in enumerate(series))
    charts["trend"] = ("Readiness per inventory run", "Share of TLS endpoints with hybrid key exchange, and of post-quantum certificates",
                       svg(h + 4, body + lg, "Line chart over runs: " + "; ".join(f"{f['timestamp'][:10]} TLS {series[0][3](f)} %, certs {series[1][3](f)} %" for f in runs)),
                       table(["Run", "TLS endpoints hybrid", "PQ certificates", "Quantum-vulnerable assets"],
                             [(f["timestamp"][:16].replace("T", " "), f"{f['ep_h']} of {f['ep_n']}", f"{f['certs_pq']} of {f['certs']}", f["vulnerable"]) for f in runs]))

# ---------------------------------------------------------------- 6. handshakes (100 % bars per run and scope)
def tls_counts(path):
    rows = [l.split("\t") for l in Path(path).read_text().splitlines()[1:] if l.strip()]
    def cnt(rs): return (sum(int(r[3]) for r in rs if "MLKEM" in r[2]), sum(int(r[3]) for r in rs if "MLKEM" not in r[2]))
    return {"all": cnt(rows), "tier2": cnt([r for r in rows if "tier2-gateway" in r[1] or "tier-2-gateway" in r[1]]),
            "classical": [r for r in rows if "MLKEM" not in r[2]]}


RUNS = [(lbl, tls_counts(pth)) for lbl, pth in (x.split("=", 1) for x in a.tls_compare) if Path(pth).exists()]
if not RUNS and TLS:
    RUNS = [("This run", tls_counts(a.tls))]
if RUNS:
    x0, x1 = 196, W - 56; bh = 22; y = 16; body = ""; trows = []
    for scope, head in (("all", "All TLS handshakes"), ("tier2", "Between participants (tier-2 mTLS)")):
        body += text(16, y + 12, head, "t1", 12, weight=600); y += 22
        for lbl, c in RUNS:
            hy, cl = c[scope]; n = hy + cl
            if not n: continue
            wh = (x1 - x0) * hy / n; p = pct(hy, n)
            body += text(16, y + 15, lbl, "t2", 12)
            if hy:
                tip = f"{lbl}, {head.lower()}: {hy} of {n} hybrid ML-KEM"
                body += f'<rect x="{x0}" y="{y}" width="{max(wh - (2 if cl else 0), 1):.1f}" height="{bh}" rx="4" class="good" data-tip="{esc(tip)}"><title>{esc(tip)}</title></rect>'
            if cl:
                tip = f"{lbl}, {head.lower()}: {cl} of {n} classical only"
                body += f'<rect x="{x0 + wh:.1f}" y="{y}" width="{x1 - x0 - wh:.1f}" height="{bh}" rx="4" class="crit" data-tip="{esc(tip)}"><title>{esc(tip)}</title></rect>'
            body += f'<text x="{x0 + 8}" y="{y + 15}" font-size="12" fill="#ffffff" font-weight="600">{p} %</text>'
            body += text(x1 + 6, y + 15, f"{hy}/{n}", "t2", 11)
            trows.append((lbl, head, f"{hy} of {n}", f"{p} %"))
            y += bh + 8
        y += 6
    body += f'<rect x="16" y="{y + 2}" width="10" height="10" rx="2" class="good"/>' + text(30, y + 11, "✓ hybrid X25519MLKEM768", "t2", 11)
    body += f'<rect x="220" y="{y + 2}" width="10" height="10" rx="2" class="crit"/>' + text(234, y + 11, "✗ classical only (X25519)", "t2", 11)
    sub = ("Key exchange of every handshake on port 443 during the full test run (cbom-tls-groups.sh)" if len(RUNS) == 1 else
           "Same full test run, tier-2 gateways, proxies and authentication providers on " + " vs ".join(l for l, _ in RUNS) + " (cbom-tls-groups.sh)")
    tb = table(["Run", "Handshakes", "Hybrid", "Share"], trows)
    tb += "<p>Classical handshakes in the last run:</p>" + table(["Client", "Server", "Group", "Handshakes"], RUNS[-1][1]["classical"])
    charts["handshakes"] = ("TLS handshakes during the test run", sub,
                            svg(y + 22, body, "Bars per run: " + "; ".join(f"{r[0]} {r[1].lower()} {r[3]} hybrid" for r in trows)), tb)

# ---------------------------------------------------------------- write SVGs and the HTML page
names = {"kpi": "cbom-kpi.svg", "vulnerable": "cbom-vulnerable.svg", "deadlines": "cbom-deadlines.svg", "cas": "cbom-ca-lifetimes.svg",
         "trend": "cbom-trend.svg", "handshakes": "cbom-handshakes.svg"}
if not a.html_only:
    for k, (title, sub, s, _) in charts.items():
        (OUT / names[k]).write_text('<?xml version="1.0" encoding="UTF-8"?>\n' + s + "\n")
sections = "".join(f'<section><h2>{esc(t)}</h2><p class="sub">{esc(sub)}</p>{s}<details><summary>Table view</summary>{tb}</details></section>'
                   for t, sub, s, tb in charts.values())
page = f"""<!DOCTYPE html>
<html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>{esc(a.title)}</title>
<style>
:root{{color-scheme:light dark;--page:#f9f9f9;--ink:#191919;--ink2:#666;--card:#fff;--ring:rgba(11,11,11,.10)}}
@media (prefers-color-scheme:dark){{:root{{--page:#0b0b0b;--ink:#efefef;--ink2:#9c9c9c;--card:#191919;--ring:rgba(255,255,255,.10)}}}}
body{{margin:0;background:var(--page);color:var(--ink);font-family:{FONT}}}
main{{max-width:760px;margin:0 auto;padding:32px 16px 64px}} h1{{font-size:24px;margin:0 0 4px}} .sub{{color:var(--ink2);font-size:13px;margin:2px 0 12px}}
section{{background:var(--card);border:1px solid var(--ring);border-radius:12px;padding:16px 4px 8px;margin:16px 0}}
section h2{{font-size:16px;margin:0 16px}} section .sub{{margin:4px 16px 12px}} svg{{display:block;max-width:100%;height:auto}}
details{{margin:8px 16px;font-size:13px}} summary{{cursor:pointer;color:var(--ink2)}}
table{{border-collapse:collapse;margin-top:8px;width:100%}} th,td{{text-align:left;padding:4px 8px;border-bottom:1px solid var(--ring);font-variant-numeric:tabular-nums}}
#tip{{position:fixed;pointer-events:none;background:var(--ink);color:var(--card);font-size:12px;padding:6px 8px;border-radius:6px;display:none;max-width:320px;z-index:9}}
a{{color:inherit}}
</style></head><body><main>
<h1>{esc(a.title)}</h1>
<p class="sub">Measured from the live lab ({esc(F['timestamp'])}). CycloneDX 1.6 CBOM: <a href="{esc(a.cbom_link)}">cbom.cdx.json</a>.
What the numbers mean: <a href="https://github.com/ma3u/simpl-installation-guide/blob/main/docs/local-lab/security/CBOM.md">CBOM.md</a>,
plan: <a href="https://github.com/ma3u/simpl-installation-guide/blob/main/docs/local-lab/security/PQC-ROADMAP.md">PQC-ROADMAP.md</a>.</p>
{sections}
</main><div id="tip" role="tooltip"></div>
<script>
const tip=document.getElementById('tip');
document.querySelectorAll('[data-tip]').forEach(el=>{{
  el.querySelector('title')?.remove();
  el.addEventListener('mousemove',e=>{{tip.textContent=el.dataset.tip;tip.style.display='block';
    tip.style.left=Math.min(e.clientX+12,innerWidth-330)+'px';tip.style.top=(e.clientY+12)+'px';}});
  el.addEventListener('mouseleave',()=>tip.style.display='none');
}});
</script></body></html>
"""
if a.html_only:
    Path(a.html_only).write_text(page); print(a.html_only)
else:
    (OUT / "cbom-dashboard.html").write_text(page)
    print(f"{OUT}: " + ", ".join(names[k] for k in charts) + ", cbom-dashboard.html")
