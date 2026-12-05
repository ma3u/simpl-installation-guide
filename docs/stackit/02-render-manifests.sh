#!/usr/bin/env bash
# Renders the four agent manifests of the local lab for STACKIT: same charts, versions and
# values, only the domain and the certificate issuer change. Output: ./manifests/
set -euo pipefail
cd "$(dirname "$0")"; . ./env.sh
mkdir -p manifests
for f in 10-common.yaml 20-authority.yaml 30-provider.yaml 40-consumer.yaml; do
  sed -e "s/simpl\.test/$DOMAIN/g" \
      -e "s/issuer: simpl-ca .*/issuer: $ISSUER/" -e "s/issuer: simpl-ca$/issuer: $ISSUER/" \
      -e "s/# see 09-coredns.yaml/# STACKIT DNS zone (SKE DNS extension)/" \
      -e "s/kube-state-metrics\.kube-system\.svc/kube-state-metrics.kube-state-metrics.svc/" \
      "../local-lab/$f" > "manifests/$f"
done
grep -h -E 'domainSuffix|issuer:' manifests/*.yaml | sort | uniq -c
