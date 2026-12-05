#!/usr/bin/env bash
# Platform prerequisites on a STACKIT SKE cluster, the STACKIT counterpart of
# ../local-lab/01-prerequisites.sh. Compared with the laptop lab there is no MetalLB
# (SKE creates a Network Load Balancer per LoadBalancer service), no local CA (Let's Encrypt),
# no CoreDNS override (the SKE DNS extension publishes every Ingress/Service host in the zone)
# and no emulation workarounds (the g2i nodes are amd64).
set -euo pipefail
cd "$(dirname "$0")"; . ./env.sh
L=../local-lab
k() { kubectl --context "$KCTX" "$@"; }
h() { helm --kube-context "$KCTX" "$@"; }

echo "== kubeconfig for $CLUSTER (context $KCTX)"
stackit ske kubeconfig create "$CLUSTER" --project-id "$STACKIT_PROJECT_ID" -y --expiration 12h --filepath "$KCFG" >/dev/null
KUBECONFIG="$KCFG" kubectl config rename-context "$(KUBECONFIG="$KCFG" kubectl config current-context)" "$KCTX" >/dev/null 2>&1 || true
k get nodes -o wide

echo "== ingress-nginx (one STACKIT Network Load Balancer, SSL passthrough for the Kafka listeners)"
h repo add ingress-nginx https://kubernetes.github.io/ingress-nginx >/dev/null
h upgrade --install ingress-nginx ingress-nginx/ingress-nginx -n ingress-nginx --create-namespace --wait --timeout 20m \
  --set controller.allowSnippetAnnotations=true \
  --set controller.config.annotations-risk-level=Critical \
  --set controller.config.proxy-buffer-size=16k \
  --set controller.extraArgs.enable-ssl-passthrough=true \
  --set controller.service.externalTrafficPolicy=Local

echo "== cert-manager + Let's Encrypt + self-signed issuer"
h repo add jetstack https://charts.jetstack.io >/dev/null
# Install once only: SKE's gardenlet then owns fields of the cert-manager webhook configuration,
# and Helm 4's server-side apply refuses any later upgrade with a field-manager conflict.
h status cert-manager -n cert-manager >/dev/null 2>&1 || \
  h upgrade --install cert-manager jetstack/cert-manager -n cert-manager --create-namespace --wait --timeout 20m --set crds.enabled=true
k apply -f cluster-issuers.yaml

echo "== storage class 'nfs' (ReadWriteMany) on the SKE default block storage"
KCTX="$KCTX" NFS_BACKING_SC="$NFS_BACKING_SC" "$L/05-storage.sh"

echo "== kube-state-metrics (Common needs kubeStateHost); metrics-server is part of SKE"
# Not in kube-system: SKE (Gardener) protects kube-system with deny-by-default network policies,
# so kube-state-metrics there can't reach the API server and crash-loops.
h repo add prometheus-community https://prometheus-community.github.io/helm-charts >/dev/null
h upgrade --install kube-state-metrics prometheus-community/kube-state-metrics -n kube-state-metrics --create-namespace --wait --timeout 10m

echo "== Simpl namespaces and the two chart fixes that apply on any cluster"
k apply -f "$L/04-namespaces.yaml"
# Patroni failsafe needs MutatingAdmissionPolicy (Kubernetes >= 1.36); SKE 1.35 doesn't serve it.
if k api-resources --api-group=admissionregistration.k8s.io | grep -q mutatingadmissionpolicies; then
  k apply -f "$L/23-postgres-failsafe.yaml"
else
  echo "   (no MutatingAdmissionPolicy on this Kubernetes version: Patroni failsafe skipped; the managed API server makes it less needed)"
fi
k apply -f "$L/24-fix-kubectl-job-role.yaml"   # Consumer chart binds a ClusterRole name it never creates

echo "== Argo CD at https://argocd.$DOMAIN"
h repo add argo https://argoproj.github.io/argo-helm >/dev/null
k create namespace argocd --dry-run=client -o yaml | k apply -f -
h upgrade --install argocd argo/argo-cd -n argocd --wait --timeout 20m -f "$L/07-argocd-values.yaml" --set global.domain="argocd.$DOMAIN"
sed -e "s/simpl-ca/$ISSUER/" -e "s/argocd\.simpl\.test/argocd.$DOMAIN/g" "$L/08-argocd-ingress.yaml" | k apply -f -

echo "Done. Argo CD: https://argocd.$DOMAIN (admin password: kubectl --context $KCTX -n argocd get secret argocd-initial-admin-secret -o jsonpath={.data.password} | base64 -d)"
