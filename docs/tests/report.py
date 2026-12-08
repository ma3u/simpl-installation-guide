#!/usr/bin/env python3
"""Redacts secrets in a test-run folder and writes REPORT.md and REPORT.html (same content, for the browser)
from the Bruno JSON and endpoint TSV files.

    python3 tests/report.py tests/reports/<date> <path to Bruno .env>

Redacted in every file: the demo passwords (plain, URL- and JSON-encoded) and every JWT.
The script stops with an error if a password is still found afterwards.
"""
import html, json, re, sys, urllib.parse
from collections import OrderedDict
from pathlib import Path

R = Path(sys.argv[1])
ENV = Path(sys.argv[2])
NAMES = {"local": "Local lab (kind on OrbStack, `simpl.test`)",
         "stackit": "STACKIT (SKE, `simplhack.runs.onstackit.cloud`)"}

# Known causes of failing steps, keyed by request path prefix. Kept short; details in FINDINGS.md.
KNOWN = OrderedDict([
    ("06-Data-exchange/02", "The Authority's Schema Manager is not reachable, so no data-offering schema (finding L45)."),
    ("06-Data-exchange/07", "The SD tooling lists no schema: step 02 failed or the schema-sync adapter did not run (L45)."),
    ("06-Data-exchange/10", "Registration/signature failed. HTTP 500 'Last unit does not have enough valid bits' = the VC "
                            "issuer still has placeholder credentials: run `local-lab/33-data-exchange-prereqs.sh` (L51)."),
    ("06-Data-exchange/11", "Publication refused. 422 'Expected domain: ...#SlaAgreements' = catalogue ontology not fixed: "
                            "run `local-lab/33-data-exchange-prereqs.sh` (L52)."),
    ("06-Data-exchange/2", "Contract or transfer failed; if earlier steps failed, this follows from them. A transfer that "
                           "never completes: check the sample object in the Provider bucket (33-data-exchange-prereqs.sh)."),
    ("06-Data-exchange/1", "Follows from the publication steps 10/11 (nothing to find, contract or transfer)."),
])
PAUSED = ("The data services are **paused on purpose** in the local lab "
          "(`local-lab/22-pause-data-services.sh`, memory): the federated catalogue, schema manager, SD tooling, "
          "search, contract, EDC and quality-scoring services answer 5xx. Run these folders on STACKIT, or resume "
          "the services first (`22-pause-data-services.sh dataexchange`).")
# Folders that call the data services, which the local lab pauses (06 data exchange, 10 catalogue/contract
# refusals, 11 quality scoring; consent management in 11 stays up).
PAUSED_FOLDERS = ("06", "10", "11")
# web UIs of the paused data services: the endpoint check runs with them paused, so they answer 503 locally
PAUSED_HOSTS = ("schema-manager-fe.", "vocabulary-manager.", "catalogue-ui.", "files.", "gitea.",
                "participant-oauth-client.", "sd-ui.", "superset.")


def paused_host(t, url):
    return t == "local" and url.split("//")[-1].startswith(PAUSED_HOSTS)


def phased(t):
    """PHASES=1 run (tests/local-phases.sh): the data folders ran in phase B with their services up."""
    return (R / f"{t}-B.json").exists()


def skipped(t):
    """Folders run-all.sh left out for this target (LOCAL_SKIP, or a PHASES=1 run whose phase B was skipped)."""
    p = R / f"{t}.skipped"
    return p.read_text().split() if p.exists() else []


def paused(t, f):
    return t == "local" and f[:2] in PAUSED_FOLDERS and not phased(t)


def redact(paths):
    env = dict(l.strip().split("=", 1) for l in ENV.read_text().splitlines() if "=" in l)
    secrets = set()
    for v in env.values():
        if v:
            secrets |= {v, urllib.parse.quote(v, safe=""), urllib.parse.quote_plus(v), json.dumps(v)[1:-1]}
    jwt = re.compile(r"eyJ[A-Za-z0-9_-]{8,}\.[A-Za-z0-9_-]{8,}\.[A-Za-z0-9_-]{8,}")
    for p in paths:
        s = p.read_text(errors="replace")
        for x in sorted(secrets, key=len, reverse=True):
            s = s.replace(x, "REDACTED")
        s = jwt.sub("REDACTED-JWT", s)
        p.write_text(s)
        if any(x in s for x in secrets) or "PRIVATE KEY" in s:
            sys.exit(f"secret still present in {p}")


def eps_b(t):
    """Endpoint check of a two-phase run with the data services' web UIs up, if there was one."""
    f = R / f"{t}-ui-endpoints.tsv"
    return [l.split("\t") for l in f.read_text().splitlines() if l.strip()] if f.exists() else []


def load(t):
    d = json.loads((R / f"{t}.json").read_text())[0]
    meta = (R / f"{t}.meta").read_text().split("\t") if (R / f"{t}.meta").exists() else [t, "?", "?"]
    eps = [l.split("\t") for l in (R / f"{t}-endpoints.tsv").read_text().splitlines() if l.strip()] \
        if (R / f"{t}-endpoints.tsv").exists() else []
    return d, meta, eps


def folder(r):
    return r["test"]["filename"].split("/")[0]


def counts(results):
    out = OrderedDict()
    for r in results:
        f = out.setdefault(folder(r), [0, 0, 0, 0])
        t = r.get("testResults", [])
        f[0] += 1
        f[1] += int(r.get("status") == "pass" and all(x["status"] == "pass" for x in t))
        f[2] += len(t)
        f[3] += sum(x["status"] == "pass" for x in t)
    return out


def why(t, r):
    fn = r["test"]["filename"]
    status = r.get("response", {}).get("status")
    if paused(t, fn) and (not isinstance(status, int) or status >= 500):
        return PAUSED
    for k, v in KNOWN.items():
        if fn.startswith(k):
            return v
    return ""

def mark(passed, total, paused=False):
    if passed == total:
        return "✅"
    return "⏸" if paused else ("🟡" if passed else "❌")


def cls(text):
    for sym, c in (("❌", "bad"), ("⏸", "paused"), ("🟡", "warn"), ("✅", "ok")):
        if sym in text:
            return c
    return ""


CSS = """body{font:15px/1.55 -apple-system,BlinkMacSystemFont,"Segoe UI",sans-serif;max-width:1180px;margin:32px auto;
padding:0 24px;color:#1f2328}h1,h2{border-bottom:1px solid #d1d9e0;padding-bottom:.3em}h2{margin-top:2em}
table{border-collapse:collapse;margin:1em 0;font-size:13.5px;display:block;overflow-x:auto}
th,td{border:1px solid #d1d9e0;padding:6px 10px;vertical-align:top}th{background:#f6f8fa}
code{background:#eff1f3;padding:.15em .35em;border-radius:5px;font-size:85%}
pre{background:#f6f8fa;padding:14px;border-radius:6px;overflow:auto;font-size:12.5px}pre code{background:none;padding:0}
img{border:1px solid #d1d9e0;border-radius:6px;margin:4px}a{color:#0969da}
td.ok{background:#dafbe1;color:#116329}td.bad{background:#ffebe9;color:#a40e26;font-weight:600}
td.warn{background:#fff8c5;color:#7d4e00}td.paused{background:#eaeef2;color:#57606a}
tr.bad>td:first-child{border-left:4px solid #cf222e}tr.paused>td:first-child{border-left:4px solid #8c959f}
tr.ok>td:first-child{border-left:4px solid #1a7f37}"""


def inline(t):
    """The Markdown this script writes: `code`, **bold**, [text](link), raw <img> tags, trailing two-space breaks."""
    link = re.search(r"\[([^\]]+)\]\(([^)\s]+)\)", t)
    if link:  # link text may hold `code`
        href = html.escape(link[2].replace("REPORT.md", "REPORT.html"))
        return inline(t[:link.start()]) + f'<a href="{href}">{inline(link[1])}</a>' + inline(t[link.end():])
    parts = re.split(r"(`[^`]*`|<img [^>]*>)", t)
    out = []
    for x in parts:
        if x.startswith("`") and x.endswith("`") and len(x) > 1:
            out.append(f"<code>{html.escape(x[1:-1])}</code>")
        elif x.startswith("<img "):
            out.append(x)
        else:
            x = html.escape(x, quote=False)
            x = re.sub(r"\*\*(.+?)\*\*", r"<strong>\1</strong>", x)
            out.append(x)
    s = "".join(out)
    return s[:-2] + "<br>" if t.endswith("  ") else s


def to_html(lines, title):
    out, i = [], 0
    while i < len(lines):
        l = lines[i]
        if l.startswith("```"):
            j = i + 1
            while j < len(lines) and not lines[j].startswith("```"):
                j += 1
            out.append("<pre><code>" + html.escape("\n".join(lines[i + 1:j])) + "</code></pre>")
            i = j + 1
            continue
        m = re.match(r"(#{1,3}) (.*)", l)
        if m:
            n, t = len(m[1]), m[2]
            anchor = re.sub(r"[^a-z0-9 -]", "", t.lower()).strip().replace(" ", "-")
            out.append(f'<h{n} id="{anchor}">{inline(t)}</h{n}>')
        elif l.startswith("|"):
            rows = []
            while i < len(lines) and lines[i].startswith("|"):
                rows.append([c.strip() for c in lines[i].strip().strip("|").split(" | ")])
                i += 1
            out.append("<table><thead><tr>" + "".join(f"<th>{inline(c)}</th>" for c in rows[0]) + "</tr></thead><tbody>")
            for r in rows[2:]:
                rc = cls(r[0]) or ("bad" if any("❌" in c for c in r) else "")
                out.append(f'<tr class="{rc}">' + "".join(f'<td class="{cls(c)}">{inline(c)}</td>' for c in r) + "</tr>")
            out.append("</tbody></table>")
            continue
        elif l.strip():
            para = []
            while i < len(lines) and lines[i].strip() and not re.match(r"(#|\||```)", lines[i]):
                para.append(inline(lines[i]))
                i += 1
            out.append("<p>" + "\n".join(para) + "</p>")
            continue
        i += 1
    return (f'<!DOCTYPE html>\n<html lang="en"><head><meta charset="utf-8"><title>{html.escape(title)}</title>'
            f"<style>{CSS}</style></head><body>\n" + "\n".join(out) + "\n</body></html>\n")


def official():
    """Section for the official simpl-iaa-test-automation run (run-all.sh with OFFICIAL=1), if there is one."""
    o = R / "official-stackit"
    if not o.is_dir():
        return []
    L = ["## Official Simpl IAA suite (STACKIT)", "",
         "The Simpl test team's own [simpl-iaa-test-automation](https://code.europa.eu/simpl/simpl-open/testing/"
         "simpl-iaa-test-automation), read-only part of its smoke suite: every protected IAA endpoint must refuse "
         "anonymous and wrong-role callers. Nothing is written. How and why: "
         "[`tests/official/README.md`](../../official/README.md).", ""]
    meta = (o / "meta").read_text().split("\t") if (o / "meta").exists() else ["", "?", "?", "?"]
    try:
        features = json.loads((o / "cucumber.json").read_text())
    except Exception:
        return L + [f"❌ No Cucumber report: the run did not complete (exit {meta[3].strip()}). See [run.log](official-stackit/run.log).", ""]
    rows = []
    for f in features:
        for sc in f.get("elements", []):
            if sc.get("type") == "background":
                continue
            fail = ""
            for st in sc.get("before", []) + sc.get("steps", []) + sc.get("after", []):
                r = st.get("result", {})
                if r.get("status") not in ("passed", "skipped"):
                    msg = (r.get("error_message") or r.get("status") or "").strip().splitlines()
                    fail = f"{st.get('keyword', '')}{st.get('name', '')}".strip() + " → " + (msg[0][:200] if msg else "")
                    break
            rows.append((f.get("uri", "").split("/")[-1].replace(".feature", ""), sc.get("name", ""), fail))
    ok = sum(not r[2] for r in rows)
    tags = next((l.split("Tags: ", 1)[1].strip() for l in (o / "run.log").read_text(errors="replace").splitlines()
                 if l.startswith("Tags: ")), "?") if (o / "run.log").exists() else "?"
    L += ["| Target | Started (UTC) | Duration | Scenarios passed | Tags | Details |", "|---|---|---|---|---|---|",
          f"| {NAMES['stackit']} | {meta[1]} | {meta[2].strip()} s | **{ok}/{len(rows)}** {mark(ok, len(rows))} | "
          f"`{tags}` | [scenarios](official-stackit/SUMMARY.html) · [Cucumber JSON](official-stackit/cucumber.json) · "
          f"[Maven log](official-stackit/mvn-test.log) |", ""]
    bad = [r for r in rows if r[2]]
    if bad:
        L += ["| Scenario | First failing step |", "|---|---|"]
        L += [f"| ❌ {fe}: {n} | {fl.replace('|', '/')} |" for fe, n, fl in bad] + [""]
    if (o / "SUMMARY.md").exists():
        (o / "SUMMARY.html").write_text(to_html((o / "SUMMARY.md").read_text().splitlines(), "Official IAA suite"))
    return L


def cbom():
    """Section for the local lab's CBOM (run-all.sh with CBOM=1): readiness measures, diff headline, TLS handshakes."""
    if not (R / "cbom-summary.md").exists() and not (R / "tls-groups.tsv").exists():
        return []
    L = ["## Cryptography (CBOM), local lab", "",
         "Measured after the Bruno run by `local-lab/security/cbom-collect.py` and built into a CycloneDX 1.6 CBOM "
         "by `cbom.py`; what the numbers mean: [`CBOM.md`](../../../local-lab/security/CBOM.md).", ""]
    if (R / "cbom-kpi.svg").exists():
        L += ["![CBOM stat tiles](cbom-kpi.svg)", "", "Charts: [dashboard](cbom-dashboard.html) (open locally for tooltips and tables) · "
              + " · ".join(f"[{n.removeprefix('cbom-').removesuffix('.svg')}]({n})" for n in
                           ("cbom-vulnerable.svg", "cbom-deadlines.svg", "cbom-ca-lifetimes.svg", "cbom-trend.svg", "cbom-handshakes.svg")
                           if (R / n).exists()), ""]
    if (R / "cbom-summary.md").exists():
        rows, intable = [], False   # the first table only: the readiness measures
        for l in (R / "cbom-summary.md").read_text().splitlines():
            if l.startswith("| Measure"): intable = True; continue
            if intable and not l.startswith("|"): break
            if intable and l.startswith("| "): rows.append(l)
        L += ["| Measure | Value |", "|---|---|"] + rows + [""]
    else:
        L += ["❌ No CBOM: see [cbom.log](cbom.log).", ""]
    files = [f"[{n}]({n})" for n in ("cbom.cdx.json", "cbom-summary.md", "cbom-diff.md", "cbom-gate.md", "tls-groups.tsv", "cbom-facts.json")
             if (R / n).exists()]
    if (R / "cbom-diff.md").exists():
        head = next((l for l in (R / "cbom-diff.md").read_text().splitlines() if l.startswith("## Components")), "")
        old = next((l for l in (R / "cbom-diff.md").read_text().splitlines() if l.startswith("Old:")), "")
        L += [f"**Change since the last CBOM** ({old.removeprefix('Old: ').strip()}): {head.removeprefix('## Components: ')}.", ""]
    if (R / "cbom-gate.md").exists():
        g = (R / "cbom-gate.md").read_text().splitlines()
        verdict = g[0].removeprefix("# CBOM gate: ").strip()
        facts = "; ".join(l.removeprefix("- ").replace(" ❌", "") for l in g if l.startswith("- ") and ("not in the allowlist" in l or "past their" in l))
        L += [f"**CBOM gate** ([cbom-allowlist.yaml](../../../local-lab/security/cbom-allowlist.yaml)): "
              f"{'✅ PASS' if verdict == 'PASS' else '❌ FAIL'}, {facts}. Details: [cbom-gate.md](cbom-gate.md).", ""]
    if (R / "tls-groups.tsv").exists():
        rows = [l.split("\t") for l in (R / "tls-groups.tsv").read_text().splitlines()[1:] if l.strip()]
        tot = sum(int(r[3]) for r in rows); hyb = sum(int(r[3]) for r in rows if "MLKEM" in r[2])
        t2 = [r for r in rows if "tier2-gateway" in r[1]]
        t2t = sum(int(r[3]) for r in t2); t2h = sum(int(r[3]) for r in t2 if "MLKEM" in r[2])
        L += [f"**TLS handshakes during the Bruno run:** {hyb} of {tot} hybrid ML-KEM; tier-2 mTLS between participants "
              f"{t2h} of {t2t}. Classical ones:", ""]
        cl = [r for r in rows if "MLKEM" not in r[2]]
        L += ["| Client | Server | Group | Handshakes |", "|---|---|---|---|"] + [f"| {r[0]} | {r[1]} | {r[2]} | {r[3]} |" for r in cl] + [""]
    L += ["Files: " + " · ".join(files), ""]
    return L


def main():
    targets = [t for t in ("local", "stackit") if (R / f"{t}.json").exists()]
    redact([p for p in R.iterdir() if p.suffix in (".json", ".html", ".xml", ".log")]
           + [p for p in (R / "official-stackit").glob("*") if p.suffix in (".json", ".log", ".md")])
    data = {t: load(t) for t in targets}
    L = [f"# Test report {R.name}", "",
         f"All tests of the Bruno collection **SIMPL** ({max(data[t][0]['summary']['totalRequests'] for t in targets)} requests incl. poll rounds, "
         f"{max(data[t][0]['summary']['totalTests'] for t in targets)} tests) and an endpoint check of every public "
         "Ingress, run against the local lab and the STACKIT install with the same collection and "
         "[`tests/run-all.sh`](../../run-all.sh). Secrets are redacted in all files of this folder.", "",
         "## Summary", "",
         "| Target | Started (UTC) | Duration | Requests passed | Tests passed | Core 00–05 | Data exchange 06 | Management & negative 07–11 | Endpoints (valid cert / reachable) | Bruno report |",
         "|---|---|---|---|---|---|---|---|---|---|"]
    for t in targets:
        d, meta, eps = data[t]
        s = d["summary"]
        c = counts(d["results"])
        core = [sum(v[i] for k, v in c.items() if k[:2] < "06") for i in range(4)]
        dx = c.get("06-Data-exchange", [0, 0, 0, 0])
        ext = [sum(v[i] for k, v in c.items() if k[:2] > "06") for i in range(4)]
        sum_eps = eps_b(t) or eps   # two-phase run: count the check with the web UIs up
        cert = sum(e[4].strip() in ("cert-ok", "tls-ok") for e in sum_eps)
        down = [e for e in sum_eps if e[3].strip() in ("503", "000", "502", "504")]
        up = len(sum_eps) - len(down)
        ep_paused = bool(down) and all(paused_host(t, e[1].strip()) for e in down)
        lo = t == "local" and not phased(t)
        if (R / f"{t}-A.json").exists():   # PHASES=1: one Bruno report per phase
            links = " · ".join(f"[{p} HTML]({t}-{p}.html) · [{p} JUnit]({t}-{p}.xml)" for p in "AB"
                               if (R / f"{t}-{p}.html").exists()) + f" · [log]({t}.log)"
        else:
            links = f"[HTML]({t}.html) · [JUnit]({t}.xml) · [log]({t}.log)"
        dx_cell = f"{dx[3]}/{dx[2]} {mark(dx[3], dx[2], lo)}" if dx[2] else "– (not in this run)"
        ext_cell = f"{ext[3]}/{ext[2]} {mark(ext[3], ext[2], lo)}" if ext[2] else "– (not in this run)"
        sk = skipped(t)
        if [f for f in sk if f[:2] > "06"] and ext[2]:
            ext_cell += " (" + ", ".join(f[:2] for f in sk if f[:2] > "06") + " skipped)"
        if "06-Data-exchange" in sk:
            dx_cell = "– skipped locally"
        L.append(f"| {NAMES[t]} | {meta[1]} | {meta[2].strip()} s | "
                 f"{s['passedRequests']}/{s['totalRequests']} {mark(s['passedRequests'], s['totalRequests'], lo)} | "
                 f"{s['passedTests']}/{s['totalTests']} {mark(s['passedTests'], s['totalTests'], lo)} | "
                 f"**{core[3]}/{core[2]}** {mark(core[3], core[2])} | {dx_cell} | {ext_cell} | "
                 f"{cert}/{len(sum_eps)} {mark(cert, len(sum_eps))} / {up}/{len(sum_eps)} "
                 f"{mark(up, len(sum_eps), lo or ep_paused)}{' (UIs up)' if eps_b(t) else ''} | "
                 f"{links} |")
    shots = []
    for t in targets:
        phases = [(f"img/{t}-{p}-summary.jpg", f"Bruno run dashboard, {t}, phase {p} ({what})")
                  for p, what in (("A", "core"), ("B", "data exchange")) if (R / "img" / f"{t}-{p}-summary.jpg").exists()]
        if phases:      # two-phase run (tests/local-phases.sh): one dashboard per phase
            shots += phases
        elif (R / "img" / f"{t}-summary.jpg").exists():
            shots.append((f"img/{t}-summary.jpg", f"Bruno run dashboard, {t}"))
    if (R / "img" / "stackit-requests.jpg").exists():
        shots.append(("img/stackit-requests.jpg", "Bruno run dashboard, STACKIT, requests of folder 06-Data-exchange"))
    if shots:
        L += ["", " ".join(f'<img src="{p}" alt="{a}" width="400">' for p, a in shots)]
    L += ["", "**Legend:** ✅ passed · ❌ failed · 🟡 partly passed · ⏸ failed only because the services are paused on "
          "purpose (local lab, memory)."]
    if eps_b("local"):
        L += ["", "**Local endpoints:** checked twice. After the Bruno run the data services' web UIs (schema and "
              "vocabulary manager, catalogue UIs, SD UI, files, Gitea, OAuth client, Superset) are resumed on their own "
              "and every endpoint must answer (column \"web UIs up\", the number in the summary). Then the lab is back "
              "in its default state with the data services paused, and those UIs answer 503: ⏸, not a failure "
              "(column \"after restore\")."]
    elif any(paused_host("local", e[1].strip()) and e[3].strip() == "503" for e in data.get("local", (0, 0, []))[2]):
        L += ["", "**Local endpoints:** the endpoint check runs after the Bruno run, when the lab is back in its "
              "default state with the data services paused. Their web UIs (schema and vocabulary manager, catalogue UIs, SD wizard, "
              "files, Gitea, OAuth client, Superset) then answer 503: ⏸, not a failure. Their APIs are tested in "
              "folders 06, 10 and 11 while they are up."]
    if skipped("local") and not (R / "local-A.json").exists():
        L += ["", f"**Local lab:** folders {', '.join(f[:2] for f in skipped('local'))} are **skipped** "
              "(`LOCAL_SKIP` in `run-all.sh`): their data services stay paused because the laptop VM can't run them "
              "next to the IAA core. They run on STACKIT. `LOCAL_SKIP= tests/run-all.sh` runs them anyway."]
    if (R / "local-A.json").exists():
        b = ("phase B: folders 01, 06, 10, 11 with the data services up and onboarding-be and Apprise held at 0 "
             "(EJBCA stays up: tier-2 mTLS between the participants needs it)"
             if phased("local") else "phase B **skipped** (not enough memory or pods not ready, see `local-phases.log`)")
        L += ["", "**Local lab in two phases** (`PHASES=1`, [`tests/local-phases.sh`](../../local-phases.sh)), because the "
              f"laptop VM can't run the IAA core and the data services at once: phase A: folders 00–05 and 07–09 with "
              f"the data services paused; {b}. Results merged; the lab is restored afterwards. Log: "
              "[local-phases.log](local-phases.log)."]
    L += ["", "**Reading it:** folders 00–05 (platform, logins, Authority, applicant, tier-2 trust, refusals) must be "
          "green. Folder 06 publishes a data offering as the Provider, finds it as the Consumer, negotiates a contract "
          "and transfers a sample object S3 to S3 (Simpl-Open 4.1 flow; run `local-lab/33-data-exchange-prereqs.sh` "
          "once per install). In the local lab its data services are paused on purpose (see "
          "[Failures](#failures-and-causes)). Folders 07–11 add the management APIs and negative cases of the "
          "official suites: users and roles, identity attributes (each creates a test object and deletes it in the "
          "same run), public credential endpoints, catalogue and contract refusals (10 needs the data services), "
          "consent management and quality scoring.", "",
          "## Results per folder", "",
          "| Folder | " + " | ".join(f"{t}: requests" + " | " + f"{t}: tests" for t in targets) + " |",
          "|---|" + "---|---|" * len(targets)]
    allf = OrderedDict()
    for t in targets:
        for k in counts(data[t][0]["results"]):
            allf[k] = 1
    for f in sorted(allf):
        row = [f]
        for t in targets:
            v = counts(data[t][0]["results"]).get(f, [0, 0, 0, 0])
            p = paused(t, f)
            if f in skipped(t):
                row += ["– skipped locally", "–"]
                continue
            if not v[0]:
                row += ["– not run", "–"]
                continue
            row += [f"{v[1]}/{v[0]} {mark(v[1], v[0], p)}", f"{v[3]}/{v[2]} {mark(v[3], v[2], p)}"]
        L.append("| " + " | ".join(row) + " |")

    L += [""] + official() + cbom()
    L += ["## Failures and causes", ""]
    for t in targets:
        fails = [r for r in data[t][0]["results"]
                 if r.get("status") != "pass" or any(x["status"] != "pass" for x in r.get("testResults", []))]
        L += [f"### {NAMES[t]}", ""]
        if not fails:
            L += ["✅ None.", ""]
            continue
        L += ["| Request | HTTP | Failed checks | Cause |", "|---|---|---|---|"]
        causes = OrderedDict()
        for r in fails:
            bad = [x["description"] for x in r.get("testResults", []) if x["status"] != "pass"] or [r.get("error") or "script error"]
            c = why(t, r)
            n = causes.setdefault(c, len(causes) + 1) if c else None
            L.append(f"| {'⏸' if c == PAUSED else '❌'} {r['test']['filename'].replace('.yml', '')} | {r.get('response', {}).get('status', '–')} | "
                     f"{'; '.join(bad)} | {f'({n})' if n else 'unknown'} |")
        L.append("")
        L += [f"({n}) {c}  " for c, n in causes.items()] + [""]

    L += ["## Endpoints", "",
          "Every host of every Ingress, called from this Mac: DNS answer, certificate verified by curl against the "
          "system trust store (Let's Encrypt on STACKIT, the lab CA in the keychain locally), HTTP status of the "
          "Ingress path. 401/302/307 are logins or redirects (the service is up); 503 means no ready backend.", ""]
    for t in targets:
        eps = data[t][2]
        b = {e[1].strip(): e[3].strip() for e in eps_b(t)}
        def http(code, paused_ok):
            down = code in ("502", "503", "504", "000")
            return code + " " + (("⏸" if paused_ok else "❌") if down else "✅")
        if b:
            L += [f"### {NAMES[t]}", "", "| Namespace | URL | IP | HTTP, web UIs up | HTTP, after restore | Certificate |",
                  "|---|---|---|---|---|---|"]
        else:
            L += [f"### {NAMES[t]}", "", "| Namespace | URL | IP | HTTP | Certificate |", "|---|---|---|---|---|"]
        for e in eps:
            x = [v.strip() for v in e[:5]]
            after = http(x[3], paused_host(t, x[1]))
            cert = x[4] + " " + ("✅" if x[4] in ("cert-ok", "tls-ok") else "❌")
            cols = [x[0], x[1], x[2]] + ([http(b[x[1]], False) if x[1] in b else "–"] if b else []) + [after, cert]
            L.append("| " + " | ".join(cols) + " |")
        L.append("")
    L += ["## Cluster state at test time", ""]
    for t in targets:
        p = R / f"{t}-cluster.txt"
        if p.exists():
            L += [f"### {NAMES[t]}", "", "```text", p.read_text().rstrip(), "```", ""]
    L += ["## Run it again", "", "```bash", "tests/run-all.sh                    # both targets, writes tests/reports/<date>/",
          "TARGETS=stackit tests/run-all.sh    # one target",
          "OFFICIAL=1 tests/run-all.sh         # plus the official Simpl IAA smoke suite on STACKIT", "```", "",
          "Or in Bruno: open the collection **SIMPL**, pick the environment **simpl-local** or **simpl-stackit**, "
          "Runner → Run. `--exclude-tags dataexchange` gives the green core run.", ""]
    (R / "REPORT.md").write_text("\n".join(L))
    (R / "REPORT.html").write_text(to_html(L, f"Simpl-Open test report {R.name}"))
    print(f"wrote {R / 'REPORT.md'} and REPORT.html")


main()
