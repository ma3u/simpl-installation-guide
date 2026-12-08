#!/usr/bin/env bash
# Which key exchange do the lab's TLS connections really use? (CBOM roadmap A3)
# Captures every TLS ServerHello on port 443 in the kind node's network namespace while a command runs, and writes
# one line per client → server → group with a count. Group 4588 = X25519MLKEM768 (hybrid post-quantum), 29 = X25519.
#
#   local-lab/security/cbom-tls-groups.sh <out.tsv> <command ...>
#   local-lab/security/cbom-tls-groups.sh tls-groups.tsv bru run 04-Trust --env simpl-local   # from the Bruno collection
#
# Needs docker with the image nicolaka/netshoot (tshark), kubectl context kind-simpl, kind node simpl-control-plane.
# Reads only handshake metadata, no payload. Exit code is the wrapped command's.
set -uo pipefail
[ $# -ge 2 ] || { echo "usage: $0 <out.tsv> <command ...>" >&2; exit 2; }
OUT=$1; shift
CONTEXT=${CONTEXT:-kind-simpl}; NODE=${NODE:-simpl-control-plane}; NAME=cbom-tshark-$$
TMP=$(mktemp -d); trap 'docker stop "$NAME" >/dev/null 2>&1; rm -rf "$TMP"' EXIT
docker run -d --rm --name "$NAME" --net="container:$NODE" nicolaka/netshoot \
  tshark -l -i any -f 'tcp port 443' -Y 'tls.handshake.type==2' -T fields \
  -e ip.src -e ip.dst -e tls.handshake.extensions_key_share_group >/dev/null || exit 1
sleep 3   # let tshark start
"$@"; rc=$?
sleep 2
docker logs "$NAME" > "$TMP/raw" 2>/dev/null
# names: pod IP → namespace/app, service cluster IP → namespace/service, load-balancer IP → namespace/service (LB)
kubectl --context "$CONTEXT" get pods -A -o jsonpath='{range .items[*]}{.status.podIP}{"\t"}{.metadata.namespace}/{.metadata.labels.app\.kubernetes\.io/name}{.metadata.labels.app}{"\t"}{.metadata.name}{"\n"}{end}' > "$TMP/pods"
docker network inspect kind -f '{{range .Containers}}{{.IPv4Address}}{{"\t"}}{{.Name}}{{"\n"}}{{end}}' > "$TMP/docker" 2>/dev/null
kubectl --context "$CONTEXT" get svc -A -o jsonpath='{range .items[*]}{.metadata.namespace}/{.metadata.name}{"\t"}{.spec.clusterIP}{"\t"}{range .status.loadBalancer.ingress[*]}{.ip}{" "}{end}{"\n"}{end}' > "$TMP/svcs"
python3 - "$OUT" "$TMP" <<'EOF'
import sys, collections, os
out, tmp = sys.argv[1], sys.argv[2]
names = {}
for line in open(os.path.join(tmp, "pods")).read().splitlines():
    f = line.split("\t")
    if len(f) >= 3 and f[0]:
        n = f[1] if not f[1].endswith("/") else f[1] + f[2].rsplit("-", 2)[0]
        names.setdefault(f[0], n)
for line in open(os.path.join(tmp, "svcs")).read().splitlines():
    f = line.split("\t")
    if len(f) >= 2 and f[1] and f[1] != "None": names.setdefault(f[1], f[0])
    if len(f) >= 3:
        for ip in f[2].split(): names[ip] = f[0] + " (LB)"
# host-network pods share the node IP; the pod bridge gateway is traffic from the host (port mappings)
for line in open(os.path.join(tmp, "docker")).read().splitlines():
    f = line.split("\t")
    if len(f) == 2: names[f[0].split("/")[0]] = f"docker/{f[1]}"
names["10.244.0.1"] = "host (via node bridge)"
def name(ip):
    if ip in names: return names[ip]
    if not ip.startswith(("10.", "192.168.", "172.")): return f"external {ip}"
    return ip
G = {"4588": "X25519MLKEM768", "4587": "SecP256r1MLKEM768", "4589": "SecP384r1MLKEM1024",
     "29": "X25519", "23": "secp256r1", "24": "secp384r1", "25": "secp521r1"}
c = collections.Counter()
for line in open(os.path.join(tmp, "raw")).read().splitlines():
    f = line.split("\t")
    if len(f) == 3 and f[2]:   # ServerHello: source is the server, destination the client
        server, client = f[0], f[1]
        c[(name(client), name(server), G.get(f[2], "group " + f[2]))] += 1
# -i any sees a pod's connection to the outside twice: from the pod and again after NAT from the node address. Drop the
# node's rows to external servers that pods also reached.
podsrv = {k[1] for k in c if not k[0].startswith("docker/")}
for k in [k for k in c if k[0].startswith("docker/") and k[1].startswith("external ") and k[1] in podsrv]: del c[k]
with open(out, "w") as o:
    o.write("client\tserver\tgroup\thandshakes\n")
    for (cl, sv, g), n in sorted(c.items()): o.write(f"{cl}\t{sv}\t{g}\t{n}\n")
tot = sum(c.values()); hyb = sum(n for k, n in c.items() if "MLKEM" in k[2])
t2 = [(k, n) for k, n in c.items() if "tier2-gateway" in k[1] or "tier-2-gateway" in k[1]]
t2h = sum(n for k, n in t2 if "MLKEM" in k[2]); t2t = sum(n for k, n in t2)
print(f"{out}: {tot} TLS handshakes, {hyb} hybrid ML-KEM; tier-2 mTLS {t2h} of {t2t} hybrid", file=sys.stderr)
EOF
exit $rc
