# Simpl-Open 4.1: all issues and changes on one page

Everything we found while installing and testing Simpl-Open 4.1 on the **MacBook** (kind, local lab) and on **STACKIT** (SKE), with the issue that tracks it, the workaround we use and its status. The **OVHcloud** column is the hackathon install, which ran **4.0**; its 24 GitLab issues are listed in [OVH findings §7](hackathon/ovh-r4.0-findings.md#7-gitlab-issues-and-fixes), and the ones that are still true for 4.1 are marked here.

Status as of 15 Dec 2026. All issues were checked against the newest upstream `main` on 10 Dec 2026.

## Contents

- [At a glance](#at-a-glance)
- [Presentation](#presentation): macOS developer experience, STACKIT, OVHcloud, post-quantum
- [1. Issues filed for 4.1](#1-issues-filed-for-41)
- [2. Additions to existing upstream issues](#2-additions-to-existing-upstream-issues)
- [3. STACKIT findings](#3-stackit-findings)
- [4. OVHcloud 4.0 issues that are still true for 4.1](#4-ovhcloud-40-issues-that-are-still-true-for-41)
- [5. Findings without an issue](#5-findings-without-an-issue)
- [6. Changes: newer versions and our lab changes](#6-changes-newer-versions-and-our-lab-changes)
- [7. What comes next](#7-what-comes-next)
- [Sources](#sources)

## At a glance

| Platform | Version | Findings | Tracked as | Tests |
|---|---|---|---|---|
| MacBook (kind, Apple silicon) | 4.1 | 58 ([L1–L58](installation-findings.md)) | 23 new GitHub issues, 5 additions to upstream issues | 335/335 |
| STACKIT (SKE, 3 nodes) | 4.1 | 10 ([S1–S10](stackit/README.md#5-fixes-and-findings-on-stackit)), 9 of them also seen on the MacBook | the MacBook issues, and [#135](https://github.com/ma3u/simpl-installation-guide/issues/135) for S10 | 279/279 |
| OVHcloud (hackathon sandbox) | **4.0** | [O1–O43](hackathon/ovh-r4.0-findings.md) | 24 GitLab issues on code.europa.eu, 3 of them still true for 4.1 | 180/184 |

**Where the issues are.** Findings on 4.1 are tracked in this repository first, with the label [`simpl-4.1`](https://github.com/ma3u/simpl-installation-guide/issues?q=label%3Asimpl-4.1), until the route to the Commission's GitLab is agreed. The 4.0 hackathon issues are on code.europa.eu. Every 4.1 issue title starts with `[Simpl-Open 4.1]`.

**Severity of the 25 new issues (23 from the MacBook, 1 from STACKIT, 1 from the credential check):** 3 high, 15 medium, 7 low. Security: 4 issues ([#119](https://github.com/ma3u/simpl-installation-guide/issues/119), [#120](https://github.com/ma3u/simpl-installation-guide/issues/120), [#121](https://github.com/ma3u/simpl-installation-guide/issues/121), [#135](https://github.com/ma3u/simpl-installation-guide/issues/135)), plus [#138](https://github.com/ma3u/simpl-installation-guide/issues/138) (credential formats, with a security aspect).

## Presentation

The [narrated online presentation](https://ma3u.github.io/simpl-installation-guide/) tells the story in six minutes. Every picture opens its slide there (`#s4`, `#s6` …); the arrow keys move on.

### macOS developer experience

The whole data space on one MacBook with Apple silicon: one single path, native arm64 images, faster restarts and one page with every login.

| | |
|---|---|
| [![Two goals: a better Mac, a second German cloud](images/slides/s3a.jpg)](https://ma3u.github.io/simpl-installation-guide/#s3a)<br>[**Two goals: a better Mac, a second German cloud**](https://ma3u.github.io/simpl-installation-guide/#s3a) | [![What made the day hard](images/slides/s3.jpg)](https://ma3u.github.io/simpl-installation-guide/#s3)<br>[**What made the day hard**](https://ma3u.github.io/simpl-installation-guide/#s3) |
| [![The local installation is solved](images/slides/s4.jpg)](https://ma3u.github.io/simpl-installation-guide/#s4)<br>[**The local installation is solved**](https://ma3u.github.io/simpl-installation-guide/#s4) | [![It runs on a MacBook](images/slides/s5.jpg)](https://ma3u.github.io/simpl-installation-guide/#s5)<br>[**It runs on a MacBook**](https://ma3u.github.io/simpl-installation-guide/#s5) |
| [![Why a one-click overview](images/slides/s5c.jpg)](https://ma3u.github.io/simpl-installation-guide/#s5c)<br>[**Why a one-click overview**](https://ma3u.github.io/simpl-installation-guide/#s5c) | |

### STACKIT

The same agent manifests on STACKIT Kubernetes Engine, the German sovereign cloud: 53 minutes from an empty project to onboarded participants. Findings: [section 3](#3-stackit-findings).

| | |
|---|---|
| [![It runs on STACKIT](images/slides/s6.jpg)](https://ma3u.github.io/simpl-installation-guide/#s6)<br>[**It runs on STACKIT**](https://ma3u.github.io/simpl-installation-guide/#s6) | [![Every step is tested: STACKIT 279/279, MacBook 335/335, OVHcloud 180/184](images/slides/s7.jpg)](https://ma3u.github.io/simpl-installation-guide/#s7)<br>[**Every step is tested: STACKIT 279/279, MacBook 335/335, OVHcloud 180/184**](https://ma3u.github.io/simpl-installation-guide/#s7) |

### OVHcloud (hackathon, Simpl-Open 4.0)

Group 1 installed 4.0 with the official Ansible runbook on 9 Dec 2026. Issues: [section 4](#4-ovhcloud-40-issues-that-are-still-true-for-41) and [OVH findings §7](hackathon/ovh-r4.0-findings.md#7-gitlab-issues-and-fixes).

| | |
|---|---|
| [![It runs on OVHcloud](images/slides/s6b.jpg)](https://ma3u.github.io/simpl-installation-guide/#s6b)<br>[**It runs on OVHcloud**](https://ma3u.github.io/simpl-installation-guide/#s6b) | [![Each user sees their own features](images/slides/s5b.jpg)](https://ma3u.github.io/simpl-installation-guide/#s5b)<br>[**Each user sees their own features**](https://ma3u.github.io/simpl-installation-guide/#s5b) |
| [![Tested, watched and load-tested](images/slides/s6c.jpg)](https://ma3u.github.io/simpl-installation-guide/#s6c)<br>[**Tested, watched and load-tested**](https://ma3u.github.io/simpl-installation-guide/#s6c) | [![What we gave back](images/slides/s6d.jpg)](https://ma3u.github.io/simpl-installation-guide/#s6d)<br>[**What we gave back**](https://ma3u.github.io/simpl-installation-guide/#s6d) |

### Post-quantum

All Simpl keys are classical. JDK 25 with hybrid ML-KEM between participants is tested in the lab; the [CBOM dashboard](https://ma3u.github.io/simpl-installation-guide/cbom-dashboard.html) shows every algorithm in use, and the [post-quantum roadmap](local-lab/security/PQC-ROADMAP.md) the steps to 2030.

| | |
|---|---|
| [![What comes next: EDC 1.0 + CFM, vulnerabilities, post-quantum, SDLC, EHDS](images/slides/s8.jpg)](https://ma3u.github.io/simpl-installation-guide/#s8)<br>[**What comes next: EDC 1.0 + CFM, vulnerabilities, post-quantum, SDLC, EHDS**](https://ma3u.github.io/simpl-installation-guide/#s8) | |

## 1. Issues filed for 4.1

Filed on 10 Dec 2026 (#135 on 15 Dec, #138 on 21 Dec). All are open. "Also on" names the same finding on STACKIT (S) or on OVHcloud 4.0 (O).

### Charts and services

| Issue | Severity | Component | Problem | Findings | Also on | Workaround in the lab |
|---|---|---|---|---|---|---|
| [#98](https://github.com/ma3u/simpl-installation-guide/issues/98) | **High** | `consumer-iaa-chart` | ClusterRole name has stray quotes, so the binding points to a role that doesn't exist and every sync of the Consumer hangs | L36 | | Create the ClusterRole under the name the binding expects ([24-fix-kubectl-job-role.yaml](local-lab/24-fix-kubectl-job-role.yaml)) |
| [#121](https://github.com/ma3u/simpl-installation-guide/issues/121) | **High**, security | `tier-2-proxy` | Writes the Kafka password in clear text to its log on every start | L58 | | Lower the log level of `PropertyLoader`; rotate the logged passwords |
| [#135](https://github.com/ma3u/simpl-installation-guide/issues/135) | **High**, security | quality-scoring-service chart (`authority-gaia-x-edc` 1.2.8) | Public Ingress without any authentication; no value to turn it off | S10 | STACKIT | Ingress disabled and deleted ([05-lockdown-quality-scoring.sh](stackit/05-lockdown-quality-scoring.sh)); access via tier-1 `/qss/**` with a token |
| [#138](https://github.com/ma3u/simpl-installation-guide/issues/138) | Medium, standards (security aspect) | `issuer-service-be` 1.4.0, `signer-service-be` 1.6.0, `catalogue-be` 1.1.2 | Self-descriptions use VC Data Model 1.1 and the outdated proof types `Ed25519Signature2020` / `JsonWebSignature2020` instead of `DataIntegrityProof` or `vc+jwt`; JWS header `"alg":"Undefined"`; a JSON-LD context from a personal website | — | MacBook, STACKIT | none; needs an upstream change |
| [#119](https://github.com/ma3u/simpl-installation-guide/issues/119) | Medium, security | `authority-iaa-chart` | walt.id verifier ConfigMap ships an example EC private key; Keycloak realms allow RSA1_5 and PKCE `plain` | L56 | | RSA1_5 off and PKCE `S256` required ([35-crypto-hardening.sh](local-lab/35-crypto-hardening.sh), [PQC-B3-B4](local-lab/security/PQC-B3-B4.md)); the example key is still there |
| [#120](https://github.com/ma3u/simpl-installation-guide/issues/120) | Medium, security | `kafka-chart` | Simpl services talk to Kafka with SASL/PLAIN on the plaintext listener | L56 | | Extra SASL/PLAIN-over-TLS listener on 9095, all clients switched ([36-kafka-tls.sh](local-lab/36-kafka-tls.sh), [PQC-B2-KAFKA](local-lab/security/PQC-B2-KAFKA.md)) |
| [#94](https://github.com/ma3u/simpl-installation-guide/issues/94) | Medium | `authority-iaa-chart` | Keycloak downloads its extensions from code.europa.eu and rebuilds itself on every start | L26, L37 | | Own optimised Keycloak image ([keycloak-optimized/](local-lab/keycloak-optimized/), [18-keycloak-optimized.yaml](local-lab/18-keycloak-optimized.yaml)); SIMPL-34141 in IAA 1.9.27 only verifies the download |
| [#97](https://github.com/ma3u/simpl-installation-guide/issues/97) | Medium | `authority-iaa-chart` | Back ends are killed by their liveness probe before they finish starting | L23, L43 | S7 | Longer probes through an admission policy ([13-relax-probes.yaml](local-lab/13-relax-probes.yaml)) |
| [#99](https://github.com/ma3u/simpl-installation-guide/issues/99) | Medium | `common-components-chart` | Fresh install: Kafka and Postgres resources are applied before their CRDs exist; the sync hangs on `openbao-config` | L15 | | Terminate the operation and sync again |
| [#100](https://github.com/ma3u/simpl-installation-guide/issues/100) | Medium | `common-components-chart` | Secret-injection webhook fails open: pods start without their secrets | L25 | | Restart the affected pods once the webhook is up ([17-fix-missed-vault-injection.sh](local-lab/17-fix-missed-vault-injection.sh)) |
| [#101](https://github.com/ma3u/simpl-installation-guide/issues/101) | Medium | `common-components-chart` | Postgres demotes itself whenever the Kubernetes API is slow | L33, L30 | | Patroni `failsafe_mode: true`, ttl 60, retry_timeout 25 ([23-postgres-failsafe.yaml](local-lab/23-postgres-failsafe.yaml)) |
| [#102](https://github.com/ma3u/simpl-installation-guide/issues/102) | Medium | `kafka-chart` | consent-management isn't a Kafka user with rights; its listener stops | L57 | | none yet |
| [#104](https://github.com/ma3u/simpl-installation-guide/issues/104) | Medium | `openbao-init-chart` | OpenBao stays sealed for minutes after every restart (unseal CronJob every 4 min) | L53 | | Small Deployment that unseals every 5 s ([25-openbao-fast-unseal.yaml](local-lab/25-openbao-fast-unseal.yaml)) |
| [#105](https://github.com/ma3u/simpl-installation-guide/issues/105) | Medium | `openbao-chart` | `openbao-config` ignores `secrets.role` | L17 | | Name the role `<secretEngine>-role` |
| [#108](https://github.com/ma3u/simpl-installation-guide/issues/108) | Medium | `users-roles-be` | Liquibase migration half-applied after a pod kill; every later start fails | L31, L30 | | Back up, empty the schema, migrate again ([21-reset-service-db.sh](local-lab/21-reset-service-db.sh)); stale locks: [19-release-liquibase-locks.sh](local-lab/19-release-liquibase-locks.sh) |
| [#95](https://github.com/ma3u/simpl-installation-guide/issues/95) | Low | `authority-iaa-chart` | Keycloak and Redis charts still come from Bitnami, with dead `bitnamilegacy` image settings | L2 | | none needed |
| [#96](https://github.com/ma3u/simpl-installation-guide/issues/96) | Low | `authority-iaa-chart` | Every Java service exports traces to `collector.<common>` with monitoring disabled (~260 errors per hour per service) | L50 | | `OTEL_SDK_DISABLED=true` |
| [#103](https://github.com/ma3u/simpl-installation-guide/issues/103) | Low | `kafka-chart` | Kafka keeps 2 GiB / 1 CPU requests per pod even with `resourcePreset: low` | L21, L32, L34 | | Capped requests ([12-cap-requests.yaml](local-lab/12-cap-requests.yaml), [tuning](performance-tuning.md)) |
| [#106](https://github.com/ma3u/simpl-installation-guide/issues/106) | Low | `ejbca-preconfig-utils` | ejbca-init boots a complete EJBCA on every start | L54, L1 | | Init step exits early when the bootstrap is done ([26-ejbca-skip-preconfig.yaml](local-lab/26-ejbca-skip-preconfig.yaml)) |
| [#107](https://github.com/ma3u/simpl-installation-guide/issues/107) | Low | `vocabulary-manager-be` | Unknown paths answer HTTP 500 instead of 404 (also quality-scoring-service) | L28 | O32 (infrastructure-be, 4.0) | none |
| [#109](https://github.com/ma3u/simpl-installation-guide/issues/109) | Low | `tier-1-gateway` | `/v3/api-docs` fails with NoClassDefFoundError (also users-roles, security-attributes-provider, consent-management) | L49 | | none |

### Installation guide

| Issue | Severity | Problem | Findings | Also on |
|---|---|---|---|---|
| [#110](https://github.com/ma3u/simpl-installation-guide/issues/110) | Medium | Prerequisites that are needed but not listed (CPU architecture, image size, custom CA, proxy, RWX storage, MinIO, sizing) | L1, L3, L9, L11, L13, L21, L24, L29, L32, L34 | S4 |
| [#112](https://github.com/ma3u/simpl-installation-guide/issues/112) | Medium | Day-2 operations that bite right after the install (manual sync, stripped labels, write-once values, EJBCA password once, Liquibase locks) | L14, L18, L19, L27, L30 | S8 |
| [#113](https://github.com/ma3u/simpl-installation-guide/issues/113) | Medium | Onboarding and the first data exchange need undocumented steps | L35, L41, L44, L45 | S6, S9, O21 |
| [#111](https://github.com/ma3u/simpl-installation-guide/issues/111) | Low | Deployer manifest values that are misleading or missing | L4, L5, L6, L7, L8, L17 | S1 (`kubeStateHost`) |

The [single-path guide](single-path-guide.md) already contains every step these four issues ask for, tested end to end on the MacBook and on STACKIT.

## 2. Additions to existing upstream issues

The finding was already reported on code.europa.eu; we added what we saw on 4.1.

| Issue here | Upstream issue | Findings | Also on |
|---|---|---|---|
| [#114](https://github.com/ma3u/simpl-installation-guide/issues/114) | governance-authority-agent-chart#14 (HPAs vs `resourcePreset: low`) | L24, L48 | |
| [#115](https://github.com/ma3u/simpl-installation-guide/issues/115) | common-components-chart#17 (OpenBao injector replicas) | L12, L20 | |
| [#116](https://github.com/ma3u/simpl-installation-guide/issues/116) | installation-guide#13 (ReadWriteMany storage) | L10 | S4 |
| [#117](https://github.com/ma3u/simpl-installation-guide/issues/117) | sd-tooling-fe#1 (login redirects to `https://localhost/`) | L47 | |
| [#118](https://github.com/ma3u/simpl-installation-guide/issues/118) | sdtooling-sd-schemas-utils#1 (catalogue ontology since v1.15.0) | L52 | S9 |

## 3. STACKIT findings

From the [STACKIT install log §5](stackit/README.md#5-fixes-and-findings-on-stackit). All of them are fixed in the STACKIT scripts.

| # | Finding | Same as | Issue |
|---|---|---|---|
| S1 | Gardener protects `kube-system`: kube-state-metrics can't run there | L38 | platform specific, none |
| S2 | Helm 4: cert-manager can only be installed once after gardenlet touched it | L39 | platform specific, none |
| S3 | SKE 1.35 doesn't serve `MutatingAdmissionPolicy` | L40 | platform specific, none |
| S4 | OpenBao's init volume needs ReadWriteMany | L10 | [#116](https://github.com/ma3u/simpl-installation-guide/issues/116), [#110](https://github.com/ma3u/simpl-installation-guide/issues/110) |
| S5 | Dagster needs `GITEA_ADMIN_TOKEN` in OpenBao after deployment | L42 | documented in the Provider README, none |
| S6 | Realm `onboarding` enforces an undocumented password policy | L41 | [#113](https://github.com/ma3u/simpl-installation-guide/issues/113) |
| S7 | Federated catalogue crash-loops until the schema manager is up | L43 | [#97](https://github.com/ma3u/simpl-installation-guide/issues/97) |
| S8 | EJBCA's SuperAdmin password is only in the first pod log | L27 | [#112](https://github.com/ma3u/simpl-installation-guide/issues/112) |
| S9 | The official data-exchange test flow doesn't fit 4.1 out of the box | L44, L45, L51, L52 | [#113](https://github.com/ma3u/simpl-installation-guide/issues/113), [#118](https://github.com/ma3u/simpl-installation-guide/issues/118) |
| **S10** | **The quality scoring service gets a public Ingress without authentication** (`authority-gaia-x-edc` 1.2.8) | — | [#135](https://github.com/ma3u/simpl-installation-guide/issues/135) (security, high) |

## 4. OVHcloud 4.0 issues that are still true for 4.1

Filed by Group 1 on code.europa.eu on 9 Dec 2026 for 4.0; checked again on 4.1.

| Upstream issue | Problem | OVH finding | 4.1 finding |
|---|---|---|---|
| [authority-iaa-chart#8](https://code.europa.eu/simpl/simpl-open/cross-cutting/agents/agent-iaa/authority-iaa-chart/-/issues/8) | Seeded test users have hashed passwords only | O10, O20 | L22 |
| [onboarding-be#4](https://code.europa.eu/simpl/simpl-open/governance/participant-management/onboarding/onboarding/onboarding-be/-/issues/4) | A fresh install has no onboarding procedure templates | O21 | L35 |
| [data-provider-agent-chart#18](https://code.europa.eu/simpl/simpl-open/cross-cutting/agents/data-provider-agent-chart/-/issues/18) | VC issuer has only placeholder signing identities | O38 | L51, S9 |

Also filed before 4.1 and still open: tier-2-gateway#2 (no post-quantum protection between participants, L55), followed up here in [#85](https://github.com/ma3u/simpl-installation-guide/issues/85).

The other 21 OVH issues concern the 4.0 Ansible runbook, the hackathon clusters or the monitoring stack, which the 4.1 installs didn't use. Four of them are fixed in newer upstream chart versions: see [OVH findings §7](hackathon/ovh-r4.0-findings.md#7-gitlab-issues-and-fixes) and the patches in [fixes/](hackathon/fixes/README.md).

## 5. Findings without an issue

| Finding | Why no issue |
|---|---|
| L16 | Home-router DNS rebind protection: the local network, not Simpl |
| L38, L39, L40 (S1–S3) | STACKIT/Gardener platform specifics, solved in the scripts |
| L42 (S5) | Documented in the Provider README |
| L46 | A result (multi-cloud works), not a defect |
| L13 (MinIO) | connector-be#9 exists; also in [#110](https://github.com/ma3u/simpl-installation-guide/issues/110) |
| L21 (Gaia-X parts) | Not reproducible on the newest `authority-cc-chart` |
| L37 (import-ttl-job) | The hook is gone on upstream `main` |

## 6. Changes: newer versions and our lab changes

### What upstream changed

| Where | What |
|---|---|
| Release change logs | [Governance Authority](../governance_authority_change_logs.md) 4.1.2 · [Data Provider](../data_provider_change_logs.md) 4.1.1 · [Consumer](../data_consumer_change_logs.md) 4.1.3 · [Common components](../common_components_change_logs.md) 4.1.0 |
| Newer 4.1 patch tags, not in any deployer yet | IAA 1.9.27 / 1.9.28 (SIMPL-34141 Keycloak extensions, SIMPL-33273 SMTP no longer hard-coded); authority-cc 1.2.8 (federated catalogue 1.1.2). Details: [versions §2](versions.md#2-newer-41-patch-tags-not-yet-in-any-deployer) |
| Next line (likely Innsbruck 5.0) | IAA 1.12, connectors 1.4 with simpl-edc 1.3.0 and a policy manager, contract 4.0.0. Details: [versions §3](versions.md#3-next-release-line-likely-innsbruck-50-not-released) |

None of the newer tags fixes one of the issues in section 1. #94 is touched by SIMPL-34141, but that change only verifies the downloaded extensions; Keycloak still downloads and rebuilds on every start (L37).

### What we changed in the lab

| Change | Where | For |
|---|---|---|
| Admission policies instead of chart changes (probes, Patroni failsafe, CA trust) | [local-lab/](local-lab/) | #97, #101, L9 |
| Native arm64 images: −27 % memory, JVM start 2× faster | [native/](local-lab/native/), [tuning](performance-tuning.md) | L1, #110 |
| Optimised Keycloak image | [keycloak-optimized/](local-lab/keycloak-optimized/) | #94 |
| Kafka over TLS, PostgreSQL ciphers, Keycloak realms, all back ends on JDK 25 | [post-quantum roadmap](local-lab/security/PQC-ROADMAP.md) | #119, #120, #85 |
| Scripted onboarding and data exchange | [single-path guide](single-path-guide.md), [Bruno collection](tests/bruno/) | #113 |
| STACKIT scripts with S1–S9 built in | [stackit/](stackit/README.md) | section 3 |

## 7. What comes next

The plans behind the slide "What comes next": [EDC 1.0 + CFM migration](plans/edc-1.0-cfm-migration.md) · [fix the vulnerabilities](plans/vulnerability-remediation.md) · [post-quantum roadmap](local-lab/security/PQC-ROADMAP.md) · [a fully automated SDLC](plans/sdlc-improvement.md). Overview: [plans/](plans/README.md).

## Sources

- [Installation findings L1–L58](installation-findings.md) (MacBook)
- [STACKIT install log](stackit/README.md) and [multi-cloud plan](multi-cloud-stackit.md)
- [OVHcloud 4.0 findings](hackathon/ovh-r4.0-findings.md)
- [GitHub issues with the label `simpl-4.1`](https://github.com/ma3u/simpl-installation-guide/issues?q=label%3Asimpl-4.1)
- [Versions](versions.md) · [Testing](testing.md) · [Contribution plan](contribution-plan.md)
