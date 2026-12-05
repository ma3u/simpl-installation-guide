# Simpl-Open 4.1: One path from zero to a working data space

This guide installs **Common Components, Governance Authority, Data Provider and Consumer**, and onboards both participants, on **one local Kubernetes cluster** (kind). Every step says what to run and how to check that it worked. It was written while actually doing the install on 30 Nov 2026. The configuration files are in [`../local-lab/`](local-lab/).

> Want a cloud cluster instead of a laptop? Steps 4 onwards are the same. Only steps 2–3 change; see [STACKIT-PLAN.md](multi-cloud-stackit.md) for STACKIT, or the official prerequisites for OVH.

| | |
|---|---|
| **Versions** | Common Components 4.1.1 · Governance Authority 4.1.3 · Data Provider 4.1.4 · Consumer 4.1.4 (IAA 1.9.25) |
| **Platform tested** | macOS on Apple Silicon, OrbStack 2.2, kind 0.33 (Kubernetes 1.37), Helm 4.3, kubectl 1.37, Argo CD 3.6 |
| **Laptop resources** | 10 CPU and **about 26 GB RAM** for the Docker VM (a 32 GB Mac). With less, run Common + Authority + one participant, or pause the data-exchange services after deploying (step 12). The Simpl images are amd64-only and run emulated on Apple Silicon, so stop other heavy containers first. |
| **Time** | About 1 hour of your own work. The wait depends on your bandwidth, because about 10–15 GB of images get downloaded. |
| **What's different from the official guide** | No public domain, no Let's Encrypt, no OVH: a private domain `simpl.test` with its own DNS, a name-constrained local CA that the browser trusts, MetalLB and in-cluster NFS and S3. Each workaround is marked with 🔧. |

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
11. [Check that it all works](#11-check-that-it-all-works)
12. [When something breaks](#12-when-something-breaks)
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
| `domainSuffix` | `simpl.test` | 🔧 Private domain (`.test` is reserved, never public). On the Mac a small DNS container answers it with 127.0.0.1; inside the cluster CoreDNS sends it to the ingress, and the tier-2 names to their own gateway IPs. No router DNS-rebind problems, unlike nip.io. |
| Public certificate issuer (`issuer`) | `simpl-ca` | 🔧 A local CA instead of Let's Encrypt |
| Internal issuer (`internalIssuer`) | `selfsigned` | Self-signed ClusterIssuer |
| OpenBao role / KV engine | `simpl` / `simpl` | Any name. The Common chart creates them. |
| Argo CD namespace / project | `argocd` / `default` | |
| S3 endpoint / buckets | `http://s3.s3.svc.cluster.local:8333` · `provider-edc`, `consumer-edc`, `dagster-workflow-bucket` | 🔧 SeaweedFS in the cluster |

The resulting URLs follow the pattern `https://<service>.<namespace>.simpl.test`, for example `https://secrets.common.simpl.test` for OpenBao.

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

🔧 **Behind a TLS-inspecting company proxy** (Zscaler, SASE, …): export the proxy's root CA as `local-lab/corporate-ca.pem`. Get it from your IT department or your keychain. Without it, Argo CD can't download some charts (`x509: certificate signed by unknown authority`).

## 3. Create the cluster

```bash
cd local-lab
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
| 🔧 CoreDNS override, `simpl-dns` (host DNS) + `simpl-ingress-443` proxy | `*.simpl.test` works in the browser *and* inside the cluster | [09-coredns.yaml](local-lab/09-coredns.yaml), [dns/Corefile](local-lab/dns/Corefile) |

**Done when** every pod is Running or Completed, and the bundle holds about 150 CAs:

```bash
kubectl --context kind-simpl get pods -A | grep -vE 'Running|Completed'
```

```bash
kubectl --context kind-simpl -n common get cm simpl-trust -o jsonpath='{.data.ca-bundle\.crt}' | grep -c BEGIN
```

## 5. Open Argo CD

Two one-time steps on the Mac (the script prints them too): let macOS ask the lab DNS for `simpl.test`, and trust the local CA. The CA is **name-constrained to `simpl.test`**, so trusting it can't affect any other site.

```bash
sudo mkdir -p /etc/resolver && printf 'nameserver 127.0.0.1\nport 15353\n' | sudo tee /etc/resolver/simpl.test
```

```bash
security add-trusted-cert -r trustRoot -p ssl -k ~/Library/Keychains/login.keychain-db local-lab/simpl-root-ca.crt
```

Quit and reopen the browser (Firefox: set `security.enterprise_roots.enabled` to `true`). Then open **https://argocd.simpl.test** and log in as `admin` with:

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

## 7. Deploy the Governance Authority

[`20-authority.yaml`](local-lab/20-authority.yaml) creates the `authority-deployer` app. 🔧 It turns on **automatic initialisation** (`authority_iaa.extraValues.development.enableAutomaticInitialization: true`), which replaces the six manual HTTP calls of the IAA user manual, and turns off eIDAS and monitoring. It also pins the newest 4.1 patches of the IAA chart (see [VERSIONS.md](versions.md)).

```bash
kubectl --context kind-simpl apply -f 20-authority.yaml
```

```bash
kubectl --context kind-simpl -n argocd patch application authority-deployer --type merge -p '{"operation":{"sync":{}}}'
```

**Done when** all pods in `authority` are ready (allow 20–30 minutes) and `e.j` can log in at https://authority.fe.authority.simpl.test/identity-provider. The demo users have no documented password: set one with `kcadm.sh` in `keycloak-0` (see [LOCAL-ACCESS.md](local-lab/ACCESS.md)).

## 8. Deploy the Data Provider

[`30-deploy-provider.sh`](local-lab/30-deploy-provider.sh) fills the two secrets the Provider needs *before* its first sync (the Kafka password from OpenBao and a Gitea admin password), applies [`30-provider.yaml`](local-lab/30-provider.yaml) and starts the sync.

```bash
./30-deploy-provider.sh
```

**Done when** all Provider pods are ready except `tier2-gateway`, `tier2-proxy` and `simpl-edc`: they wait for the credential from onboarding (step 10). Then map the tier-2 name in the cluster DNS:

```bash
./14-tier2-dns.sh
```

## 9. Deploy the Consumer

[`40-deploy-consumer.sh`](local-lab/40-deploy-consumer.sh) applies [`40-consumer.yaml`](local-lab/40-consumer.yaml), starts the sync, writes the S3 settings for the EDC connector into OpenBao and maps the Consumer's tier-2 name.

```bash
./40-deploy-consumer.sh
```

**Done when** all Consumer pods are ready except the tier-2 and EDC pods, as for the Provider. If pods stay *Pending* with "Insufficient cpu" or the node runs out of memory, see step 12.

## 10. Onboard Provider and Consumer

A fresh Authority has **no onboarding templates**, so no participant can apply until someone creates them. [`50-onboard.sh`](local-lab/50-onboard.sh) does the whole flow through the same tier-1 APIs the web UIs use, and can be re-run safely:

| Step | Who (role) | What |
|---|---|---|
| `templates` | `e.j` (T2IAA_M) | one template per participant type, with identity attributes and a PDF document |
| `request <p>` | applicant (APPLICANT, realm `onboarding`) | registers, creates the request, uploads the PDF, submits |
| `approve <p>` | `m.t` (NOTARY) | approves; the participant is created |
| `credential <p>` | `a.w` (ONBOARDER_M) + applicant | keypair + CSR at the participant, CSR to the Authority, credential issued and installed |
| `demousers` (optional) | Keycloak admin | gives all 40 demo users of the three agents (`t.w`, `provider.user`, `m.b`, `ga.manager`, …) the demo password, so the data-exchange tests can log in |

```bash
./50-onboard.sh all
```

**Done when** the script ends with `credential consumer: installed` and the `tier2-gateway` and `tier2-proxy` pods of both participants become ready.

## 11. Check that it all works

```bash
./check-endpoints.sh
```

It checks DNS, trusted TLS, HTTP and ready pods for every endpoint, and the tier-2 gateways from inside the cluster. Then the end-to-end trust test: as `a.w` on `https://participant.fe.provider.simpl.test/participant-utility`, the **Echo** page must say *CONNECTED*. The API calls (echo, ping Provider ↔ Consumer) and the official data-exchange test flows are in [tests/README.md](testing.md). `tests/run-all.sh` runs the whole Bruno collection plus the endpoint check and writes a report; the latest is [tests/reports/2026-12-05/REPORT.md](tests/reports/2026-12-05/REPORT.md).

## 12. When something breaks

| Symptom | Cause | Fix |
|---|---|---|
| Pods *Pending*: "Insufficient cpu" / "Insufficient memory" | the charts request far more than they use | [`12-cap-requests.yaml`](local-lab/12-cap-requests.yaml) caps requests; recreate the pending pods |
| Node killed (`OOMKilled`), many pods restart at once | all four agents need more than 26 GiB | `./22-pause-data-services.sh pause` (keeps IAA, pauses EDC/contract/catalogue), `resume` later |
| Pod starts without its secrets (`vault:` placeholders in env) | the secrets webhook was down when the pod was created | [`17-fix-missed-vault-injection.sh`](local-lab/17-fix-missed-vault-injection.sh) |
| Back end crash-loops: "Could not acquire change log lock" | a pod was killed during its Liquibase migration | [`19-release-liquibase-locks.sh`](local-lab/19-release-liquibase-locks.sh) |
| Back end crash-loops: "column … already exists" | half-applied migration | [`21-reset-service-db.sh`](local-lab/21-reset-service-db.sh) (backs up first) |
| Many back ends fail at the same second: "terminating connection due to administrator command" | Patroni restarted Postgres because the API server was slow | [`23-postgres-failsafe.yaml`](local-lab/23-postgres-failsafe.yaml) (already applied in step 4) |
| A sync hangs on a hook job | Consumer: wrongly named ClusterRole; Authority: `import-ttl-job` waits for the paused catalogue | [`24-fix-kubectl-job-role.yaml`](local-lab/24-fix-kubectl-job-role.yaml); start `xsfc-service` + schema manager until the hook passes |

All findings with evidence: [FINDINGS.md](installation-findings.md). All workarounds with measurements: [OPTIMIZATIONS.md](performance-tuning.md).
