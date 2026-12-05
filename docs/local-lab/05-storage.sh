#!/usr/bin/env bash
# StorageClass "nfs" (ReadWriteMany) as in the official prerequisites:
# an in-cluster NFS server (nfs-ganesha) backed by the default RWO class.
# kind nodes ship mount.nfs, so kubelet can mount the exports.
set -euo pipefail
helm --kube-context "${KCTX:-kind-simpl}" repo add nfs-ganesha-server-and-external-provisioner \
  https://kubernetes-sigs.github.io/nfs-ganesha-server-and-external-provisioner/ >/dev/null
helm --kube-context "${KCTX:-kind-simpl}" upgrade --install nfs-server \
  nfs-ganesha-server-and-external-provisioner/nfs-server-provisioner \
  -n nfs-server --create-namespace --wait --timeout 20m \
  --set persistence.enabled=true --set persistence.storageClass="${NFS_BACKING_SC:-standard}" --set persistence.size=10Gi \
  --set storageClass.name=nfs
