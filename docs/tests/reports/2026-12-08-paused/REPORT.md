# Test report 2026-12-08-paused

All tests of the Bruno collection **SIMPL** (167 requests incl. poll rounds, 335 tests) and an endpoint check of every public Ingress, run against the local lab and the STACKIT install with the same collection and [`tests/run-all.sh`](../../run-all.sh). Secrets are redacted in all files of this folder.

## Summary

| Target | Started (UTC) | Duration | Requests passed | Tests passed | Core 00–05 | Data exchange 06 | Management & negative 07–11 | Endpoints (valid cert / reachable) | Bruno report |
|---|---|---|---|---|---|---|---|---|---|
| Local lab (kind on OrbStack, `simpl.test`) | 2026-12-08T08:47:48Z | 757 s | 167/167 ✅ | 335/335 ✅ | **64/64** ✅ | 50/50 ✅ | 221/221 ✅ | 32/32 ✅ / 32/32 ✅ (UIs up) | [A HTML](local-A.html) · [A JUnit](local-A.xml) · [B HTML](local-B.html) · [B JUnit](local-B.xml) · [log](local.log) |

**Legend:** ✅ passed · ❌ failed · 🟡 partly passed · ⏸ failed only because the services are paused on purpose (local lab, memory).

**Local endpoints:** checked twice. After the Bruno run the data services' web UIs (schema and vocabulary manager, catalogue UIs, SD UI, files, Gitea, OAuth client, Superset) are resumed on their own and every endpoint must answer (column "web UIs up", the number in the summary). Then the lab is back in its default state with the data services paused, and those UIs answer 503: ⏸, not a failure (column "after restore").

**Local lab in two phases** (`PHASES=1`, [`tests/local-phases.sh`](../../local-phases.sh)), because the laptop VM can't run the IAA core and the data services at once: phase A: folders 00–05 and 07–09 with the data services paused; phase B: folders 01, 06, 10, 11 with the data services up and onboarding-be and Apprise held at 0 (EJBCA stays up: tier-2 mTLS between the participants needs it). Results merged; the lab is restored afterwards. Log: [local-phases.log](local-phases.log).

**Reading it:** folders 00–05 (platform, logins, Authority, applicant, tier-2 trust, refusals) must be green. Folder 06 publishes a data offering as the Provider, finds it as the Consumer, negotiates a contract and transfers a sample object S3 to S3 (Simpl-Open 4.1 flow; run `local-lab/33-data-exchange-prereqs.sh` once per install). In the local lab its data services are paused on purpose (see [Failures](#failures-and-causes)). Folders 07–11 add the management APIs and negative cases of the official suites: users and roles, identity attributes (each creates a test object and deletes it in the same run), public credential endpoints, catalogue and contract refusals (10 needs the data services), consent management and quality scoring.

## Results per folder

| Folder | local: requests | local: tests |
|---|---|---|
| 00-Preflight | 5/5 ✅ | 9/9 ✅ |
| 01-Tokens | 5/5 ✅ | 15/15 ✅ |
| 02-Governance-Authority | 6/6 ✅ | 16/16 ✅ |
| 03-Applicant | 2/2 ✅ | 4/4 ✅ |
| 04-Trust | 6/6 ✅ | 14/14 ✅ |
| 05-Refusals | 6/6 ✅ | 6/6 ✅ |
| 06-Data-exchange | 25/25 ✅ | 50/50 ✅ |
| 07-Users-and-roles | 28/28 ✅ | 50/50 ✅ |
| 08-Identity-attributes | 30/30 ✅ | 60/60 ✅ |
| 09-Credentials | 23/23 ✅ | 51/51 ✅ |
| 10-Catalogue-and-contract-negative | 19/19 ✅ | 35/35 ✅ |
| 11-Consent-and-quality | 12/12 ✅ | 25/25 ✅ |

## Failures and causes

### Local lab (kind on OrbStack, `simpl.test`)

✅ None.

## Endpoints

Every host of every Ingress, called from this Mac: DNS answer, certificate verified by curl against the system trust store (Let's Encrypt on STACKIT, the lab CA in the keychain locally), HTTP status of the Ingress path. 401/302/307 are logins or redirects (the service is up); 503 means no ready backend.

### Local lab (kind on OrbStack, `simpl.test`)

| Namespace | URL | IP | HTTP, web UIs up | HTTP, after restore | Certificate |
|---|---|---|---|---|---|
| argocd | https://argocd.simpl.test/ | 127.0.0.1 | 200 ✅ | 200 ✅ | cert-ok ✅ |
| authority | https://authority.be.authority.simpl.test/ | 127.0.0.1 | 401 ✅ | 401 ✅ | cert-ok ✅ |
| authority | https://authority.fe.authority.simpl.test/ | 127.0.0.1 | 200 ✅ | 200 ✅ | cert-ok ✅ |
| authority | https://authority.fe.authority.simpl.test/identity-provider | 127.0.0.1 | 200 ✅ | 200 ✅ | cert-ok ✅ |
| authority | https://authority.fe.authority.simpl.test/onboarding | 127.0.0.1 | 200 ✅ | 200 ✅ | cert-ok ✅ |
| authority | https://authority.fe.authority.simpl.test/participant-utility | 127.0.0.1 | 200 ✅ | 200 ✅ | cert-ok ✅ |
| authority | https://authority.fe.authority.simpl.test/sap | 127.0.0.1 | 200 ✅ | 200 ✅ | cert-ok ✅ |
| authority | https://authority.fe.authority.simpl.test/users-roles | 127.0.0.1 | 200 ✅ | 200 ✅ | cert-ok ✅ |
| authority | https://quality-scoring-service.authority.simpl.test/v1 | 127.0.0.1 | 404 ✅ | 404 ✅ | cert-ok ✅ |
| authority | https://schema-manager-fe.authority.simpl.test/ | 127.0.0.1 | 200 ✅ | 504 ⏸ | cert-ok ✅ |
| authority | https://vocabulary-manager.authority.simpl.test/v1 | 127.0.0.1 | 500 ✅ | 503 ⏸ | cert-ok ✅ |
| common | kafka-bootstrap.common.simpl.test | 127.0.0.1 | passthrough ✅ | passthrough ✅ | tls-ok ✅ |
| common | kafka0.common.simpl.test | 127.0.0.1 | passthrough ✅ | passthrough ✅ | tls-ok ✅ |
| common | https://mailpit.common.simpl.test/ | 127.0.0.1 | 401 ✅ | 401 ✅ | cert-ok ✅ |
| common | https://redpanda.common.simpl.test/ | 127.0.0.1 | 401 ✅ | 401 ✅ | cert-ok ✅ |
| common | https://secrets.common.simpl.test/ | 127.0.0.1 | 307 ✅ | 307 ✅ | cert-ok ✅ |
| consumer | https://catalogue-ui.consumer.simpl.test/ | 127.0.0.1 | 302 ✅ | 503 ⏸ | cert-ok ✅ |
| consumer | https://participant.be.consumer.simpl.test/ | 127.0.0.1 | 401 ✅ | 401 ✅ | cert-ok ✅ |
| consumer | https://participant.fe.consumer.simpl.test/ | 127.0.0.1 | 200 ✅ | 200 ✅ | cert-ok ✅ |
| consumer | https://participant.fe.consumer.simpl.test/participant-utility | 127.0.0.1 | 200 ✅ | 200 ✅ | cert-ok ✅ |
| consumer | https://participant.fe.consumer.simpl.test/users-roles | 127.0.0.1 | 200 ✅ | 200 ✅ | cert-ok ✅ |
| provider | https://catalogue-ui.provider.simpl.test/ | 127.0.0.1 | 302 ✅ | 503 ⏸ | cert-ok ✅ |
| provider | https://files.provider.simpl.test/ | 127.0.0.1 | 403 ✅ | 503 ⏸ | cert-ok ✅ |
| provider | https://gitea.provider.simpl.test/ | 127.0.0.1 | 200 ✅ | 503 ⏸ | cert-ok ✅ |
| provider | https://participant-oauth-client.provider.simpl.test/ | 127.0.0.1 | 302 ✅ | 503 ⏸ | cert-ok ✅ |
| provider | https://participant.be.provider.simpl.test/ | 127.0.0.1 | 401 ✅ | 401 ✅ | cert-ok ✅ |
| provider | https://participant.fe.provider.simpl.test/ | 127.0.0.1 | 200 ✅ | 200 ✅ | cert-ok ✅ |
| provider | https://participant.fe.provider.simpl.test/consent-management | 127.0.0.1 | 200 ✅ | 200 ✅ | cert-ok ✅ |
| provider | https://participant.fe.provider.simpl.test/participant-utility | 127.0.0.1 | 200 ✅ | 200 ✅ | cert-ok ✅ |
| provider | https://participant.fe.provider.simpl.test/users-roles | 127.0.0.1 | 200 ✅ | 200 ✅ | cert-ok ✅ |
| provider | https://sd-ui.provider.simpl.test/ | 127.0.0.1 | 302 ✅ | 503 ⏸ | cert-ok ✅ |
| provider | https://superset.provider.simpl.test/ | 127.0.0.1 | 302 ✅ | 503 ⏸ | cert-ok ✅ |

## Cluster state at test time

### Local lab (kind on OrbStack, `simpl.test`)

```text
# nodes
NAME                  STATUS   ROLES           AGE     VERSION   INTERNAL-IP    EXTERNAL-IP   OS-IMAGE                       KERNEL-VERSION                                CONTAINER-RUNTIME
simpl-control-plane   Ready    control-plane   7d19h   v1.37.0   192.168.97.2   <none>        Debian GNU/Linux 13 (trixie)   7.2.12-orbstack-00394-gbecdd6130068 (arm64)   containerd://2.3.4

# pods per namespace (ready / running / all)
argocd                   5 /   5 /   5
authority               17 /  17 /  17
cert-manager             4 /   4 /   4
common                  12 /  12 /  14
common-vswh              2 /   2 /   2
consumer                11 /  11 /  13
ingress-nginx            1 /   1 /   1
kube-system             10 /  10 /  10
local-path-storage       1 /   1 /   1
metallb-system           2 /   2 /   2
nfs-server               1 /   1 /   1
provider                12 /  12 /  18
s3                       1 /   1 /   2

# pods not ready

# paused data services (local-lab/22-pause-data-services.sh)
provider   deployment/asset-orchestrator                          0  1
provider   deployment/catalogue-ui                                0  1
provider   deployment/contract-dataprovider                       0  1
provider   deployment/dagster-application-template-code-location  0  1
provider   deployment/dagster-daemon                              0  1
provider   deployment/dagster-semaphore-ui                        0  1
provider   deployment/dagster-template-code-location              0  1
provider   deployment/dagster-webserver                           0  2
provider   deployment/edc-connector-adapter                       0  1
provider   deployment/gateway-oauth2-client                       0  1
provider   deployment/orchestration-platform-gitea                0  1
provider   deployment/schema-sync-adapter                         0  1
provider   deployment/sd-creation-wizard-api                      0  1
provider   deployment/sd-ui                                       0  1
provider   deployment/sd-validation                               0  1
provider   deployment/simpl-edc-deployment                        0  1
provider   deployment/simpl-files                                 0  1
provider   deployment/simpl-signing-service                       0  1
provider   deployment/simpl-stubs                                 0  1
provider   deployment/simpl-vc-issuer-service                     0  1
provider   deployment/simpl-wallet-service                        0  1
provider   deployment/superset                                    0  1
provider   deployment/superset-worker                             0
provider   deployment/xfsc-advsearch-be                           0  1
provider   statefulset/orchestration-platform-gitea-act-runner    0  1
provider   statefulset/superset-redis-master                      0  1
consumer   deployment/catalogue-ui                                0  1
consumer   deployment/contract-consumer                           0  1
consumer   deployment/contract-consumption-be                     0  1
consumer   deployment/edc-connector-adapter                       0  1
consumer   deployment/schema-sync-adapter                         0  1
consumer   deployment/sd-validation                               0  1
consumer   deployment/simpl-edc-deployment                        0  1
consumer   deployment/simpl-signing-service                       0  1
consumer   deployment/simpl-stubs                                 0  1
consumer   deployment/simpl-vc-issuer-service                     0  1
consumer   deployment/simpl-wallet-service                        0  1
consumer   deployment/xfsc-advsearch-be                           0  1
authority  deployment/adapter-deployment                          0  1
authority  deployment/quality-scoring-service-deployment          0  1
authority  deployment/schema-manager-ui                           0  1
authority  deployment/simpl-schema-manager-deployment             0  1
authority  deployment/simpl-vocabulary-manager-deployment         0  1
authority  deployment/vocabulary-manager-ui                       0  1
authority  deployment/xsfc-service                                0  1
authority  statefulset/simpl-schema-manager-statefulset           0  1
authority  statefulset/simpl-vocabulary-manager-statefulset       0  1
authority  statefulset/xsfc-neo4j                                 0  1
```

## Run it again

```bash
tests/run-all.sh                    # both targets, writes tests/reports/<date>/
TARGETS=stackit tests/run-all.sh    # one target
OFFICIAL=1 tests/run-all.sh         # plus the official Simpl IAA smoke suite on STACKIT
```

Or in Bruno: open the collection **SIMPL**, pick the environment **simpl-local** or **simpl-stackit**, Runner → Run. `--exclude-tags dataexchange` gives the green core run.
