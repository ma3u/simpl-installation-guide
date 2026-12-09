#!/usr/bin/env bash
# Installs the cluster prerequisites for a local Simpl-Open deployment on kind.
# Usage: ./01-prerequisites.sh   (expects kubectl context kind-simpl)
set -euo pipefail
cd "$(dirname "$0")"
CTX=kind-simpl
k() { kubectl --context "$CTX" "$@"; }
h() { helm --kube-context "$CTX" "$@"; }

# Behind a TLS-inspecting proxy (e.g. a corporate SASE/Zscaler), put its root CA in
# corporate-ca.pem first. The node then trusts it for image pulls, and the Simpl/Argo CD
# pods get it through the trust bundle (03-trust.yaml).
if [ -f corporate-ca.pem ]; then
  echo "== Corporate CA -> kind node"
  docker cp corporate-ca.pem simpl-control-plane:/usr/local/share/ca-certificates/corporate-ca.crt
  docker exec simpl-control-plane sh -c 'update-ca-certificates >/dev/null 2>&1 && systemctl restart containerd'
fi

echo "== MetalLB (LoadBalancer IPs inside the kind docker network)"
h repo add metallb https://metallb.github.io/metallb >/dev/null
h upgrade --install metallb metallb/metallb -n metallb-system --create-namespace --wait --timeout 20m \
  --set frrk8s.enabled=false               # L2 mode only, no BGP
SUBNET=$(docker network inspect kind -f '{{range .IPAM.Config}}{{.Subnet}} {{end}}' | tr ' ' '\n' | grep -v ':' | head -1)
PREFIX=$(echo "$SUBNET" | cut -d. -f1-3)             # e.g. 192.168.97 (kind network is a /24)
cat <<EOF | k apply -f -
apiVersion: metallb.io/v1beta1
kind: IPAddressPool
metadata: { name: kind-pool, namespace: metallb-system }
spec: { addresses: ["${PREFIX}.200-${PREFIX}.250"] }
---
apiVersion: metallb.io/v1beta1
kind: L2Advertisement
metadata: { name: kind-l2, namespace: metallb-system }
EOF

echo "== ingress-nginx (ingress class 'nginx', first MetalLB IP)"
# ssl-ecdh-curve pins the TLS key-exchange groups, hybrid post-quantum first (security/PQC-ROADMAP.md B5): today's default
# order, written down so a later controller or OpenSSL change can't silently drop X25519MLKEM768.
h repo add ingress-nginx https://kubernetes.github.io/ingress-nginx >/dev/null
h upgrade --install ingress-nginx ingress-nginx/ingress-nginx -n ingress-nginx --create-namespace --wait --timeout 20m \
  --set controller.service.loadBalancerIP="${PREFIX}.200" \
  --set controller.allowSnippetAnnotations=true \
  --set controller.config.annotations-risk-level=Critical \
  --set controller.config.proxy-buffer-size=16k \
  --set-string controller.config.ssl-ecdh-curve=X25519MLKEM768:X25519:prime256v1:secp384r1 \
  --set controller.extraArgs.enable-ssl-passthrough=true   # Kafka external listeners use passthrough ingresses

echo "== cert-manager + trust-manager"
h repo add jetstack https://charts.jetstack.io >/dev/null
h upgrade --install cert-manager jetstack/cert-manager -n cert-manager --create-namespace --wait --timeout 20m --set crds.enabled=true
h upgrade --install trust-manager jetstack/trust-manager -n cert-manager --wait --timeout 20m \
  --set secretTargets.enabled=false --set app.trust.namespace=cert-manager
k apply -f 02-local-ca.yaml
k -n cert-manager wait certificate/simpl-root-ca --for=condition=Ready --timeout=120s
# trust bundle source for a corporate proxy CA (falls back to the local CA when there is none)
CORP=corporate-ca.pem; [ -f "$CORP" ] || { k -n cert-manager get secret simpl-root-ca -o jsonpath='{.data.ca\.crt}' | base64 -d > /tmp/simpl-ca.pem; CORP=/tmp/simpl-ca.pem; }
k -n cert-manager create secret generic corporate-ca --from-file=ca.crt="$CORP" --dry-run=client -o yaml | k apply -f -

echo "== Simpl namespaces + local-CA injection (trust-manager bundle + MutatingAdmissionPolicy)"
k apply -f 04-namespaces.yaml
k apply -f 03-trust.yaml
k apply -f 12-cap-requests.yaml        # lab only: 2 Gi requests -> 256 Mi so 4 agents fit one node
k apply -f 13-relax-probes.yaml         # lab only: slow emulated JVMs get ~10 min before liveness restarts
k apply -f 20-single-node-affinity.yaml   # lab only: OpenBao injector replicas may share the single node
k apply -f 15-memory-tuning.yaml        # lab only: limits/heap for the big JVMs (Kafka, EJBCA, Keycloak, Neo4j)
k apply -f 23-postgres-failsafe.yaml    # lab only: Patroni failsafe mode, so a slow API server doesn't restart Postgres
k apply -f 24-fix-kubectl-job-role.yaml # chart bug: ClusterRole name the Consumer secret-sync hook is bound to
k apply -f 25-openbao-fast-unseal.yaml  # lab only: unseal OpenBao within 5 s of a restart (waits for the unseal-key Secret)
k apply -f 26-ejbca-skip-preconfig.yaml # lab only: skip EJBCA's second boot in its init container once bootstrapped
keycloak-optimized/build.sh             # pre-built Keycloak image (start --optimized) ...
k apply -f 18-keycloak-optimized.yaml   # ... and the policy that switches the IAA Keycloaks to it
if [ "$(uname -m)" = arm64 ]; then     # Apple Silicon: Simpl publishes amd64 images only (Rosetta)
  native/build.sh                       # native arm64 copies of the core back ends (same jar) ...
  k apply -f native/native-images.yaml  # ... and the policy that starts them (~27 % less memory, ~2x faster start)
fi

echo "== RWX storage class 'nfs' (single node: in-cluster NFS server, as in the official guide)"
./05-storage.sh

echo "== metrics-server (Simpl charts create HPAs; without metrics they show Degraded)"
h repo add metrics-server https://kubernetes-sigs.github.io/metrics-server/ >/dev/null
h upgrade --install metrics-server metrics-server/metrics-server -n kube-system --wait --timeout 20m \
  --set 'args={--kubelet-insecure-tls}'   # kind kubelets use self-signed serving certs

echo "== kube-state-metrics"
h repo add prometheus-community https://prometheus-community.github.io/helm-charts >/dev/null
h upgrade --install kube-state-metrics prometheus-community/kube-state-metrics -n kube-system --wait --timeout 20m

echo "== S3 storage (SeaweedFS) for Data Provider and Consumer"
k apply -f 06-s3.yaml

echo "== Argo CD"
h repo add argo https://argoproj.github.io/argo-helm >/dev/null
k create namespace argocd --dry-run=client -o yaml | k apply -f -
k label namespace argocd simpl-trust=enabled --overwrite   # Argo CD also needs the CA bundle (proxy CA)
h upgrade --install argocd argo/argo-cd -n argocd --wait --timeout 20m -f 07-argocd-values.yaml
k apply -f 08-argocd-ingress.yaml

echo "== DNS for *.simpl.test: inside the cluster (CoreDNS), on the Mac (simpl-dns), localhost:443 -> ingress"
sed "s/192\.168\.97\.200/${PREFIX}.200/" 09-coredns.yaml | k apply -f -   # ingress IP of this kind network
k -n kube-system get deploy coredns -o jsonpath='{.spec.template.spec.volumes[0].configMap.items}' | grep -q simpl-hosts || \
  k -n kube-system patch deploy coredns --type json \
    -p '[{"op":"add","path":"/spec/template/spec/volumes/0/configMap/items/-","value":{"key":"simpl-hosts","path":"simpl-hosts"}}]'
docker rm -f simpl-ingress-443 >/dev/null 2>&1 || true
docker run -d --name simpl-ingress-443 --restart unless-stopped --network kind -p 127.0.0.1:443:443 \
  alpine/socat tcp-listen:443,fork,reuseaddr "tcp-connect:${PREFIX}.200:443" >/dev/null
# Answers *.simpl.test with 127.0.0.1 for the Mac (macOS asks it via /etc/resolver/simpl.test, see below)
docker rm -f simpl-dns >/dev/null 2>&1 || true
docker run -d --name simpl-dns --restart unless-stopped -p 127.0.0.1:15353:53/udp -p 127.0.0.1:15353:53/tcp \
  -v "$PWD/dns:/etc/coredns:ro" coredns/coredns:1.12.4 -conf /etc/coredns/Corefile >/dev/null
[ -f /etc/resolver/simpl.test ] || echo "!! once: sudo mkdir -p /etc/resolver && printf 'nameserver 127.0.0.1\\nport 15353\\n' | sudo tee /etc/resolver/simpl.test"
k -n cert-manager get secret simpl-root-ca -o jsonpath='{.data.ca\.crt}' | base64 -d > simpl-root-ca.crt
echo "!! once, to trust the local CA (name-constrained to simpl.test):"
echo "   security add-trusted-cert -r trustRoot -p ssl -k ~/Library/Keychains/login.keychain-db $PWD/simpl-root-ca.crt"

echo "Done. Argo CD: https://argocd.simpl.test  (admin password: kubectl -n argocd get secret argocd-initial-admin-secret -o jsonpath={.data.password} | base64 -d)"
