# Simpl Hackathon: Simpl-Open 4.0 on OVHcloud, Group 1 findings

| | |
|---|---|
| **Event** | [Simpl Hackathon 2026](https://simpl-programme.ec.europa.eu/events/hackathon), Brussels, 9 Dec 2026 |
| **Team** | Group 1: Matthias Buchhorn-Roth, Cedric Fieux, Francisco Rey Garduño, Mitchell Vargas |
| **What we installed** | Simpl-Open **4.0** with the official Ansible runbook, branch [`release-4.0.x`](https://code.europa.eu/simpl/simpl-open/cross-cutting/documentation/installation-guide/-/tree/release-4.0.x) of the installation guide (commit `6471bc6`), Stages 0–13 |
| **Versions** | Common Components 4.0.16, Governance Authority 4.0.17, Consumer 4.0.17, Data Provider 4.0.20 (the newest stable tags that Stage 1 records) |
| **Where** | The OVH Managed Kubernetes cluster the organisers gave our group (dev01), reached through their jump host. How to get there: [ovh-sandbox-access.md](ovh-sandbox-access.md) |
| **Result** | **All 14 stages passed**, 7 of them with documented deviations, in about 3.5 hours from a clean cluster (11:20–14:50 CET). Both participants onboarded; Echo shows CONNECTED and SECURED for each. 193 pods ready on 7 nodes. **The full data exchange works** (publish → find → contract → transfer, 24/24 requests) after two workarounds ([O38](#o38), [O39](#o39)). **43 findings** (state 9 Dec, 17:30 CET), filed as **24 GitLab issues**, with **4 fixes** as patches ([section 7](#7-gitlab-issues-and-fixes)). |

Simpl-Open 4.1 (our own MacBook and STACKIT installs) is covered in [installation-findings.md](../installation-findings.md). This page is only about 4.0 on OVHcloud.

## Contents

1. [Summary](#1-summary)
2. [Stage record](#2-stage-record)
3. [Findings](#3-findings)
4. [Root cause: why Elastic downloads failed (R1)](#4-root-cause-why-elastic-downloads-failed-r1)
5. [Kibana dashboards and alerts for data sharing and audit (R2)](#5-kibana-dashboards-and-alerts-for-data-sharing-and-audit-r2)
6. [Bruno tests and load tests for 4.0 (R3)](#6-bruno-tests-and-load-tests-for-40-r3)
7. [GitLab issues and fixes](#7-gitlab-issues-and-fixes)

## 1. Summary

- **The runbook works end to end.** Every stage passed, and both participants were onboarded through the Authority, with credentials from its onboarding CA.
- **The two worst blockers came from the platform, not from Simpl:**
  - Elastic refuses or drops downloads from the cluster's egress IP ([R1](#4-root-cause-why-elastic-downloads-failed-r1)): Helm charts get 403, and about one in three to six registry connections never completes. `xpkg.upbound.io` (Crossplane) also answers 403.
  - A platform update of the pre-installed ingress controller set a malformed image. When a node went away, the controller could not restart and every public URL was down.
- **Where the guide falls short:** test users with hashed passwords only, no named S3 buckets, missing onboarding templates, prefilled manifests that don't match Stage 1, a role table from a later release, and checks that can't pass on a clean 4.0 install (rollover job, Gate 12).
- **Where the release falls short:** a Crossplane configuration package published without its Composition, Heartbeat monitors with wrong targets, all alert rules disabled, an unpinned Playwright install, Filebeat CPU requests that don't fit small nodes.
- **Security:** 4 findings (1 high, 3 lower) are listed below without details. They were filed as confidential GitLab issues.

Types: **env** OVH sandbox · **guide** installation guide · **ansible** the playbook · **chart** a Helm chart or example · **release** published artefacts · **product** a service's behaviour · **note** good to know.

## 2. Stage record

| Stage | Result | Time (CET) | Note |
|---|---|---|---|
| 0 | PASS | 11:20 | After fixing `expected_context` ([O1](#o1)) |
| 1 | PASS | 11:25 | Common 4.0.16, Authority 4.0.17, Consumer 4.0.17, Provider 4.0.20 |
| – | Teardown | 11:30–11:40 | A half-broken install from 4 Dec was still on the cluster ([O4](#o4)); the team decided to start from scratch |
| 2 | PASS | 11:41 | Ingress, cert-manager, ExternalDNS, NFS |
| 3 | PASS | 11:43 | Chart checkouts at the Stage 1 tags |
| 4 | PASS with known 4.0 rollover exception | 12:35 | All 43 pods Running, Elasticsearch green. `rollover-job` loops on "metricbeat-ilm policy exists … no" ([O27](#o27)). Needed: Elastic chart mirror ([O5](#o5)), Docker Hub images ([O8](#o8)), ingress rollback ([O6](#o6)), Kafka/Notification restart ([O7](#o7)); PDF export disabled ([O9](#o9)) |
| 5 | PASS | 12:38 | 3 brokers and 3 KRaft controllers Ready, checked through the Redpanda Console API |
| 6 | PASS with note | 13:10 | All Authority pods Ready (EJBCA, Keycloak, IAA, Tier 1/2 gateways, Tier 2 proxy, XFSC); initialisation jobs Complete. The `authority01` app shows OutOfSync only because of the Docker Hub image override on its monitoring child app |
| 7 | PASS | 13:35 | Authority realm and clients present; the notary signs in at `/identity-provider/onboarding-requests` ([O10](#o10), [O12](#o12)) |
| 8 | PASS with blocked Crossplane composition | 14:10 | Garage: 3 buckets and 3 scoped keys, stored in OpenBao, tested (own bucket 200/204, foreign 403) ([O13](#o13)). Consumer and Data Provider applied by Ansible; Gitea tokens created, stored in OpenBao, pods restarted. Participant Utility answers for both participants. Open: Crossplane configuration unhealthy ([O18](#o18)) |
| 9 (Consumer) | PASS | 14:30 | Onboarding templates created first ([O21](#o21)). Applicant self-registered, request approved by the notary (CONSUMER, DATA_SEARCHER, CATALOGUE_SEARCHER), CSR from Participant Utility, credential issued (3-certificate chain from `OnBoardingCA`) and installed. Echo CONNECTED/SECURED. Tier 2 gateway, proxy and EDC Ready |
| 9 (Data Provider) | PASS | 14:35 | Same flow (DATA_PROVIDER, DATA_PROVIDER_PUBLISHER, CATALOGUE_SEARCHER). Echo CONNECTED/SECURED |
| 10 | PASS with deviations | 14:35 | Provisioner workloads Running, event sources present, Kafka listeners active. `infrastructure-deps` Degraded before the first provisioning ([O24](#o24)). **Not functional:** Crossplane provisioning (broken package [O18](#o18), and no IONOS credentials in the sandbox) |
| 11 | PASS with deviations | 14:40 | Elasticsearch, Kibana, Logstash, APM, Heartbeat, Metricbeat green; data arriving; 13 dashboards. Alert rules were disabled ([O25](#o25)); 6 Heartbeat targets wrong ([O26](#o26)); Filebeat partly Pending ([O19](#o19)) |
| 12 | PASS with known 4.0 rollover exception | 14:43 | Notification service and Mailpit up; the inbox holds the onboarding mails of Stage 9 ([O28](#o28)). Common Components not Healthy because of the rollover job ([O27](#o27)) |
| 13 | PASS with deviations | 14:50 | Participant sign-in through Keycloak and the Tier 1 gateway; Echo CONNECTED/SECURED for both; gateway rejects calls without a token (401); onboarding, identity provider, authentication provider, users-roles, SD wizard and validation UP; Echo visible as a business event in Kibana. The Ansible revision check fails only on our documented overrides ([O29](#o29)) |

Times come from the Ansible logs. After Stage 13 the team ran a fix round until about 16:10 for the open deviations (Heartbeat targets, rollover job, Filebeat, Gitea repositories, Crossplane composition by hand).

## 3. Findings

| ID | Stage | What happened | Workaround on the day | Proposed fix | Type |
|---|---|---|---|---|---|
| <a id="o1"></a>O1 | 0 | `simpl-ansible/hackathon/environment.yml` sets `expected_context: dev01`, but the jump host's kubeconfig names the context `kubernetes-admin@dev01`, so the preflight fails. | Set `expected_context: kubernetes-admin@dev01`. | Ship the file with the context name the sandbox uses. | guide |
| <a id="o2"></a>O2 | 1 | Stage 1 records the newest tags (Common 4.0.16, Consumer 4.0.17, Provider 4.0.20), but the prefilled manifests pin 4.0.15, 4.0.16 and 4.0.19. | Set `targetRevision` and `values.branch` from the Stage 1 record. | Ship the manifests at the latest patch, or say they must be bumped. | guide |
| <a id="o3"></a>O3 | 4 | Stage 4 **asserts** that the manifest's `targetRevision` equals the Stage 1 record, so an unchanged prefilled manifest stops the play. | Bumped three manifests. | Same as O2. | guide |
| <a id="o4"></a>O4 | before 4 | The sandbox was meant to be empty, but a half-broken 4.0 install from 4 Dec was still running: crash-looping PDF export, users-roles and gateway pods, and tier-2 gateways, EDCs and signer stuck in Init for 14–19 h. | Team decision: removed all 22 Argo CD apps, the five namespaces, leftover webhooks and operator resources; reinstalled. | Hand out clean clusters. | env |
| <a id="o5"></a>O5 | 4 | `common01` stays in sync status **Unknown**: Argo CD can't fetch `https://helm.elastic.co/index.yaml` (**403**). From the cluster, `helm.elastic.co` and `artifacts.elastic.co` always answer 403; from the jump host they answer 200. Also the cause of the Unknown status in the 4 Dec install. See [R1](#4-root-cause-why-elastic-downloads-failed-r1). | Pulled both ECK charts on the jump host and served them from an in-cluster nginx; set `monitoring.operator.repo_URL` in the Common deployer values. Checksums match. | Organisers: mirror or allow-list. Guide: document `monitoring.operator.repo_URL` for blocked or air-gapped clusters. | env, guide |
| <a id="o6"></a>O6 | 4 | The cluster lost a node. The pre-installed ingress controller was rescheduled from a template that a platform update (Rancher Fleet) had changed that morning, with a malformed image path (`registry.k8s.io/` prefixed to the real registry path). The pull failed, and **every public URL was down**. In-cluster calls to public host names then fail with `operation not permitted` (no ready backend), so `openbao-config` failed too. | With the team's OK: `kubectl -n ingress-nginx rollout undo deploy/ingress-nginx-controller --to-revision=2`. Fleet restores the broken template, but the working pod stays up. Fragile until the bundle is fixed. | Organisers: fix the image value in the Fleet bundle. | env, blocking |
| <a id="o7"></a>O7 | 4 | Kafka and the Notification Service hang: `vault-agent-init` gets `403` on `auth/kubernetes/login` because it logged in before `openbao-config` created the role, then backs off for minutes. | Restarted the pods (the guide's "OpenBao remains sealed" step 3). | Guide: also restart when `openbao-config` finished late. Chart: retry faster, or order Kafka after `openbao-config`. | guide, chart |
| <a id="o8"></a>O8 | 4 | Elastic image pulls from `docker.elastic.co` fail at random (`failed to fetch anonymous token … i/o timeout`) and cost about 40 minutes. See [R1](#4-root-cause-why-elastic-downloads-failed-r1). | Pulled the identical official images from Docker Hub (`docker.io/elastic/*`) through Helm parameters on the Argo CD apps. | Organisers: proxy Elastic through their Nexus. Chart: expose image registry overrides in the deployer values; `imagePullPolicy: IfNotPresent` for versioned tags. | env, chart |
| <a id="o9"></a>O9 | 4 | The Kibana PDF export DaemonSet (`eck-monitoring` 0.9.7) crash-loops on every node: its start-up script runs an **unpinned** `pip install playwright` and `playwright install`, which wants a browser build that `cdn.playwright.dev` refuses (403). The base image already contains matching browsers. The template has no enable flag. | Disabled with a `nodeSelector` that matches no node, plus `ignoreDifferences` on the Argo CD app. | Pin `playwright==1.52.0` to match the base image, skip `playwright install`, add `kibanaPdfExport.enabled`. | chart |
| <a id="o10"></a>O10 | 7 | The Authority realm seeds 15 test users (notary `m.t`, schema admin, Kibana users, …) with **hashed passwords only**. Neither the guide nor the chart gives the passwords, so "sign in as a test user" (Stage 7) and "the notary approves" (Stage 9) can't be done as written. | Set a demo password through the Keycloak admin API, stored in a Kubernetes Secret. | Document the test users and roles; generate their passwords into a Secret or OpenBao on install. | guide, chart |
| <a id="o11"></a>O11 | 7 | Security finding in the Authority's Keycloak client configuration. Details withheld; filed as a confidential GitLab issue. | – | – | security |
| <a id="o12"></a>O12 | 7 | Sign-in URLs are easy to get wrong: inside the cluster Keycloak serves at `/` (`/auth` is only on the Tier 1 gateway), and `/onboarding` uses the separate **onboarding** realm for applicants, where test users get "Invalid username or password". The guide only says so in Stage 9.4. | Signed in at `/identity-provider/onboarding-requests`. | One sentence in Stage 7 on which URL and realm to use. | guide |
| <a id="o13"></a>O13 | 8 | "Prepare Garage storage" says "create the required bucket" without naming any. The OpenBao EDC secrets hold placeholders only. Garage signs with region **`us-east-1`** (region `garage` gives `AuthorizationHeaderMalformed`). The Garage UI login isn't documented. | Garage CLI in the pod: one key per component with owner rights on its own bucket (`consumer01-edc`, `dataprovider01-edc`, `dagster-workflow-bucket`), the EDC keys also with `--create-bucket`; written to OpenBao with `bao kv patch`. | Name the buckets, key permissions and region; add the CLI commands. | guide |
| <a id="o14"></a>O14 | 8 | **High** security finding in the OpenBao configuration. Details withheld; filed as a confidential GitLab issue. | – | – | security, high |
| <a id="o15"></a>O15 | 8 | The first Stage 8 run fails right after applying: `applications.argoproj.io "consumer01" not found`, because the deployer needs about 30 s to render it. A rerun passes. | Rerun. | `retries`/`until` on the child Application lookups (`install.yml`, "List Consumer child chart revisions"). | ansible |
| <a id="o16"></a>O16 | 8 | In the Data Provider example, `extraValues.crossplane.enabled: true` renders a **second** top-level `crossplane:` key. The last key wins, so the Kafka and Gitea credentials that Ansible injects vanish, and `infrastructure-deps` shows ComparisonError (`b64enc` of nil). | Removed the flag (the chart default is already `true`) and reran. | Merge `extraValues` into the existing map, or drop the flag from the example. | chart |
| <a id="o17"></a>O17 | 8 | Crossplane 1.16.2 can't start: `xpkg.upbound.io` answers **403** to the cluster, same pattern as Elastic. | `image.repository=docker.io/crossplane/crossplane`. | Mirror the image, or set the repository in the `provider-infrastructure` values. | env, chart |
| <a id="o18"></a>O18 | 8 | Every published Crossplane configuration package of `infrastructure-crossplane-utils` (tags 2.1.8, 3.1.3, 3.3.2) contains the Composition `ionos-enterprise-server` with **no resources and no pipeline**. Crossplane rejects it, and the Configuration stays unhealthy. The file in git (tag `v2.1.8`) is fine; the build drops the field. IONOS provisioning through Crossplane can't work in 4.0 as published. | Applied the XRDs and the Composition from git tag `v2.1.8` by hand. | Rebuild the package; add a CI check that the package equals the git source. | release, high |
| <a id="o19"></a>O19 | 8 | 4 of 7 Filebeat pods per participant stay Pending (`Insufficient cpu`). Five Beat DaemonSets each request CPU on every node; the autoscaler adds nodes, but DaemonSet pods can't move. | `filebeat.resources.requests.cpu=2m` on both participant monitoring apps; Filebeat 7/7. | Lower the requests, or one Filebeat per node for all namespaces. | chart |
| <a id="o20"></a>O20 | 9 | The participant example onboarder `a.w` also has only a hashed password. The onboarding realm allows self-registration without email verification; its password policy (10+ characters, upper, lower, special) isn't in the guide. | Demo password for `a.w`. | Say how test users get their passwords, and state the applicant password policy. | guide |
| <a id="o21"></a>O21 | 9.1 | **No onboarding procedure templates** exist after install. The applicant only sees "The onboarding application has not been configured yet". API details: `POST` with `identityAttributes` returns 201 but ignores them (a separate `PUT …/identityAttributes` is needed); `mimeType` must be an object from `/v1/mimeTypes`. | Created Consumer and Data Provider templates through the API, each with one mandatory PDF. | Seed default templates on install; name the missing template in the message; reject unknown fields. | product, guide |
| <a id="o22"></a>O22 | 9.7 | Browser automation tools may refuse to upload `.pem` files, even though the credential file holds only public certificates. | A person picked the file. | For automated end-to-end tests, install the credential through the API. | note |
| <a id="o23"></a>O23 | 10 | The guide's OpenBao role table lists `provisioner-role` and policy `provisioner-secrets`. Neither exists in 4.0, and nothing in the 4.0 charts uses them; the workloads use `eso-role` and `dev01-role`. | – | Make the role table release-specific. | guide |
| <a id="o24"></a>O24 | 10 | `infrastructure-deps` is Degraded because the Flux source `data-repo` doesn't exist in Gitea before the first provisioning. The guide doesn't name this cause. Argo CD keeps showing the old message even when the source is Ready (see O34). | Created `management-repo`, `data-repo` and `eso-repo` the way the gitops workflow does on its first run. | Name the expected error, or create the repositories at install. | guide |
| <a id="o25"></a>O25 | 11 | All 13 Simpl alert rules (cluster health, CPU, disk, JVM, healthcheck, HTTP status, onboarding request, …) are **disabled** after install. Two show "Failed" with a run date carried over from the export. No rule covers data-access abuse. On the `basic` licence only the Index and Server log connectors work. | Enabled all 13; they run without errors. Added 6 breach rules ([R2](#5-kibana-dashboards-and-alerts-for-data-sharing-and-audit-r2)). | Ship them enabled, or list the required set. | release, guide |
| <a id="o26"></a>O26 | 11 | 6 of 46 Heartbeat monitors are always down, all for the Data Provider: wrong ports, host names and service names (`infrastructure-argo-cd-server`, `infrastructure-be`, `schema-manager-fe`, `creation-wizard-api`, `sdtool-validation`, `simpl-edc-service`). That keeps the Healthcheck rule firing. | Patched the 6 targets on the Beat resource; 46/46 up. | Align the targets in `provider-monitoring-chart` with the 4.0 service names and ports. | release |
| <a id="o27"></a>O27 | 4, 12 | `rollover-job` loops forever waiting for ILM policy `metricbeat-ilm`, which is never created: Metricbeat's config has no `setup.ilm.policy_name`, so it creates `metricbeat`. Common Components never become Healthy, so Gate 12 can't literally pass on 4.0. | Created `metricbeat-ilm` from the chart's own ConfigMap; the job completed and `common01` turned Healthy. | Set the policy name in the Metricbeat config, or fix the script. Reference the Stage 4 exception in Gate 12. | release, guide |
| <a id="o28"></a>O28 | 12 | The guide says "open the inbox using the ingress URL", but the Mailpit inbox needs basic auth: user in `ui.htpasswd`, password in `ui` of `mailpit-secrets`. | – | Add the `kubectl get secret mailpit-secrets …` line. | guide |
| <a id="o29"></a>O29 | 13 | "Validate deployed chart revisions and sync status" fails although all versions match Stage 1, because `common01` is OutOfSync from our documented image overrides. The play stops before the Stage 13 prompt. | Accepted. | Report version match and sync drift separately, or allow recorded overrides. | ansible |
| <a id="o30"></a>O30 | 13 | Lower-severity security finding on a Tier 1 gateway route. Details withheld; filed as a confidential GitLab issue. | – | – | security, low |
| <a id="o31"></a>O31 | 13 | The Data Provider EDC runs with **`InMemoryVault`** ("not suitable for production"). Its S3 keys come from the rendered config, not from OpenBao. | – | Document the EDC vault mode for 4.0; check that S3 transfers use the Garage keys. | release, to check |
| <a id="o32"></a>O32 | fix round | `infrastructure-be` 2.0.4 answers **500** for every unknown path (`/`, `/actuator/health`, `/status`); only `/v3/api-docs` answers 200. No readiness or liveness probe. | Heartbeat checks `/v3/api-docs`. | 404 for unknown routes, a health endpoint, probes. | product |
| <a id="o33"></a>O33 | fix round | Lower-severity security finding in upstream documentation. Details withheld; filed as a confidential GitLab issue. | – | – | security, low |
| <a id="o34"></a>O34 | fix round | Argo CD's `resource.customizations.ignoreResourceUpdates.all: /status` keeps health stale for status-only changes (Flux sources), even after a hard refresh. | Not changed (shared Argo CD). | Note it in the guide's troubleshooting. | env |
| <a id="o35"></a>O35 | 4, 11 | `eck-monitoring` loads 9 dashboards, but Kibana's home page doesn't link them, and none answers audit questions: who accessed our data, which data is used most, is a participant pulling everything? `business-logs` only appears with the first business event. | Built 4 dashboards from the existing logs ([R2](#5-kibana-dashboards-and-alerts-for-data-sharing-and-audit-r2)). | Link the dashboards in Stage 11; add a dataset or offer ID to business events. | product |
| <a id="o36"></a>O36 | 11 | Participant Keycloak events are parsed less than the Authority's: only `type` is extracted, IP, user and realm stay inside `message`. A rule that filters on `ipAddress` misses every failed participant sign-in; a load run caused 208 failed sign-ins without an alert. | The brute-force rule extracts the fields with ES\|QL `GROK`; it fired right after. | Parse participant Keycloak events like the Authority's. | chart |
| <a id="o37"></a>O37 | 6, 9 | A Secret created with `kubectl apply` also stores its data in the `last-applied-configuration` annotation, readable by anyone who can read the Secret's metadata. Relevant for every password the guide asks operators to put into Secrets. | Recreate with `kubectl create` or `kubectl replace`. | Use `kubectl create secret` in the guide's examples. | note |
| <a id="o38"></a>O38 | 13 | Registering a data offering fails with **500**: the VC issuer only has **placeholder signing identities** for `actor_1` in OpenBao (`<agent>-vc-issuer-service/certificates`, `passwords`, `dids`), so `getCertificateForActor` fails with `Last unit does not have enough valid bits`. No offering, so no catalogue entry, contract or transfer. Same as in 4.1. | A self-signed Ed25519 test identity (PKCS#12, password, `did:key`) for `actor_1` in both participants, VC issuers restarted ([script](fixes/vc-issuer-test-identity-dev01.sh), with a read-only `--check`). | Create the signing identity at install time and document it; clear error instead of a Base64 exception. | release |
| <a id="o39"></a>O39 | 13 | The S3 push transfer is **terminated**: the Provider's data plane gets `AccessDenied: Operation is not allowed for this key` on the Consumer's bucket. With Garage each component has its own key (Stage 8), and the Provider's key has no rights on `<consumer>-edc`. | `garage bucket allow --read --write consumer01-edc --key dataprovider01-edc`. Afterwards the transfer completes. | Say which key writes to the destination bucket and grant it in Stage 8, or pass the Consumer's credentials with the destination address. | guide |
| <a id="o40"></a>O40 | 13 | After the failed signing, SD tooling still publishes a `null` description (422 `unexpected SD type: null`), and the rollback throws a `NullPointerException`. | – | Stop after a failed `sign()`; make the rollback null-safe. | product |
| <a id="o41"></a>O41 | load test | `sd-ui` crashed once with `JavaScript heap out of memory` (limit 500Mi, no `NODE_OPTIONS`), not on the tested path. | – (restarts by itself) | Set `--max-old-space-size` to match the limit; look for a leak. | release |
| <a id="o42"></a>O42 | 6, 9, load test | `authentication-provider` logs expected answers as **ERROR with stack trace**: 1,143 "credential not found" polls of the tier-2 init containers before the credentials exist, and every refused ping (our negative test to `tls.unknown.<domain>`, 816 times in the load test). Error counts stay red and hide real errors. | Read error tables by type and time. | Log expected answers at INFO/WARN without stack traces; back off the polling. | product |
| <a id="o43"></a>O43 | load test | In the second load test (2 → 16 → 40 users, a full data exchange per run) `consumer01/tier2-proxy-0` (`tier2-proxy` 1.6.5) was **OOMKilled** at its 1 GiB limit with 40 users. The proxy creates a new `java.net.http.HttpClient` per proxied call and never closes it: 5,916 of 5,936 threads were idle `HttpClient-N-SelectorManager`, about 8 per test run, and memory doesn't drop when idle. Every participant hits the limit after a few thousand tier-2 calls. | Restart the proxy (Provider's proxy: 887 MiB and 5,936 threads before, 106 MiB and 19 threads after). | One shared `HttpClient`, or close each one. | product |

## 4. Root cause: why Elastic downloads failed (R1)

Measured on 9 Dec, 12:10–12:20 CET, with curl from a pod pinned to each node and from the jump host:

| Destination | From the cluster (one NAT egress IP shared by all nodes) | From the jump host (another OVH IP) |
|---|---|---|
| `helm.elastic.co`, `artifacts.elastic.co` (Google front end) | **403 every time** ("Your client does not have permission") | 200 |
| `docker.elastic.co`, `docker-auth.elastic.co` (one Google Cloud IP) | Mostly 0.1–0.3 s, but **about 1 in 3–6 TCP connects never completes** (SYN unanswered, 20 s timeout) | 0.1 s |
| Docker Hub, GitHub, code.europa.eu, charts.redpanda.com, Zalando, Confluent | 200/401 in 0.1–0.3 s, never failed | 200 |

**Root cause.** Elastic's front end treats the cluster's NAT egress IP differently from other OVH addresses: the Helm and artifact endpoints deny it, and the registry drops part of its new connections, consistent with per-source rate limiting or a reputation rule. It isn't DNS, MTU or a single node: every node shows the same pattern.

**Why a dropped connection costs minutes:**

1. containerd fetches an anonymous token from `docker-auth.elastic.co` for each pull; one timed-out connect fails the whole pull.
2. The kubelet backs off exponentially, up to 5 minutes between attempts.
3. `serializeImagePulls: true` (OVH default): a node pulls one image at a time, so a hanging pull blocks every other pod on that node.
4. `eck-monitoring` sets `imagePullPolicy: Always`, so every restart pulls again.
5. The images are large (Elasticsearch 705 MB, Heartbeat 919 MB, Logstash 471 MB, Kibana 438 MB), and ECK rolls pods one after another.

**Fix on the day:** the identical official images from Docker Hub. **Proper fixes:** the organisers proxy Elastic through their Nexus or get the egress IP allow-listed; the charts expose registry overrides and use `IfNotPresent` for versioned tags.

## 5. Kibana dashboards and alerts for data sharing and audit (R2)

The team asked: *who accessed our data in the last 7 days, which data did we use most, and is a participant trying to download everything?* The shipped dashboards don't answer that, so we built four from the existing `business-logs` and `technical-logs`:

| Dashboard | Answers |
|---|---|
| **Data access audit and breach detection** | Access by participant (origin, user, IP, requests, distinct resources, bytes, denials); most used data by request path; breach signals: request spikes, many distinct resources (scraping), denied 401/403 (probing), off-hours access, bytes per hour. Traffic-light colours on the breach panels. |
| **Data sharing overview** | Business events, failed exchanges, flows from origin to destination with latency, errors of the data-exchange components |
| **Audit – identity and access** | Keycloak sign-ins and failures by user, IP, realm and client |
| **Audit – onboarding and participant lifecycle** | Calls and errors of onboarding, identity provider, users-roles, security attributes and authentication provider |

Six alert rules (Elasticsearch query rules in ES|QL mode, one alert per participant) write to their own index, which feeds a panel on the audit dashboard:

| Rule | Fires when, per participant | Window |
|---|---|---|
| Request spike | more than 300 requests | 1 h |
| Scraping | more than 25 distinct resources | 1 h |
| Probing | more than 10 answers with 401/403 | 15 min |
| Bulk download | more than 500 MB delivered | 1 h |
| Off-hours access | more than 20 requests between 22:00 and 06:00 UTC | 1 h |
| Failed sign-ins | more than 5 Keycloak errors from one IP | 15 min |

The failed sign-ins rule fired for real during a load run (208 failed sign-ins in 3 minutes, see [O36](#o36)). **Limits:** on the `basic` licence alerts only land in Kibana and the index (no mail or webhook); the thresholds are absolute; business events carry no dataset or offer ID, so "most used data" groups by request path.

**Files:** [kibana/](kibana/): `build_dashboards.py` writes `simpl-dashboards.ndjson` (21 saved objects: 4 dashboards, 7 saved searches, 2 data views, 8 tags; import with *Stack Management → Saved objects*), `build_alert_rules.py` writes `install-alert-rules.sh` (needs `ELASTIC_PASSWORD`). Screenshots of the dashboards and alert rules: [kibana/README.md](kibana/README.md).

## 6. Bruno tests and load tests for 4.0 (R3)

- We derived a 4.0 Bruno collection from our [4.1 collection](../testing.md): the same test folders 00–11, plus two load folders (data exchange, catalogue search), with one environment for the public host names and one for in-cluster service addresses.
- A small runner starts an indexed Kubernetes Job in its own namespace; each pod runs the Bruno CLI against the Tier 1 gateways inside the cluster. Credentials stay in a Secret inside the cluster.
- **Results:** before onboarding 38/53 requests passed; after Stage 9, **45/53**, including Provider ↔ Consumer pings over tier-2 mutual TLS. After the participant test users got their passwords (16:05 CET), the data exchange works end to end:
  - Folders 00–05, 09 and 12: **61/63 requests, 130/134 tests** per pass.
  - 06-Data-exchange: **24/24 requests, 50/50 tests**: the offering is signed and published, found, the contract is FINALIZED and the transfer COMPLETED into the Consumer's bucket.
  - Together: **85/87 requests, 180/184 tests**. The two failing requests are the participant details of the Provider and the Consumer: `/authApi/tier1/v2/participant` answers 403 for the onboarder `a.w` (ONBOARDER_M); in 4.0 it probably needs another role.
  - Not run yet with the new passwords: folders 07, 08, 10, 11 and 13. Folder 11's consent part needs `d.c`, who exists only in the Authority realm.
- **Load test** (9 Dec, 15:27–16:16 CET, the identity, onboarding and tier-2 folders, 53 requests per run, inside the cluster):

  | Phase | Virtual users (pods) | Duration | Runs | Requests passing per run | Simpl HTTP time per run (median, p95) | Wall time per run (median, p95) |
  |---|---|---|---|---|---|---|
  | Baseline | 2 | 10 min | 116 | 51/53 | 3.8 s, 5.4 s | 10.2 s, 11.9 s |
  | Load | 8 | 15 min | 470 | 51/53 | 3.5 s, 4.9 s | 15.2 s, 16.8 s |
  | Stress | 16 | stopped after 7.5 min by the watchdog | none reported | – | – | – |

  - **Bottleneck: our own load generator.** All Bruno pods landed on one node (they requested only 0.1 CPU); that node ran at 94 % with 8 users and 101 % with 16, while the other six nodes stayed below 20 %. Throughput hit a ceiling of about 28 requests per second at both 8 and 16 users. Fixed in `run-load.sh`: 0.5 CPU per pod and a topology spread over all nodes.
  - **Simpl had headroom.** Server-side latency did not grow (0.7–1.4× per endpoint family). No Simpl container exceeded 43 % of its CPU limit; the tightest were the Authority's `authentication-provider` (205 of 500 millicores) and the shared PostgreSQL (213 of 500). By linear extrapolation these two reach their limits first, at about 70–80 requests per second.
  - **Fan-out:** each external request causes about 16 internal calls, mostly authorisation lookups at `authentication-provider` and `users-roles`.
  - **Slowest calls:** Keycloak password logins (p95 up to 750 ms) and tier-2 pings between agents (p95 750 ms, max 1.6 s); everything else stays below 100 ms (p50).
  - The two failing requests are the same test in every run (the Provider's participant details), not load errors.
  - In that hour Kibana counted 726,832 API calls, 2,538 sign-ins and 5,020 requests from the test user; the request-spike rule fired.
  - **The 16-user stress phase was stopped by our watchdog** at 16:16 CET. At 16:01, two operators on the saturated node (`crossplane-rbac-manager` and the Argo Events controller of the Data Provider) lost their leader election and restarted. The second run showed this is an hourly API server or etcd stall, not our load (see below). The 40-user peak did not run, so Simpl's own limit was not reached. Next run: the spread generator, stress (16) to peak (40).
- **Second stress run** (9 Dec, 16:31–16:57 CET; the generator now spread over all nodes; folders 00–05, 09 and **12-Load-data-exchange**, so every run does a real data exchange: search, offering, contract, S3 transfer; full report: [second load and stress report](load/load-stress-report-20261209-run2.md)):

  | Phase | Virtual users | Duration | Runs | Requests/s | Run time (median, p95) |
  |---|---|---|---|---|---|
  | Baseline | 2 | 5 min | 26 | 5.5 | 23.9 s, 28.1 s |
  | Stress | 16 | 10 min | 348 | 37.0 | 28.0 s, 32.3 s |
  | Peak | 40 | stopped after 7.5 min | lost with the deleted jobs | – | – |

  - **New finding: `tier2-proxy` leaks threads and is OOMKilled.** At 16:56 CET, with 40 users, `consumer01/tier2-proxy-0` (`iaa/tier2-proxy:1.6.5`) was OOMKilled at its 1 GiB limit. A thread dump of the Provider's proxy showed 5,916 of 5,936 threads as idle `HttpClient-N-SelectorManager`: the proxy creates a new `java.net.http.HttpClient` for each proxied call and never closes or reuses it. Memory grows with every tier-2 call and does not drop when idle (the Provider's proxy stayed at 887 of 1,024 MiB after 14 idle minutes), so any long-running participant hits the limit after roughly 7,000 tier-2 calls. Fix: one shared `HttpClient`, or close it (`AutoCloseable` since Java 21). See [O43](#o43), filed as [tier-2-proxy#6](https://code.europa.eu/simpl/simpl-open/security/access-control-and-trust/supporting-security-services/gateway/tier-2-proxy/-/issues/6).
  - **The predicted CPU limit was confirmed:** at 40 users the Authority's `authentication-provider` (435 of 500 millicores) and PostgreSQL (436 of 500) ran at 87 % of their limits, and throughput hardly grew (2.5× the users, about 1.6× the internal calls). Next steps: more CPU for both, and less fan-out (about 16 internal calls per external request, mostly at `authentication-provider` and `users-roles`).
  - Latency stayed good up to 16 users: server-side 1.1–2.0× the baseline; catalogue search 283 ms on average, Keycloak logins 130–200 ms.
  - Failures under load: only the two known 403s (participant details for `a.w`). The `tls.unknown…` ping in the logs is our own negative test (05-Refusals/06), not a fault.
  - The `crossplane-rbac-manager` restarted again at 17:01, four minutes after the load stopped, at 11 % node CPU: an hourly API server or etcd stall, not our load.
- **Data exchange, 9 Dec, 16:37 CET:** after the workarounds for [O38](#o38) and [O39](#o39), folder `06-Data-exchange` passes end to end: 1/1 run, **24/24 requests, 50/50 tests**; the offering is signed, published and found, the contract agreed and the transfer COMPLETED. Before: 31/50 tests, stuck at signing.
- **Files:** the 4.0 collection with the load runner is in [bruno-4.0/](bruno-4.0/) (without `.env`; `tools/sync-secrets.sh` fills it from the cluster), the reports of the [first](load/load-stress-report-20261209.md) and the [second](load/load-stress-report-20261209-run2.md) load test in `load/`.
- 4.0 compared with 4.1: the same Tier 1 front doors, realms and component families; S3 is the in-cluster Garage; Keycloak issues the public issuer even for in-cluster logins.

## 7. GitLab issues and fixes

> These are the **4.0** issues. For 4.1 on the MacBook and STACKIT, and which of these are still true for 4.1, see [Simpl-Open 4.1: all issues and changes](../simpl-4.1-issues.md).

Group 1 filed **24 issues** on code.europa.eu on 9 Dec 2026: 18 at 15:14–15:25 CET, 5 at 17:14–17:16 CET and 1 at 17:23 CET. Every title starts with `[SIMPL Hackathon Group 1]`. Labels could not be set (only project members can). The four security issues are **confidential**: only project members see them, and the link answers 404 for everyone else.

| # | Issue | Topic | Findings | Fix |
|---|---|---|---|---|
| 1 | [infrastructure-crossplane-utils#2](https://code.europa.eu/simpl/simpl-open/infrastructure/provisioning/infrastructure-provisioning/infrastructure-crossplane/infrastructure-crossplane-utils/-/issues/2) | Crossplane configuration package published without the Composition resources | [O18](#o18) | open |
| 2 | [openbao-chart#4](https://code.europa.eu/simpl/simpl-open/security/access-control-and-trust/encryption/openbao/openbao-chart/-/issues/4) | Security, high (confidential) | [O14](#o14) | open |
| 3 | [eck-monitoring-chart#8](https://code.europa.eu/simpl/simpl-open/administration/observability/logging/eck-monitoring/eck-monitoring-chart/-/issues/8) | rollover-job loops: Metricbeat never creates `metricbeat-ilm` | [O27](#o27) | fixed upstream since v1.2.0; 4.0 pins 0.9.7 |
| 4 | [eck-monitoring-chart#9](https://code.europa.eu/simpl/simpl-open/administration/observability/logging/eck-monitoring/eck-monitoring-chart/-/issues/9) | Heartbeat monitors for the Data Provider point at wrong hosts and ports | [O26](#o26) | 3 targets fixed in v1.5.0; [patch](fixes/eck-monitoring-chart__heartbeat-dataprovider-targets.patch) for the other 3 |
| 5 | [eck-monitoring-chart#10](https://code.europa.eu/simpl/simpl-open/administration/observability/logging/eck-monitoring/eck-monitoring-chart/-/issues/10) | All 13 Kibana alert rules are disabled after installation | [O25](#o25) | fixed upstream since v1.0.0 |
| 6 | [eck-monitoring-chart#11](https://code.europa.eu/simpl/simpl-open/administration/observability/logging/eck-monitoring/eck-monitoring-chart/-/issues/11) | kibana-pdf-export crash-loops: unpinned Playwright | [O9](#o9) | PDF export removed in v1.2.0 |
| 7 | [data-provider-agent-chart#16](https://code.europa.eu/simpl/simpl-open/cross-cutting/agents/data-provider-agent-chart/-/issues/16) | Participant Filebeat requests too much CPU per node | [O19](#o19) | 50m since monitoring chart v1.3.0; workaround `resourcePreset: low` |
| 8 | [authority-iaa-chart#7](https://code.europa.eu/simpl/simpl-open/cross-cutting/agents/agent-iaa/authority-iaa-chart/-/issues/7) | Security (confidential) | [O11](#o11) | open |
| 9 | [authority-iaa-chart#8](https://code.europa.eu/simpl/simpl-open/cross-cutting/agents/agent-iaa/authority-iaa-chart/-/issues/8) | Seeded test users have hashed passwords only | [O10](#o10), [O20](#o20) | open |
| 10 | [onboarding-be#4](https://code.europa.eu/simpl/simpl-open/governance/participant-management/onboarding/onboarding/onboarding-be/-/issues/4) | Fresh install has no onboarding procedure templates | [O21](#o21) | open |
| 11 | [infrastructure-be#2](https://code.europa.eu/simpl/simpl-open/infrastructure/provisioning/infrastructure-provisioning/infrastructure-provisioning/infrastructure-be/-/issues/2) | infrastructure-be answers 500 for unknown routes, no health endpoint | [O32](#o32) | open |
| 12 | [infrastructure-crossplane-utils#3](https://code.europa.eu/simpl/simpl-open/infrastructure/provisioning/infrastructure-provisioning/infrastructure-crossplane/infrastructure-crossplane-utils/-/issues/3) | Security, low (confidential) | [O33](#o33) | open |
| 13 | [authentication-provider-be#5](https://code.europa.eu/simpl/simpl-open/security/access-control-and-trust/authentication-provider-federation/authentication-provider/authentication-provider-be/-/issues/5) | Security, low (confidential) | [O30](#o30) | open |
| 14 | [provider-infrastructure-chart#3](https://code.europa.eu/simpl/simpl-open/infrastructure/provisioning/infrastructure-provisioning/infrastructure-provisioning/provider-infrastructure-chart/-/issues/3) | `extraValues.crossplane.enabled` renders a duplicate key and drops credentials | [O16](#o16) | [patch](fixes/data-provider-agent-chart__infrastructure-extravalues-duplicate-key.patch) (the template lives in `data-provider-agent-chart`) |
| 15 | [installation-guide#5](https://code.europa.eu/simpl/simpl-open/cross-cutting/documentation/installation-guide/-/issues/5) | Ansible runbook: Stage 8 race, Stage 13 drift check, `expected_context`, stale manifests | [O1](#o1), [O2](#o2), [O3](#o3), [O15](#o15), [O29](#o29) | [patch](fixes/installation-guide__ansible-runbook-robustness.patch) |
| 16 | [installation-guide#6](https://code.europa.eu/simpl/simpl-open/cross-cutting/documentation/installation-guide/-/issues/6) | Installation guide (4.0, Ansible): gaps in Stages 4, 7, 8, 9, 10, 11 and 12 | [O7](#o7), [O12](#o12), [O13](#o13), [O23](#o23), [O24](#o24), [O28](#o28) | [patch](fixes/installation-guide__ansible-guide-gaps.patch) for 5 of 10 gaps |
| 17 | [installation-guide#7](https://code.europa.eu/simpl/simpl-open/cross-cutting/documentation/installation-guide/-/issues/7) | OVH hackathon clusters: broken ingress image, blocked registries and chart repositories (for the organisers) | [O4](#o4), [O5](#o5), [O6](#o6), [O8](#o8), [O17](#o17) | organisers |
| 18 | [data-provider-agent-chart#17](https://code.europa.eu/simpl/simpl-open/cross-cutting/agents/data-provider-agent-chart/-/issues/17) | simpl-edc starts with `InMemoryVault` (question) | [O31](#o31) | open |
| 19 | [data-provider-agent-chart#18](https://code.europa.eu/simpl/simpl-open/cross-cutting/agents/data-provider-agent-chart/-/issues/18) | VC issuer has only placeholder signing identities | [O38](#o38) | workaround: [script](fixes/vc-issuer-test-identity-dev01.sh) |
| 20 | [installation-guide#14](https://code.europa.eu/simpl/simpl-open/cross-cutting/documentation/installation-guide/-/issues/14) | Push transfer: the Provider's S3 key has no rights on the Consumer's bucket | [O39](#o39) | workaround: `garage bucket allow` |
| 21 | [sd-tooling-be#6](https://code.europa.eu/simpl/simpl-open/governance/resource-management/metadata-description/resource-description-tooling/sd-tooling-be/-/issues/6) | Publishes after a failed signing; rollback NullPointerException | [O40](#o40) | open |
| 22 | [data-provider-agent-chart#19](https://code.europa.eu/simpl/simpl-open/cross-cutting/agents/data-provider-agent-chart/-/issues/19) | `sd-ui` out of memory | [O41](#o41) | open |
| 23 | [authentication-provider-be#6](https://code.europa.eu/simpl/simpl-open/security/access-control-and-trust/authentication-provider-federation/authentication-provider/authentication-provider-be/-/issues/6) | Expected answers logged as ERROR with stack trace | [O42](#o42) | open |
| 24 | [tier-2-proxy#6](https://code.europa.eu/simpl/simpl-open/security/access-control-and-trust/supporting-security-services/gateway/tier-2-proxy/-/issues/6) | tier2-proxy leaks one HttpClient per call until OOMKilled | [O43](#o43) | workaround: restart |

Issue 17 went to the installation guide because the organisers have no tracker of their own; issue 18 went to the agent chart because the account can't open issues in `simpl-edc`.

**Fixes:** the filing account can't fork or open merge requests, so the four fixes are published as patch files in [fixes/](fixes/README.md), with what each was tested with. Four more issues are already fixed in newer upstream chart versions that 4.0 doesn't use yet.

**Pull requests in this mirror on 9 Dec:** [#70](https://github.com/ma3u/simpl-installation-guide/pull/70) sandbox access, [#71](https://github.com/ma3u/simpl-installation-guide/pull/71)–[#73](https://github.com/ma3u/simpl-installation-guide/pull/73) the OVHcloud slide of the deck, [#74](https://github.com/ma3u/simpl-installation-guide/pull/74) this page, [#75](https://github.com/ma3u/simpl-installation-guide/pull/75) the issues and fixes, [#76](https://github.com/ma3u/simpl-installation-guide/pull/76) the deck slide on Bruno tests, Kibana dashboards, alerts and load tests, [#77](https://github.com/ma3u/simpl-installation-guide/pull/77) this list, [#78](https://github.com/ma3u/simpl-installation-guide/pull/78) the contribution plan's progress, [#79](https://github.com/ma3u/simpl-installation-guide/pull/79) the deck in its new order (OVH first, contributions, Group 1) and the stress-test results, [#80](https://github.com/ma3u/simpl-installation-guide/pull/80) the team's voices, [#81](https://github.com/ma3u/simpl-installation-guide/pull/81) the data exchange, more issues, dashboards and the 4.0 Bruno collection, and [#82](https://github.com/ma3u/simpl-installation-guide/pull/82) the deck's OVH roles, tests and stress results.
