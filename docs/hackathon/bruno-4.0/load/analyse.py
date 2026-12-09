#!/usr/bin/env python3
"""Turns a load/stress-hour.sh result directory into REPORT.md.
   python3 load/analyse.py load/reports/stress-<time>
Inputs: phases.csv, the phase reports (pods.log with RESULT and REQSTATS lines), and the monitor data
(top.csv, nodes.csv, pods-start.json, watchdog.log, warning-events.txt)."""
import csv, glob, json, os, re, statistics, sys
from collections import defaultdict

D = sys.argv[1]
HERE = os.path.dirname(os.path.abspath(__file__))
COLL = os.path.dirname(HERE)
phases = list(csv.DictReader(open(os.path.join(D, "phases.csv"))))
out = []
p = out.append


def pct(h, bounds, n, q, mx):
    if not n:
        return 0
    c = 0
    for i, k in enumerate(h):
        c += k
        if c >= q * n:
            return bounds[i] if i < len(bounds) else mx
    return mx


def request_url(name):
    f = os.path.join(COLL, name + ".yml")
    if not os.path.exists(f):
        return ""
    m = re.search(r'^\s+url: "([^"]+)"', open(f).read(), re.M)
    return m.group(1) if m else ""


# ---- load generator side --------------------------------------------------------------------------------------
per_phase = {}
for ph in phases:
    log = os.path.join(HERE, "reports", ph["report"], "pods.log")
    if not ph["report"] or not os.path.exists(log):
        continue
    runs, stats, bounds = [], {}, None
    for line in open(log):
        if "RESULT " in line:
            runs.append(dict(re.findall(r"(\w+)=(\S+)", line)))
        elif "REQSTATS " in line:
            j = json.loads(line.split("REQSTATS ", 1)[1])
            bounds = j["b"]
            for k, a in j["r"].items():
                t = stats.setdefault(k, {"n": 0, "fail": 0, "sum": 0, "max": 0, "h": [0] * len(a["h"]), "st": defaultdict(int)})
                t["n"] += a["n"]; t["fail"] += a["fail"]; t["sum"] += a["sum"]; t["max"] = max(t["max"], a["max"])
                t["h"] = [x + y for x, y in zip(t["h"], a["h"])]
                for s, c in a["st"].items():
                    t["st"][s] += c
    secs = int(ph["end"]) - int(ph["start"])
    per_phase[ph["phase"]] = dict(ph=ph, runs=runs, stats=stats, bounds=bounds, secs=secs)

p(f"# Load and stress test – {os.path.basename(D)}\n")
p("Folders: identity, onboarding and tier-2 paths of the SIMPL 4.0 collection, run inside dev01 "
  "(Bruno CLI pods in `g1-loadtest`). Each pod is one virtual user that runs the folders back to back.\n")
p("## Phases\n")
p("| Phase | Pods | Duration | Runs | Requests | Requests/s | Failed requests | Run time median | Run time p95 |")
p("|---|---:|---:|---:|---:|---:|---:|---:|---:|")
for name, x in per_phase.items():
    n = sum(s["n"] for s in x["stats"].values()); f = sum(s["fail"] for s in x["stats"].values())
    wall = sorted(int(r["wall_ms"]) for r in x["runs"] if r.get("wall_ms", "").isdigit())
    busy = int(x["ph"]["seconds"])
    p(f"| {name} | {x['ph']['pods']} | {busy // 60} min | {len(x['runs'])} | {n} | {n / busy:.1f} | "
      f"{f} ({100 * f / max(n, 1):.1f} %) | {statistics.median(wall) / 1000 if wall else 0:.1f} s | "
      f"{wall[min(len(wall) - 1, int(.95 * len(wall)))] / 1000 if wall else 0:.1f} s |")

# ---- latency per request ---------------------------------------------------------------------------------------
names = sorted({k for x in per_phase.values() for k in x["stats"]})
first = next(iter(per_phase), None)
with_stats = [k for k in per_phase if per_phase[k]["stats"]]
first = with_stats[0] if with_stats else None
peak = max(with_stats, key=lambda k: int(per_phase[k]["ph"]["pods"])) if with_stats else None
if peak:
    rows = []
    for k in names:
        b = per_phase[first]["stats"].get(k); t = per_phase[peak]["stats"].get(k)
        if not b or not t:
            continue
        bnd = per_phase[peak]["bounds"]
        b50, b95 = pct(b["h"], bnd, b["n"], .5, b["max"]), pct(b["h"], bnd, b["n"], .95, b["max"])
        t50, t95 = pct(t["h"], bnd, t["n"], .5, t["max"]), pct(t["h"], bnd, t["n"], .95, t["max"])
        rows.append((t95, k, b50, b95, t50, t95, t["max"], t["sum"] / t["n"], b["sum"] / b["n"],
                     100 * t["fail"] / t["n"], dict(t["st"])))
    rows.sort(reverse=True)
    p(f"\n## Slowest requests at the peak ({per_phase[peak]['ph']['pods']} pods) compared with the baseline\n")
    p("Latency in ms (percentiles from histogram buckets, so they are upper bounds). "
      "*Growth* = mean at peak ÷ mean at baseline.\n")
    p("| Request | Endpoint | Base p50 | Base p95 | Peak p50 | Peak p95 | Peak max | Growth | Failed at peak | Status codes at peak |")
    p("|---|---|---:|---:|---:|---:|---:|---:|---:|---|")
    for t95, k, b50, b95, t50, t95_, mx, tm, bm, fr, st in rows[:20]:
        url = request_url(k).replace("{{", "").replace("}}", "")
        p(f"| {k} | `{url[:70]}` | {b50} | {b95} | {t50} | {t95_} | {mx} | {tm / max(bm, 1):.1f}× | {fr:.1f} % | "
          + ", ".join(f"{s}: {c}" for s, c in sorted(st.items())) + " |")
    # by endpoint family
    fam = defaultdict(lambda: [0, 0, 0, 0])
    for k in names:
        for ph_name, idx in ((first, 0), (peak, 2)):
            s = per_phase[ph_name]["stats"].get(k)
            if s:
                u = request_url(k)
                m = re.match(r"\{\{(\w+)\}\}(/[^/?]*)(/[^/?]*)?", u)
                key = (m.group(1) + m.group(2) + (m.group(3) or "")) if m else u[:40]
                fam[key][idx] += s["sum"]; fam[key][idx + 1] += s["n"]
    p("\n## Mean latency by endpoint family\n")
    p("| Endpoint family | Baseline mean ms | Peak mean ms | Growth | Peak calls |")
    p("|---|---:|---:|---:|---:|")
    for key, (bs, bn, ts, tn) in sorted(fam.items(), key=lambda kv: -(kv[1][2] / max(kv[1][3], 1))):
        if tn:
            p(f"| `{key}` | {bs / max(bn, 1):.0f} | {ts / tn:.0f} | {(ts / tn) / max(bs / max(bn, 1), 1):.1f}× | {tn} |")

# ---- workloads ------------------------------------------------------------------------------------------------
limits = {}
pj = os.path.join(D, "pods-start.json")
if os.path.exists(pj):
    txt = open(pj).read()
    for chunk in re.split(r"(?m)^\{", txt):
        if not chunk.strip():
            continue
        try:
            j = json.loads("{" + chunk)
        except Exception:
            continue
        for it in j.get("items", []):
            for c in it["spec"].get("containers", []):
                r = c.get("resources", {})

                def cpu(v):
                    if not v:
                        return None
                    return float(v[:-1]) if v.endswith("m") else float(v) * 1000
                limits[(it["metadata"]["namespace"], it["metadata"]["name"], c["name"])] = (
                    cpu(r.get("requests", {}).get("cpu")), cpu(r.get("limits", {}).get("cpu")),
                    r.get("limits", {}).get("memory"))


def phase_of(ts):
    for ph in phases:
        if int(ph["start"]) <= ts <= int(ph["end"]):
            return ph["phase"]
    return None


top = os.path.join(D, "top.csv")
if os.path.exists(top):
    use = defaultdict(lambda: defaultdict(list))
    for r in csv.DictReader(open(top)):
        ph = phase_of(int(r["ts"]))
        if ph:
            use[(r["namespace"], r["pod"], r["container"])][ph].append((float(r["cpu_m"]), float(r["mem_mi"])))
    peak = max((ph["phase"] for ph in phases), key=lambda k: int(next(x["pods"] for x in phases if x["phase"] == k)))
    first = phases[0]["phase"]
    p(f"\n## Workloads: CPU and memory of the SIMPL services (baseline vs {peak})\n")
    p("CPU in millicores (avg/max over the phase), *of limit* = max CPU at the peak ÷ CPU limit. "
      "Sorted by CPU growth from baseline to peak. A service near 100 % of its limit is throttled.\n")
    p("| Namespace | Pod | Container | Base avg | Peak avg | Peak max | Growth | CPU request | CPU limit | Peak max of limit | Peak memory Mi | Memory limit |")
    p("|---|---|---|---:|---:|---:|---:|---:|---:|---:|---:|---|")
    rows = []
    for key, v in use.items():
        if key[0] == "g1-loadtest" or not first or not peak:
            continue
        b = v.get(first, []); t = v.get(peak, [])
        if not t:
            continue
        bavg = statistics.mean(x[0] for x in b) if b else 0
        tavg = statistics.mean(x[0] for x in t); tmax = max(x[0] for x in t); mem = max(x[1] for x in t)
        req, lim, mlim = limits.get(key, (None, None, None))
        rows.append((tavg - bavg, key, bavg, tavg, tmax, req, lim, mem, mlim))
    rows.sort(reverse=True)
    for d, key, bavg, tavg, tmax, req, lim, mem, mlim in rows[:20]:
        p(f"| {key[0]} | {re.sub(r'-[a-z0-9]{8,10}-[a-z0-9]{5}$', '', key[1])} | {key[2]} | {bavg:.0f} | {tavg:.0f} | {tmax:.0f} | "
          f"{tavg / max(bavg, 1):.1f}× | {req or '–'} | {lim or 'none'} | "
          f"{(f'{100 * tmax / lim:.0f} %') if lim else '–'} | {mem:.0f} | {mlim or 'none'} |")
    gen = [x for key, v in use.items() if key[0] == "g1-loadtest" for x in v.get(peak, [])]
    if gen:
        p(f"\nLoad generator at the peak: {len({k for k in use if k[0] == 'g1-loadtest'})} pod samples, "
          f"CPU avg {statistics.mean(x[0] for x in gen):.0f} m, max {max(x[0] for x in gen):.0f} m per pod (no CPU limit).")

nodes = os.path.join(D, "nodes.csv")
if os.path.exists(nodes):
    nu = defaultdict(lambda: defaultdict(list))
    for r in csv.DictReader(open(nodes)):
        ph = phase_of(int(r["ts"]))
        if ph:
            nu[ph][r["node"]].append(int(r["cpu_pct"].rstrip("%")))
    p("\n## Nodes: max CPU % per phase\n")
    p("| Phase | " + " | ".join(n[-5:] for n in sorted(next(iter(nu.values()), {}))) + " |")
    p("|---|" + "---:|" * len(next(iter(nu.values()), {})))
    for ph in per_phase:
        if ph in nu:
            p(f"| {ph} | " + " | ".join(str(max(nu[ph][n])) for n in sorted(nu[ph])) + " |")

for fname, title in (("watchdog.log", "Watchdog"), ("warning-events.txt", "Kubernetes warning events (SIMPL namespaces)")):
    f = os.path.join(D, fname)
    if os.path.exists(f) and os.path.getsize(f):
        p(f"\n## {title}\n\n```\n" + "".join(open(f).readlines()[-40:]) + "```")
open(os.path.join(D, "REPORT.md"), "w").write("\n".join(out) + "\n")
print("\n".join(out))
