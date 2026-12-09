// Used by load/run-load.sh inside each load pod.
//   node load-acc.js run     reads /tmp/r.json (Bruno JSON report), adds every request to /tmp/acc.json,
//                            prints the run summary (requests=, tests=, http_ms_total=, failed=[...])
//   node load-acc.js final   prints one REQSTATS line: per request count, failures, sum, max, latency histogram
const fs = require("fs");
const ACC = "/tmp/acc.json";
// histogram bucket upper bounds in ms (last bucket: everything above)
const B = [5, 10, 20, 30, 50, 75, 100, 150, 200, 300, 500, 750, 1000, 1500, 2000, 3000, 5000, 10000, 30000];
const acc = fs.existsSync(ACC) ? JSON.parse(fs.readFileSync(ACC, "utf8")) : {};

if (process.argv[2] === "final") {
  console.log("REQSTATS " + JSON.stringify({ b: B, r: acc }));
  process.exit(0);
}

const j = JSON.parse(fs.readFileSync("/tmp/r.json", "utf8"));
const it = Array.isArray(j) ? j[0] : j;
const s = it.summary || {};
const r = it.results || [];
const bad = [];
let total = 0;
for (const x of r) {
  const name = ((x.test && x.test.filename) || "?").replace(/\.yml$/, "");
  const ms = (x.response && x.response.responseTime) || 0;
  const status = (x.response && x.response.status) || 0;
  const failedTests = (x.testResults || []).filter(t => t.status !== "pass");
  for (const t of failedTests) bad.push(name + ": " + t.description);
  total += ms;
  const a = acc[name] || (acc[name] = { n: 0, fail: 0, sum: 0, max: 0, h: new Array(B.length + 1).fill(0), st: {} });
  a.n++; a.sum += ms; a.max = Math.max(a.max, ms);
  if (failedTests.length || x.error) a.fail++;
  a.st[status] = (a.st[status] || 0) + 1;
  let i = B.findIndex(u => ms <= u); if (i < 0) i = B.length; a.h[i]++;
}
fs.writeFileSync(ACC, JSON.stringify(acc));
console.log("requests=" + (s.passedRequests ?? "?") + "/" + (s.totalRequests ?? "?")
  + " tests=" + (s.passedTests ?? "?") + "/" + (s.totalTests ?? "?")
  + " http_ms_total=" + total + (bad.length ? " failed=[" + bad.slice(0, 3).join(" | ") + "]" : ""));
if (process.env.FIRST === "1") for (const x of bad) console.error("FAILED " + x);
