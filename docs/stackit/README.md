# Simpl-Open 4.1 on STACKIT (German sovereign cloud)

All four Simpl-Open agents (Common Components, Governance Authority, Data Provider, Consumer) installed and onboarded on **STACKIT Kubernetes Engine (SKE)**, project *ZScaler*, region EU01, on 5 Dec 2026. The same agent manifests as the [local lab](../local-lab/) (Hamburg 4.1 + newest 4.1 patches); only the domain, the certificate issuer and five platform details change. That makes Simpl-Open **multi-cloud**: laptop (kind), OVH (official), STACKIT (this document).

| | |
|---|---|
| **Result** | 111 pods ready, 32 public endpoints with Let's Encrypt certificates, Provider and Consumer onboarded, tier-2 mTLS between all three agents, Bruno collection 30/30 requests and 64/64 tests green |
| **Time** | **53 min** from an empty project to onboarded participants (with three fixes found on the way; about 40 min when repeated), see [Timings](#timings) |
| **Cost** | about €1.55/h while running (3 × g2i.8, 4 load balancers, volumes). **Torn down on 5 Dec 2026**, rebuilt on 9 Dec 2026 (53 min from an empty project to the last green test, [report](../tests/reports/2026-12-09-stackit/REPORT.md)) and **torn down again the same day** ([§8](#8-tear-down-after-your-test)); rebuild with the scripts below |
| **Endpoints and logins** | [ACCESS.md](ACCESS.md) (URLs and which user); passwords were kept only in `STACKIT-CREDENTIALS.md` (mode 600, never in git), deleted with the teardown on 5 Dec 2026; a rebuild writes a new one (ACCESS.md) |
| **Tests** | Bruno collection `SIMPL` (`~/Documents/bruno/SIMPL`), environment `simpl-stackit`. **Test report 5 Dec (local + STACKIT): [REPORT.md](../tests/reports/2026-12-05/REPORT.md)** ([HTML](../tests/reports/2026-12-05/REPORT.html)) |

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
| 10a | Lock down quality scoring: remove its public Ingress (finding S10); run again after a Sync of the `authority` app | `./05-lockdown-quality-scoring.sh` | `quality-scoring-service.authority.<domain>` no longer resolves; `https://authority.be.authority.<domain>/qss/qualityscoring/validate` answers 401 without a token |
| 11 | Data Provider and Consumer, S3 from Object Storage | `KCTX=stackit-simplhack MANIFESTS=../stackit/manifests SKIP_TIER2_DNS=1 S3_ENDPOINT=… S3_ACCESS_KEY=… S3_SECRET_KEY=… ../local-lab/30-deploy-provider.sh` (and `40-deploy-consumer.sh`) | all pods ready except tier-2/EDC (they wait for onboarding) |
| 11a | Login redirect of the SD wizard and catalogue UIs (finding L47; the deploy scripts call it, run again after a Sync of `*-gaia-x-edc`) | `KCTX=… ../local-lab/34-ui-allowed-domains.sh provider consumer` | `redirect_uri=https://sd-ui.provider.<domain>/` instead of `https://localhost/` |
| 12 | Gitea token for Dagster (Provider README post-deploy step, automated) | `KCTX=… DOMAIN=… ../local-lab/31-provider-post-deploy.sh` | Dagster code location running |
| 13 | Onboard Provider and Consumer | `KCTX=… DOMAIN=simplhack.runs.onstackit.cloud PWFILE=.demo-user-password ../local-lab/50-onboard.sh all` | `credential consumer: installed` (58 s) |
| 14 | Check all public endpoints | `./check-endpoints.sh` | 30 × `cert-ok`, 2 × `tls-ok` |
| 15 | Bruno tests and endpoint check, both targets, with report | `tests/run-all.sh` (or `bru run --env simpl-stackit --exclude-tags dataexchange`) | core 30/30 requests, 64/64 tests; [report](../tests/reports/2026-12-05/REPORT.md) |
| 16 | Tag the remaining resources | `stackit server update … --labels simpl-hackathon=true,purpose=simpl-hackathon` (nodes, network) | labels set |

The demo-user password for this install is generated randomly (it must satisfy the `onboarding` realm's password policy: upper and lower case, digit, special character) and stored in `.demo-user-password` (mode 600). Don't use `#` as the special character: Bruno reads the password from its `.env`, where an unquoted `#` starts a comment, so every Bruno login fails with 401 while the scripts work (seen on the rebuild of 9 Dec 2026). `-` is safe.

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

**STACKIT resources** (all in project ZScaler, EU01):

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

Everything that differed from the laptop, and how it was solved (all fixes are in the scripts). Which issue tracks each finding: [Simpl-Open 4.1 issues and changes](../simpl-4.1-issues.md#3-stackit-findings).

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
| S9 | The official data-exchange test flow (PSO collection) doesn't fit 4.1 out of the box: SD_PUBLISHER needs DATA_PROVIDER_PUBLISHER (403), the Schema Manager is empty (no schema in the SD tooling), 4.1 wants billing/SLA/licence inside `simpl:contractClauses` and an integer `schema:version`, the VC issuer only has placeholder credentials (500 when signing, L51), the catalogue ontology refuses every hashed licence (422, L52), and the Consumer has no HTTP-push template. | **Solved.** `local-lab/33-data-exchange-prereqs.sh` (once per install: VC issuer test identity, ontology fix, sample object in the Provider bucket); the Bruno folder 06-Data-exchange was rewritten for the 4.1 flow (schema upload, policies, finalize, publish, search, contract, MinIO S3 transfer). |
| S10 | The authority-gaia-x-edc chart (1.2.8) gives the quality scoring service its own public Ingress (`quality-scoring-service.authority.<domain>/v1`) **without any authentication**: anyone could call `POST /qualityscoring/validate`. The chart has no switch to turn it off. The Authority's tier-1 gateway already routes `/qss/**` to the same service with a token check, and nothing in the dataspace uses the public host (ingress logs, configmaps; the catalogue keeps scoring offerings). | **Solved (5 Dec 2026).** `05-lockdown-quality-scoring.sh` sets `ingress.enabled: false` in the generated Argo CD Application and deletes the Ingress and its certificate (Argo CD runs without prune/selfHeal, so it stays gone). Access through `https://authority.be.authority.<domain>/qss/…` with a token of realm `authority`; Bruno folder 11 checks 401 without a token and with a Provider token. Issue: [#135](https://github.com/ma3u/simpl-installation-guide/issues/135). |

## 6. Tests

Bruno collection **SIMPL** (`~/Documents/bruno/SIMPL`, OpenCollection YAML, generated by `tools/generate.py`), environment `simpl-stackit`:

| Folder | Result on STACKIT | Result on the laptop |
|---|---|---|
| 00-Preflight · 01-Tokens · 02-Governance-Authority · 03-Applicant · 04-Trust · 05-Refusals | **30/30 requests, 64/64 tests** | 30/30, 64/64 |
| 06-Data-exchange (23 steps; publish → find → contract → S3 transfer) | **24/24 requests, 49/49 tests** (incl. one poll round): offering published, found by the Consumer, contract FINALIZED, `simpl-sample.csv` transferred into `simplhack-consumer-edc` (COMPLETED). Needs `33-data-exchange-prereqs.sh` once, see below | 9/23, 22/47: logins and role mappings pass, data services paused |
| Endpoint check (`check-endpoints.sh`) | 32/32 valid certificate, 32/32 answering | 32/32 valid certificate, 23/32 answering (paused services: 503) |

**Full report with every failure and its cause, the Bruno HTML dashboards (secrets redacted), JUnit files and the cluster state at test time: [tests/reports/2026-12-05/REPORT.md](../tests/reports/2026-12-05/REPORT.md)** ([HTML version for the browser](../tests/reports/2026-12-05/REPORT.html)). Run it again with `tests/run-all.sh` from the workspace root (about 60 s for both targets; the STACKIT run alone 54/54 requests, 113/113 tests).

Once per install, before folder 06 (idempotent, prints no secrets; S3 keys of the STACKIT Object Storage credentials group, see `STACKIT-CREDENTIALS.md`; after a rebuild the password file, kubeconfig and S3 keys are new):

```bash
cd local-lab && KUBECONFIG=$HOME/.kube/stackit-simplhack.yaml KCTX=stackit-simplhack DOMAIN=simplhack.runs.onstackit.cloud PWFILE=../stackit/.demo-user-password S3_ENDPOINT=https://object.storage.eu01.onstackit.cloud S3_ACCESS_KEY=… S3_SECRET_KEY=… PROVIDER_BUCKET=simplhack-provider-edc CONSUMER_BUCKET=simplhack-consumer-edc ./33-data-exchange-prereqs.sh
```

The workspace also lists the Simpl API specs as **SIMPL 4.1: …** (7 IAA specs from the gateways, 7 data-exchange specs from the running services).

## 7. Screenshots

**Every endpoint in the browser, with expected results, problems found (SD wizard/catalogue login redirect to localhost) and a log scan: [BROWSER-CHECK.md](BROWSER-CHECK.md)** (27 screenshots in `img/browser/`).

**Bruno: the SIMPL collection with environment simpl-stackit**

![Bruno SIMPL collection](img/13-bruno-simpl-collection.jpg)

**STACKIT portal: the SKE cluster** (Active, 1.35.9, DNS extension enabled)

![SKE cluster in the STACKIT portal](img/10-portal-ske-cluster.jpg)

**STACKIT portal: DNS zone** filled by the DNS extension (50 records)

![DNS zone](img/12-portal-dns-zone.jpg)

**STACKIT portal: Object Storage buckets**

![Buckets](img/11-portal-object-storage-buckets.jpg)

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

**Done on 5 Dec 2026, 20:19–20:36 UTC**, after the last test run (report linked above), with the STACKIT CLI 0.78.1. Cost stopped with it (about €1.55/h before).

| Resource | Details | Command | Result |
|---|---|---|---|
| SKE cluster `simplhack` | 3 × g2i.8 nodes, 4 network load balancers (8 × t1.2 appliances), 4 public IPs, 19 volumes (294 GB), the network | `stackit ske cluster delete simplhack -y` | gone after 16 min (20:19:36–20:35:47); the nodes, load balancers, IPs, volumes and network went with it |
| DNS zone `simplhack.runs.onstackit.cloud` | 50 records | `stackit dns zone delete <zone id> -y` | deleted at once |
| Bucket `simplhack-provider-edc` | 1 object (`simpl-sample.csv`) | emptied with `aws s3 rm`, then `stackit object-storage bucket delete <name> -y` | deleted |
| Bucket `simplhack-consumer-edc` | 9 objects (`received/SIMPL*.csv` from the test transfers) | same | deleted |
| Bucket `dagster-workflow-bucket` | empty | `stackit object-storage bucket delete <name> -y` | deleted |
| Credentials group `simplhack` | 1 access key | `stackit object-storage credentials delete <key id> --credentials-group-id <id> -y`, then `credentials-group delete <id> -y` | deleted |
| Local files (never in git) | `STACKIT-CREDENTIALS.md`, `stackit/.demo-user-password`, kubeconfig `~/.kube/stackit-simplhack.yaml`, `SIMPL_STACKIT_PASSWORD` in Bruno's `.env` | `rm`, then Bruno's `tools/sync-secrets.sh` | deleted |

The buckets, credentials group and DNS zone don't depend on the cluster, so they were deleted while the cluster was still going.

**Again on 9 Dec 2026, 16:08–16:24 UTC**, after the rebuild and its test run: the same steps and order (buckets held 3 test objects; cluster deletion took 16 min). Local files deleted as above, plus `stackit/.s3-credentials.json`.

**Check afterwards** (`stackit <service> list -p <project id>`): no SKE clusters, servers, volumes, networks, public IPs, load balancers, DNS zones or buckets. Left are only the project's own `default` credentials group and `default` security group, which STACKIT creates by itself; the 73 images `stackit image list` shows are STACKIT's public images. Look at Cost & Billing the next day.

**Two catches:**

1. A bucket must be empty before it can be deleted (`422 bucket.not_empty`): `aws --endpoint-url https://object.storage.eu01.onstackit.cloud s3 rm s3://<bucket> --recursive` with the group's access key first.
2. A credentials group only goes once its access keys are deleted (`422 credentials_group.active_access_keys`).

**Rebuild:** §2 from step 1; about 40 min to onboarded participants. A rebuild creates new passwords, keys and a new kubeconfig.
