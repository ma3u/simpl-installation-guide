# Simpl-Open 4.1 on STACKIT (German sovereign cloud)

All four Simpl-Open agents (Common Components, Governance Authority, Data Provider, Consumer) installed and onboarded on **STACKIT Kubernetes Engine (SKE)**, region EU01, on 5 Dec 2026. The same agent manifests as the [local lab](../local-lab/) (Hamburg 4.1 + newest 4.1 patches); only the domain, the certificate issuer and five platform details change. That makes Simpl-Open **multi-cloud**: laptop (kind), OVH (official), STACKIT (this document).

| | |
|---|---|
| **Result** | 111 pods ready, 32 public endpoints with Let's Encrypt certificates, Provider and Consumer onboarded, tier-2 mTLS between all three agents, Bruno collection 30/30 requests and 64/64 tests green |
| **Time** | **53 min** from an empty project to onboarded participants (with three fixes found on the way; about 40 min when repeated), see [Timings](#timings) |
| **Cost** | about €1.55/h while running (3 × g2i.8, 4 load balancers, volumes); the cluster is still up for testing |
| **Logins** | generated with `../local-lab/show-credentials.sh` into `STACKIT-CREDENTIALS.md` (mode 600, git-ignored) |
| **Tests** | Bruno collection `SIMPL` (OpenCollection YAML), environment `simpl-stackit` |

## Contents

1. [Architecture: what runs where](#1-architecture-what-runs-where)
2. [Step by step](#2-step-by-step)
3. [Timings](#timings)
4. [What was deployed](#4-what-was-deployed)
5. [Fixes and findings on STACKIT](#5-fixes-and-findings-on-stackit)
6. [Tests](#6-tests)
7. [Screenshots](#7-screenshots)
8. [Tear-down (after your test)](#8-tear-down-after-your-test)

## 1. Architecture: what runs where

| Simpl needs | STACKIT service used | Set up by |
|---|---|---|
| Kubernetes, amd64 nodes | **SKE** 1.35.9, node pool `simpl`: 3 × **g2i.8** (8 vCPU, 32 GB, Intel), Flatcar, zone eu01-1, no automatic updates, maintenance 01:00–02:00 UTC | `cluster-payload.json` |
| Public DNS | **STACKIT DNS** zone `simplhack.runs.onstackit.cloud` (free subdomain; `runs.onstackit.cloud` is on the Public Suffix List, so the zone has its own Let's Encrypt quota) | `stackit dns zone create` |
| external-dns | **SKE DNS extension** (managed): every Ingress and LoadBalancer host goes into the zone automatically (50 records) | `cluster-payload.json` (`extensions.dns`) |
| LoadBalancer IPs | **Network Load Balancer**, one per `type: LoadBalancer` service: ingress + 3 tier-2 gateways | automatic |
| S3 (EDC, Dagster) | **Object Storage**, buckets `simplhack-provider-edc`, `simplhack-consumer-edc`, `dagster-workflow-bucket`, credentials group `simplhack` | `stackit object-storage …` |
| Block storage | SKE default class `premium-perf1-stackit` (15 volumes) | automatic |
| ReadWriteMany | in-cluster nfs-server-provisioner on block storage (STACKIT File Storage would need SNA setup) | `../local-lab/05-storage.sh` |
| TLS | cert-manager + **Let's Encrypt** (HTTP-01), self-signed issuer for Simpl's `internalIssuer` | `cluster-issuers.yaml` |
| Ingress | ingress-nginx with SSL passthrough (Kafka) | `01-prerequisites.sh` |
| In the cluster (no managed equivalent fits) | OpenBao, Kafka (Strimzi), PostgreSQL (Zalando), Keycloak, Redis, Gitea, EJBCA | the Simpl charts |

## 2. Step by step

Everything is scripted; each step is one command. `env.sh` holds the settings (project id, cluster name, domain, issuer).

| # | Step | Command | Done when |
|---|---|---|---|
| 1 | Log in to the STACKIT CLI (browser login) | `stackit auth login` | "Successfully logged into STACKIT CLI" |
| 2 | Check the project is empty | `stackit ske cluster list`, `server list`, `dns zone list`, … | only the default security group and existing service account |
| 3 | Enable SKE and Object Storage | `stackit ske enable` · `stackit object-storage enable` | "Enabled … for project" |
| 4 | DNS zone (free subdomain) | `stackit dns zone create --name simplhack --dns-name simplhack.runs.onstackit.cloud --description "SIMPL Hackathon …"` | `CREATE_SUCCEEDED` |
| 5 | SKE cluster, labelled `simpl-hackathon=true` | `stackit ske cluster create simplhack --payload @cluster-payload.json` | `STATE_HEALTHY` (9 min) |
| 6 | Object Storage buckets + access key | `stackit object-storage bucket create …` · `credentials-group create` · `credentials create` | 3 buckets, key in a mode-600 file |
| 7 | Prerequisites | `./01-prerequisites.sh` | `https://argocd.simplhack.runs.onstackit.cloud` answers with a Let's Encrypt certificate |
| 8 | Agent manifests for this domain | `./02-render-manifests.sh` | `manifests/` with `domainSuffix: simplhack.runs.onstackit.cloud`, `issuer: letsencrypt` |
| 9 | Common Components | `./03-deploy-common.sh` | `common`, `common-openbao` Healthy (10 min) |
| 10 | Governance Authority (automatic initialisation) | `./04-deploy-authority.sh` | `initialization-authority` job Complete |
| 11 | Data Provider and Consumer, S3 from Object Storage | `KCTX=stackit-simplhack MANIFESTS=../stackit/manifests SKIP_TIER2_DNS=1 S3_ENDPOINT=… S3_ACCESS_KEY=… S3_SECRET_KEY=… ../local-lab/30-deploy-provider.sh` (and `40-deploy-consumer.sh`) | all pods ready except tier-2/EDC (they wait for onboarding) |
| 12 | Gitea token for Dagster (Provider README post-deploy step, automated) | `KCTX=… DOMAIN=… ../local-lab/31-provider-post-deploy.sh` | Dagster code location running |
| 13 | Onboard Provider and Consumer | `KCTX=… DOMAIN=simplhack.runs.onstackit.cloud PWFILE=.demo-user-password ../local-lab/50-onboard.sh all` | `credential consumer: installed` (58 s) |
| 14 | Check all public endpoints | `./check-endpoints.sh` | 30 × `cert-ok`, 2 × `tls-ok` |
| 15 | Bruno tests | `bru run --env simpl-stackit --exclude-tags dataexchange` | 30/30 requests, 64/64 tests |
| 16 | Tag the remaining resources | `stackit server update … --labels simpl-hackathon=true,purpose=simpl-hackathon` (nodes, network) | labels set |

The demo-user password for this install is generated randomly (it must satisfy the `onboarding` realm's password policy: upper and lower case, digit, special character) and stored in `.demo-user-password` (mode 600).

## Timings

All times UTC, 5 Dec 2026.

| Phase | From | To | Duration |
|---|---|---|---|
| DNS zone + SKE cluster (3 nodes ready) | 14:47 | 14:56 | **9 min** |
| Prerequisites incl. Argo CD (three fixes found, see section 5) | 14:56 | 15:13 | 17 min (about 6 min when repeated) |
| Common Components | 15:15 | ~15:25 | **10 min** |
| Governance Authority, Data Provider and Consumer (in parallel) | 15:20 | 15:40 | **20 min** |
| Onboarding of both participants (inside the phase above) | | | **58 s** |
| **Total, empty project → onboarded data space** | 14:47 | 15:40 | **53 min** |

For comparison: the same install on the laptop (amd64 images emulated on Apple Silicon) needed several hours, mostly waiting for JVMs to start.

## 4. What was deployed

**STACKIT resources** (region EU01):

| Resource | Count | Name / tag |
|---|---|---|
| SKE cluster | 1 | `simplhack`, node labels `simpl-hackathon=true`, `purpose=simpl-hackathon` |
| Servers (nodes) | 3 × g2i.8 | labels `simpl-hackathon=true`, `purpose=simpl-hackathon` |
| Servers (load balancer appliances) | 8 × t1.2 | managed by the load balancer service (label `stackit.cloud/managed-by`) |
| Network load balancers + public IPs | 4 | ingress `188.34.68.120`; tier-2 gateways Authority `188.34.112.51`, Provider `188.34.114.192`, Consumer `188.34.112.8` |
| Volumes | 19 (294 GB) | 3 node disks + 16 persistent volumes (CSI labels) |
| Network | 1 | `shoot--…--simplhack`, labels `simpl-hackathon=true` |
| DNS zone | 1 | `simplhack.runs.onstackit.cloud`, description "SIMPL Hackathon …", 50 records |
| Object Storage | 3 buckets + 1 credentials group | `simplhack-provider-edc`, `simplhack-consumer-edc`, `dagster-workflow-bucket`; group `simplhack` |

STACKIT's CLI has no label option for DNS zones and buckets, so they carry the name prefix `simplhack` and the description instead. The load balancers' resources keep STACKIT's management labels (overwriting them could break the load balancer controller).

**In the cluster** (`kubectl --context stackit-simplhack …`):

| Namespace | Pods | What |
|---|---|---|
| `provider` | 45 | IAA (Keycloak, tier-1/tier-2 gateways and proxy, authentication provider, users and roles), EDC + adapter, SD tooling, catalogue, contract, signing/wallet/VC issuer, orchestration platform (Gitea, Dagster, Superset) |
| `authority` | 26 | IAA (Keycloak, gateways, onboarding, identity provider, SAP, users and roles), EJBCA, federated catalogue (xsfc + Neo4j), schema and vocabulary manager, quality scoring |
| `consumer` | 25 | IAA, EDC + adapter, catalogue search, contract consumption, signing/wallet/VC issuer |
| `common` | 15 | OpenBao, Kafka (Strimzi), PostgreSQL (Zalando), Mailpit, Redpanda Console, notification |
| platform | 13 | Argo CD (5), cert-manager (3), ingress-nginx, nfs-server, kube-state-metrics, vault secrets webhook (2) |

22 Argo CD applications, 20 certificates (all Ready), 21 persistent volumes (150 GB requested). Load at rest: about 1.9 CPU and 38 GiB memory of 24 vCPU / 96 GB.

## 5. Fixes and findings on STACKIT

Everything that differed from the laptop, and how it was solved (all fixes are in the scripts):

| # | Finding | Fix |
|---|---|---|
| S1 | SKE (Gardener) protects `kube-system` with deny-by-default NetworkPolicies: kube-state-metrics installed there can't reach the API server and crash-loops. | Install it in its own namespace `kube-state-metrics` and point Common's `kubeStateHost` there (`02-render-manifests.sh`). |
| S2 | After SKE's gardenlet has touched the cert-manager webhook configuration, every Helm 4 upgrade of cert-manager fails with a server-side-apply field conflict ("conflict with gardenlet"). | Install cert-manager once, skip it on re-runs. |
| S3 | SKE 1.35 doesn't serve `MutatingAdmissionPolicy` (it arrives with Kubernetes 1.36/1.37), so the lab's admission policies (e.g. Patroni failsafe) can't be applied. | Apply only where the API exists; none of the lab policies is needed on SKE (native amd64, managed API server). Choose SKE 1.37 to keep them. |
| S4 | OpenBao's init volume is ReadWriteMany without a storage class (finding L10): SKE's default class is RWO. | `11-fix-openbao-init-pvc.sh` recreates it on the in-cluster NFS class. |
| S5 | Dagster's code location crash-loops: `GITEA_ADMIN_TOKEN` must be created in Gitea and written to OpenBao after deployment (Provider README, review D68). | `31-provider-post-deploy.sh` does it through the Gitea API. |
| S6 | The Keycloak realm `onboarding` enforces a password policy (upper, lower, digit, special character); an alphanumeric password makes setting applicant passwords fail. | The generated password follows the policy. |
| S7 | Start order: the federated catalogue (`xsfc-service`) crash-loops until the schema manager is up (7 restarts, then fine). | None needed; worth a readiness dependency upstream. |
| S8 | EJBCA's SuperAdmin password is still in the first pod log on a fresh install (on the laptop it was lost after a restart, L27). | Collected into `STACKIT-CREDENTIALS.md` right after install. |
| S9 | The official data-exchange test flow (PSO collection) doesn't fit 4.1 out of the box: SD_PUBLISHER needs DATA_PROVIDER_PUBLISHER (403 otherwise), the SD body puts `simpl:billingSchema`/`simpl:slaAgreements` outside `simpl:contractClauses` (422), the SD tooling lists no schemas on a fresh install, and the Consumer has no HTTP-push destination template (PSO hard-codes template 3). | Role mapping added to the Bruno flow; publication needs a 4.1 data-offering schema in the Schema Manager first (open). |

## 6. Tests

Bruno collection **SIMPL** (OpenCollection YAML, generated by `tools/generate.py`), environment `simpl-stackit`:

| Folder | Result on STACKIT | Result on the laptop |
|---|---|---|
| 00-Preflight · 01-Tokens · 02-Governance-Authority · 03-Applicant · 04-Trust · 05-Refusals | **30/30 requests, 64/64 tests** (18 s) | 30/30, 64/64 (31 s) |
| 06-Data-exchange (21 requests, in progress) | steps 01–08 pass; publication blocked, see S9 | data services paused |

The workspace also lists the Simpl API specs as **SIMPL 4.1: …** (7 IAA specs from the gateways, 7 data-exchange specs from the running services).

## 7. Screenshots

**Bruno: the SIMPL collection with environment simpl-stackit**

![Bruno SIMPL collection](img/13-bruno-simpl-collection.jpg)

**Argo CD** at `https://argocd.simplhack.runs.onstackit.cloud` (Let's Encrypt)

![Argo CD login](img/01-argocd-login.jpg)

**Onboarding portal** of the Governance Authority, and its Keycloak realm `onboarding` (with self-registration)

![Onboarding portal](img/02-onboarding-portal.jpg)

![Keycloak realm onboarding](img/03-keycloak-onboarding-realm.jpg)

**Keycloak realm `authority`** (identity provider, users and roles, SAP) and **realm `participant`** (Provider and Consumer participant utility)

![Keycloak realm authority](img/04-keycloak-authority-realm.jpg)

![Keycloak realm participant](img/05-keycloak-participant-realm.jpg)

**Gitea** (Provider orchestration platform) and **OpenBao**

![Gitea](img/06-gitea.jpg)

![OpenBao](img/07-openbao.jpg)

## 8. Tear-down (after your test)

Not done yet: the cluster stays up until you have tested it. Then, in this order:

1. `stackit ske cluster delete simplhack` (removes nodes, load balancers, public IPs, node disks and the volumes the cluster created)
2. `stackit object-storage bucket delete …` for the three buckets, `credentials-group delete` for `simplhack`
3. `stackit dns zone delete <zone id>` for `simplhack.runs.onstackit.cloud`
4. Check that the project is empty again (step 2) and Cost & Billing the next day.
