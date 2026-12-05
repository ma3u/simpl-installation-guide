"""Summarise a Cucumber JSON report (official IAA suite) as Markdown."""
import json, sys, collections
path, tags = sys.argv[1], (sys.argv[2] if len(sys.argv) > 2 else "")
try:
    features = json.load(open(path))
except Exception as e:
    print(f"No Cucumber report ({e})"); sys.exit(1)
rows, count = [], collections.Counter()
for f in features:
    for sc in f.get("elements", []):
        if sc.get("type") == "background":
            continue
        steps = sc.get("before", []) + sc.get("steps", []) + sc.get("after", [])
        status, fail = "passed", ""
        for st in steps:
            r = st.get("result", {}); s = r.get("status")
            if s in ("failed", "undefined", "pending", "ambiguous"):
                status = s
                msg = (r.get("error_message") or "").strip().splitlines()
                fail = (st.get("keyword", "") + st.get("name", "")).strip() + " → " + (msg[0][:220] if msg else s)
                break
            if s == "skipped" and status == "passed":
                status = "skipped"
        count[status] += 1
        rows.append((f.get("uri", "").split("features/")[-1].split("smoke/")[-1], sc.get("name"), status, fail))
total = sum(count.values())
print(f"# Official IAA suite on STACKIT\n\nTags: `{tags}`\n")
print(f"**{count['passed']}/{total} scenarios passed**" + "".join(f", {v} {k}" for k, v in count.items() if k != "passed") + "\n")
print("| Feature | Scenario | Result | First failing step |\n|---|---|---|---|")
for u, n, s, fl in sorted(rows, key=lambda r: (r[2] == "passed", r[0])):
    print(f"| {u} | {n} | {s} | {fl.replace('|', '/')} |")
