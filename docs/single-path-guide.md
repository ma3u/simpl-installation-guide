# Simpl-Open 4.1: One path from zero to a working data space

This guide installs **Common Components, Governance Authority, Data Provider and Consumer**, and onboards both participants, on **one local Kubernetes cluster** (kind). Every step says what to run and how to check that it worked. It was written while actually doing the install on 30 Nov 2026. The configuration files are in [`docs/local-lab/`](local-lab/).

> Want a cloud cluster instead of a laptop? Steps 4 onwards are the same. Only steps 2–3 change; see the official [prerequisites](../Prerequisites.md) for OVH and other clouds.

| | |
|---|---|
| **Versions** | Common Components 4.1.1 · Governance Authority 4.1.3 · Data Provider 4.1.4 · Consumer 4.1.4 (IAA 1.9.25) |
| **Platform tested** | macOS on Apple Silicon, OrbStack 2.2, kind 0.33 (Kubernetes 1.37), Helm 4.3, kubectl 1.37, Argo CD 3.6 |
| **Laptop resources** | 10 CPU and about 16 GB RAM reserved for Docker. The Simpl images are amd64-only and run emulated on Apple Silicon, so stop other heavy containers first. |
| **Time** | About 1 hour of your own work. The wait depends on your bandwidth, because about 10–15 GB of images get downloaded. |
| **What's different from the official guide** | No public domain, no Let's Encrypt, no OVH: a local CA, `*.127.0.0.1.nip.io` names, MetalLB and in-cluster NFS and S3. Each workaround is marked with 🔧. |

---

## Contents

1. [Plan your names](#1-plan-your-names)
2. [Install the tools](#2-install-the-tools)
3. [Create the cluster](#3-create-the-cluster)
4. [Install the platform prerequisites](#4-install-the-platform-prerequisites)
5. [Open Argo CD](#5-open-argo-cd)
6. [Deploy Common Components](#6-deploy-common-components)
7. [Deploy the Governance Authority](#7-deploy-the-governance-authority)
8. [Deploy the Data Provider](#8-deploy-the-data-provider)
9. [Deploy the Consumer](#9-deploy-the-consumer)
10. [Onboard Provider and Consumer](#10-onboard-provider-and-consumer)
11. [Troubleshooting](#11-troubleshooting)
12. [Pause, resume, delete](#12-pause-resume-delete)

---

## 1. Plan your names

Decide these values once. All later files use them.

| Setting | Value in this guide | Rule |
|---|---|---|
| Common namespace / `namespaceTag` | `common` | **No hyphen (`-`)** in any agent namespace |
| Governance Authority namespace | `authority` | Must be listed in Common's `agentList` *before* Common is deployed |
| Data Provider namespace | `provider` | Same |
| Consumer namespace | `consumer` | Same |
| `domainSuffix` | `127.0.0.1.nip.io` | 🔧 Resolves to 127.0.0.1 on your laptop. Inside the cluster, CoreDNS redirects it to the ingress. |
| Public certificate issuer (`issuer`) | `simpl-ca` | 🔧 A local CA instead of Let's Encrypt |
| Internal issuer (`internalIssuer`) | `selfsigned` | Self-signed ClusterIssuer |
| OpenBao role / KV engine | `simpl` / `simpl` | Any name. The Common chart creates them. |
| Argo CD namespace / project | `argocd` / `default` | |
| S3 endpoint / buckets | `http://s3.s3.svc.cluster.local:8333` · `provider-edc`, `consumer-edc`, `dagster-workflow-bucket` | 🔧 SeaweedFS in the cluster |

The resulting URLs follow the pattern `https://<service>.<namespace>.127.0.0.1.nip.io`, for example `https://secrets.common.127.0.0.1.nip.io` for OpenBao.

## 2. Install the tools

| Tool | Used for | Install (macOS) |
|---|---|---|
| [Docker runtime: OrbStack](https://orbstack.dev) or [Docker Desktop](https://www.docker.com/products/docker-desktop/) | Runs the kind node | `brew install orbstack` |
| [kind](https://kind.sigs.k8s.io) ≥ 0.33 | Local Kubernetes cluster | `brew install kind` |
| [kubectl](https://kubernetes.io/docs/tasks/tools/) ≥ 1.33 | Talk to the cluster | `brew install kubectl` |
| [Helm](https://helm.sh/docs/intro/install/) 3.14+ or 4.x | Install the prerequisites | `brew install helm` |
| [Argo CD CLI](https://argo-cd.readthedocs.io/en/stable/cli_installation/) (optional) | Sync apps from the terminal | `brew install argocd` |
| [jq](https://jqlang.github.io/jq/) | Read JSON output | `brew install jq` |
| [Git](https://git-scm.com) | Clone the configuration | `brew install git` |
| A browser | Argo CD, OpenBao and Simpl UIs | — |

Check them:

```bash
kind version && kubectl version --client && helm version --short && docker info --format '{{.NCPU}} CPU, {{.MemTotal}} bytes'
```

🔧 **Behind a TLS-inspecting company proxy** (Zscaler, SASE, …): export the proxy's root CA as `docs/local-lab/corporate-ca.pem`. Get it from your IT department or your keychain. Without it, Argo CD can't download some charts (`x509: certificate signed by unknown authority`).

## 3. Create the cluster

```bash
cd docs/local-lab
kind create cluster --config kind-simpl.yaml
```

[`kind-simpl.yaml`](local-lab/kind-simpl.yaml) creates one node with room for 250 pods and turns off leader election. That avoids constant controller restarts on a busy laptop.

**Done when** the node is Ready:

```bash
kubectl --context kind-simpl get nodes
```

## 4. Install the platform prerequisites

One script installs everything the official prerequisites ask for, adapted for a laptop:

```bash
./01-prerequisites.sh
```

| What | Why | File |
|---|---|---|
| MetalLB (L2) | LoadBalancer IPs for ingress and the tier-2 gateways | script |
| ingress-nginx | The Simpl charts hard-code `ingressClassName: nginx` | script |
| cert-manager + 🔧 local CA (`simpl-ca`, `selfsigned`) | TLS for every ingress | [02-local-ca.yaml](local-lab/02-local-ca.yaml) |
| 🔧 trust-manager + MutatingAdmissionPolicy | Puts the local CA (and a proxy CA) into **every pod** of the Simpl namespaces. The Simpl charts have no setting for this. | [03-trust.yaml](local-lab/03-trust.yaml) |
| Simpl namespaces | Created up front with the label `simpl-trust=enabled` | [04-namespaces.yaml](local-lab/04-namespaces.yaml) |
| nfs-server-provisioner | StorageClass `nfs` for ReadWriteMany volumes | [05-storage.sh](local-lab/05-storage.sh) |
| kube-state-metrics | Referenced by Common's `kubeStateHost` | script |
| 🔧 SeaweedFS (S3) + buckets | S3 storage for Provider and Consumer. MinIO no longer publishes images. | [06-s3.yaml](local-lab/06-s3.yaml) |
| Argo CD 3.6 | Deploys all Simpl agents (app-of-apps) | [07-argocd-values.yaml](local-lab/07-argocd-values.yaml) |
| 🔧 CoreDNS override + `simpl-ingress-443` proxy | `*.127.0.0.1.nip.io` works in the browser *and* inside the cluster | [09-coredns.yaml](local-lab/09-coredns.yaml) |

**Done when** every pod is Running or Completed, and the bundle holds about 150 CAs:

```bash
kubectl --context kind-simpl get pods -A | grep -vE 'Running|Completed'
```

```bash
kubectl --context kind-simpl -n common get cm simpl-trust -o jsonpath='{.data.ca-bundle\.crt}' | grep -c BEGIN
```

## 5. Open Argo CD

Open **https://argocd.127.0.0.1.nip.io**. Your browser will warn about the local CA; accept it, or import `docs/local-lab/simpl-root-ca.crt` (written by the prerequisites script) into your keychain. Log in as `admin` with:

```bash
kubectl --context kind-simpl -n argocd get secret argocd-initial-admin-secret -o jsonpath='{.data.password}' | base64 -d; echo
```

![Argo CD login](images/argocd-login.png)

## 6. Deploy Common Components

Common Components provides OpenBao (secrets), Kafka (Strimzi), PostgreSQL (Zalando operator), Mailpit (mock SMTP), Redpanda Console (Kafka UI) and the notification service. Every agent needs it.

1. Check [`10-common.yaml`](local-lab/10-common.yaml). The settings that matter for a laptop are `resourcePreset: low`, all `ha: false`, and `monitoring.enabled: false` (ELK would need about 6 GB more).
2. Create the app. This is the same as Argo CD → **+ NEW APP** → **EDIT AS YAML** → paste → **CREATE**:
   ```bash
   kubectl --context kind-simpl apply -f 10-common.yaml
   ```
3. Start the first sync. This is the same as clicking **SYNC → SYNCHRONIZE**. The deployer app has no automatic sync, so **repeat this after every change to the values**:
   ```bash
   kubectl --context kind-simpl -n argocd patch application common-deployer --type merge -p '{"operation":{"sync":{}}}'
   ```
4. 🔧 **Fix the OpenBao init volume.** The `openbao-init` chart asks for a *ReadWriteMany* volume without a storage class. If your default class can't do RWX (kind, OVH Cinder), it stays `Pending` and OpenBao never initialises. As soon as the claim appears, recreate it on the `nfs` class:
   ```bash
   ./11-fix-openbao-init-pvc.sh common
   ```

![Argo CD applications while Common Components syncs](images/argocd-apps.png)

**Done when** the apps `common`, `common-openbao` and `common-vswh` are *Synced / Healthy*. Allow 30 minutes or more.

<!-- remaining sections are filled in as the install is verified -->
