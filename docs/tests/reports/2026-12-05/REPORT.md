# Test report 2026-12-05

All tests of the Bruno collection **SIMPL** (135 requests incl. poll rounds, 271 tests) and an endpoint check of every public Ingress, run against the local lab and the STACKIT install with the same collection and [`tests/run-all.sh`](../../run-all.sh). Secrets are redacted in all files of this folder.

## Summary

| Target | Started (UTC) | Duration | Requests passed | Tests passed | Core 00–05 | Data exchange 06 | Management & negative 07–11 | Endpoints (valid cert / reachable) | Bruno report |
|---|---|---|---|---|---|---|---|---|---|
| Local lab (kind on OrbStack, `simpl.test`) | 2026-12-05T19:13:25Z | 89 s | 100/133 ⏸ | 209/271 ⏸ | **64/64** ✅ | 22/50 ⏸ | 123/157 ⏸ | 32/32 ✅ / 23/32 ⏸ | [HTML](local.html) · [JUnit](local.xml) · [log](local.log) |
| STACKIT (SKE, `simplhack.runs.onstackit.cloud`) | 2026-12-05T19:13:44Z | 67 s | 135/135 ✅ | 271/271 ✅ | **64/64** ✅ | 50/50 ✅ | 157/157 ✅ | 32/32 ✅ / 32/32 ✅ | [HTML](stackit.html) · [JUnit](stackit.xml) · [log](stackit.log) |

<img src="img/local-summary.jpg" alt="Bruno run dashboard, local" width="400"> <img src="img/stackit-summary.jpg" alt="Bruno run dashboard, stackit" width="400"> <img src="img/stackit-requests.jpg" alt="Bruno run dashboard, STACKIT, requests of folder 06-Data-exchange" width="400">

**Legend:** ✅ passed · ❌ failed · 🟡 partly passed · ⏸ failed only because the services are paused on purpose (local lab, memory).

**Reading it:** folders 00–05 (platform, logins, Authority, applicant, tier-2 trust, refusals) must be green. Folder 06 publishes a data offering as the Provider, finds it as the Consumer, negotiates a contract and transfers a sample object S3 to S3 (Simpl-Open 4.1 flow; run `local-lab/33-data-exchange-prereqs.sh` once per install). In the local lab its data services are paused on purpose (see [Failures](#failures-and-causes)). Folders 07–11 add the management APIs and negative cases of the official suites: users and roles, identity attributes (each creates a test object and deletes it in the same run), public credential endpoints, catalogue and contract refusals (10 needs the data services), consent management and quality scoring.

## Results per folder

| Folder | local: requests | local: tests | stackit: requests | stackit: tests |
|---|---|---|---|---|
| 00-Preflight | 5/5 ✅ | 9/9 ✅ | 5/5 ✅ | 9/9 ✅ |
| 01-Tokens | 5/5 ✅ | 15/15 ✅ | 5/5 ✅ | 15/15 ✅ |
| 02-Governance-Authority | 6/6 ✅ | 16/16 ✅ | 6/6 ✅ | 16/16 ✅ |
| 03-Applicant | 2/2 ✅ | 4/4 ✅ | 2/2 ✅ | 4/4 ✅ |
| 04-Trust | 6/6 ✅ | 14/14 ✅ | 6/6 ✅ | 14/14 ✅ |
| 05-Refusals | 6/6 ✅ | 6/6 ✅ | 6/6 ✅ | 6/6 ✅ |
| 06-Data-exchange | 9/23 ⏸ | 22/50 ⏸ | 25/25 ✅ | 50/50 ✅ |
| 07-Users-and-roles | 16/16 ✅ | 29/29 ✅ | 16/16 ✅ | 29/29 ✅ |
| 08-Identity-attributes | 22/22 ✅ | 43/43 ✅ | 22/22 ✅ | 43/43 ✅ |
| 09-Credentials | 15/15 ✅ | 33/33 ✅ | 15/15 ✅ | 33/33 ✅ |
| 10-Catalogue-and-contract-negative | 3/19 ⏸ | 8/35 ⏸ | 19/19 ✅ | 35/35 ✅ |
| 11-Consent-and-quality | 5/8 ⏸ | 10/17 ⏸ | 8/8 ✅ | 17/17 ✅ |

## Official Simpl IAA suite (STACKIT)

The Simpl test team's own [simpl-iaa-test-automation](https://code.europa.eu/simpl/simpl-open/testing/simpl-iaa-test-automation), read-only part of its smoke suite: every protected IAA endpoint must refuse anonymous and wrong-role callers. Nothing is written. How and why: [`tests/official/README.md`](../../official/README.md).

| Target | Started (UTC) | Duration | Scenarios passed | Tags | Details |
|---|---|---|---|---|---|
| STACKIT (SKE, `simplhack.runs.onstackit.cloud`) | 2026-12-05T19:13:44Z | 42 s | **50/50** ✅ | `@trustComponents and @lvl_smoke and @non_destructive and @rbac and not @destructive` | [scenarios](official-stackit/SUMMARY.html) · [Cucumber JSON](official-stackit/cucumber.json) · [Maven log](official-stackit/mvn-test.log) |

## Failures and causes

### Local lab (kind on OrbStack, `simpl.test`)

| Request | HTTP | Failed checks | Cause |
|---|---|---|---|
| ⏸ 06-Data-exchange/02-The data offering schema is in the Schema Manager | 500 | 201 created or 409 already there | (1) |
| ⏸ 06-Data-exchange/07-The Provider SD tooling lists the schema | 500 | status 200; schema DataOffering is available | (1) |
| ⏸ 06-Data-exchange/08-The access policy is generated | 500 | 200/201; an ODRL access policy with a uid | (1) |
| ⏸ 06-Data-exchange/09-The usage policy is generated | 500 | 200/201; an ODRL usage policy with a uid | (1) |
| ⏸ 06-Data-exchange/10-The data offering is registered and signed | 500 | status 200; a verifiable credential signed by the Provider; the EDC asset and contract definition are registered | (1) |
| ⏸ 06-Data-exchange/11-The data offering is published | 500 | the previous step (finalized) returned a signed self-description; status 200; active in the federated catalogue, version 1 | (1) |
| ⏸ 06-Data-exchange/16-The Consumer finds the offering | 500 | status 200; the published offering is in the results | (1) |
| ⏸ 06-Data-exchange/17-The offering names its EDC asset and contract definition | 500 | status 200; simpl:assetId and simpl:contractDefinitionId | (1) |
| ⏸ 06-Data-exchange/18-The Provider EDC offers the asset | 500 | status 200; at least one offer | (1) |
| ⏸ 06-Data-exchange/19-The contract negotiation starts | 500 | 200/201; a negotiation id | (1) |
| ⏸ 06-Data-exchange/20-The contract is agreed | 500 | status 200; FINALIZED (polls up to 20 times) | (1) |
| ⏸ 06-Data-exchange/21-A destination template for MinIO S3 | 500 | status 200 | (1) |
| ⏸ 06-Data-exchange/22-The transfer starts | 500 | 200/201; a transfer process id | (1) |
| ⏸ 06-Data-exchange/23-The transfer is completed | 500 | status 200; COMPLETED (polls up to 20 times) | (1) |
| ⏸ 10-Catalogue-and-contract-negative/02-Quick search finds the test offerings | 500 | status 200; at least one hit, with name, description and quality score | (1) |
| ⏸ 10-Catalogue-and-contract-negative/03-Advanced search by name | 500 | status 200; hits, every name contains SIMPL | (1) |
| ⏸ 10-Catalogue-and-contract-negative/04-Advanced search by language | 500 | status 200; hits, all in English | (1) |
| ⏸ 10-Catalogue-and-contract-negative/05-Quick search without hits | 500 | status 200; an empty page, not an error | (1) |
| ⏸ 10-Catalogue-and-contract-negative/06-Advanced search without hits | 500 | status 200; an empty page | (1) |
| ⏸ 10-Catalogue-and-contract-negative/07-Quick search needs a search term | 500 | status 400; names the missing parameter q | (1) |
| ⏸ 10-Catalogue-and-contract-negative/08-Advanced search refuses page 0 | 500 | status 400 | (1) |
| ⏸ 10-Catalogue-and-contract-negative/10-The catalogue's schemas | 500 | status 200; DataOffering with a version | (1) |
| ⏸ 10-Catalogue-and-contract-negative/11-A schema version as SHACL | 500 | status 200; Turtle with the DataOffering node shape | (1) |
| ⏸ 10-Catalogue-and-contract-negative/13-The same version in the Provider's SD tooling | 500 | status 200; the Provider publishes against the same shape | (1) |
| ⏸ 10-Catalogue-and-contract-negative/14-An unknown schema version | 500 | status 404 | (1) |
| ⏸ 10-Catalogue-and-contract-negative/15-An unknown schema | 500 | status 404; resourcesNotFound | (1) |
| ⏸ 10-Catalogue-and-contract-negative/16-No contract for an unknown negotiation id | 500 | status 404 | (1) |
| ⏸ 10-Catalogue-and-contract-negative/17-No transfer for an unknown id | 500 | status 404 | (1) |
| ⏸ 10-Catalogue-and-contract-negative/18-A transfer for an unknown agreement is refused | 500 | status 400 | (1) |
| ⏸ 10-Catalogue-and-contract-negative/19-No offer for an unknown asset | 500 | status 200; an empty offer list | (1) |
| ⏸ 11-Consent-and-quality/01-Quality scoring is up | 503 | status 200; UP | (1) |
| ⏸ 11-Consent-and-quality/02-A data offering gets a quality score | 503 | status 200; rule evaluations and dimension scores; a profile score with classification and threshold | (1) |
| ⏸ 11-Consent-and-quality/03-An empty document is not scored | 503 | status 400; explains that the input can't be identified | (1) |

(1) The data services are **paused on purpose** in the local lab (`local-lab/22-pause-data-services.sh`, memory): the federated catalogue, schema manager, SD tooling, search, contract, EDC and quality-scoring services answer 5xx. Run these folders on STACKIT, or resume the services first (`22-pause-data-services.sh dataexchange`).  

### STACKIT (SKE, `simplhack.runs.onstackit.cloud`)

✅ None.

## Endpoints

Every host of every Ingress, called from this Mac: DNS answer, certificate verified by curl against the system trust store (Let's Encrypt on STACKIT, the lab CA in the keychain locally), HTTP status of the Ingress path. 401/302/307 are logins or redirects (the service is up); 503 means no ready backend.

### Local lab (kind on OrbStack, `simpl.test`)

| Namespace | URL | IP | HTTP | Certificate |
|---|---|---|---|---|
| argocd | https://argocd.simpl.test/ | 127.0.0.1 | 200 ✅ | cert-ok ✅ |
| authority | https://authority.be.authority.simpl.test/ | 127.0.0.1 | 401 ✅ | cert-ok ✅ |
| authority | https://authority.fe.authority.simpl.test/ | 127.0.0.1 | 200 ✅ | cert-ok ✅ |
| authority | https://authority.fe.authority.simpl.test/identity-provider | 127.0.0.1 | 200 ✅ | cert-ok ✅ |
| authority | https://authority.fe.authority.simpl.test/onboarding | 127.0.0.1 | 200 ✅ | cert-ok ✅ |
| authority | https://authority.fe.authority.simpl.test/participant-utility | 127.0.0.1 | 200 ✅ | cert-ok ✅ |
| authority | https://authority.fe.authority.simpl.test/sap | 127.0.0.1 | 200 ✅ | cert-ok ✅ |
| authority | https://authority.fe.authority.simpl.test/users-roles | 127.0.0.1 | 200 ✅ | cert-ok ✅ |
| authority | https://quality-scoring-service.authority.simpl.test/v1 | 127.0.0.1 | 404 ✅ | cert-ok ✅ |
| authority | https://schema-manager-fe.authority.simpl.test/ | 127.0.0.1 | 503 ⏸ | cert-ok ✅ |
| authority | https://vocabulary-manager.authority.simpl.test/v1 | 127.0.0.1 | 503 ⏸ | cert-ok ✅ |
| common | kafka-bootstrap.common.simpl.test | 127.0.0.1 | passthrough ✅ | tls-ok ✅ |
| common | kafka0.common.simpl.test | 127.0.0.1 | passthrough ✅ | tls-ok ✅ |
| common | https://mailpit.common.simpl.test/ | 127.0.0.1 | 401 ✅ | cert-ok ✅ |
| common | https://redpanda.common.simpl.test/ | 127.0.0.1 | 401 ✅ | cert-ok ✅ |
| common | https://secrets.common.simpl.test/ | 127.0.0.1 | 307 ✅ | cert-ok ✅ |
| consumer | https://catalogue-ui.consumer.simpl.test/ | 127.0.0.1 | 503 ⏸ | cert-ok ✅ |
| consumer | https://participant.be.consumer.simpl.test/ | 127.0.0.1 | 401 ✅ | cert-ok ✅ |
| consumer | https://participant.fe.consumer.simpl.test/ | 127.0.0.1 | 200 ✅ | cert-ok ✅ |
| consumer | https://participant.fe.consumer.simpl.test/participant-utility | 127.0.0.1 | 200 ✅ | cert-ok ✅ |
| consumer | https://participant.fe.consumer.simpl.test/users-roles | 127.0.0.1 | 200 ✅ | cert-ok ✅ |
| provider | https://catalogue-ui.provider.simpl.test/ | 127.0.0.1 | 503 ⏸ | cert-ok ✅ |
| provider | https://files.provider.simpl.test/ | 127.0.0.1 | 503 ⏸ | cert-ok ✅ |
| provider | https://gitea.provider.simpl.test/ | 127.0.0.1 | 503 ⏸ | cert-ok ✅ |
| provider | https://participant-oauth-client.provider.simpl.test/ | 127.0.0.1 | 503 ⏸ | cert-ok ✅ |
| provider | https://participant.be.provider.simpl.test/ | 127.0.0.1 | 401 ✅ | cert-ok ✅ |
| provider | https://participant.fe.provider.simpl.test/ | 127.0.0.1 | 200 ✅ | cert-ok ✅ |
| provider | https://participant.fe.provider.simpl.test/consent-management | 127.0.0.1 | 200 ✅ | cert-ok ✅ |
| provider | https://participant.fe.provider.simpl.test/participant-utility | 127.0.0.1 | 200 ✅ | cert-ok ✅ |
| provider | https://participant.fe.provider.simpl.test/users-roles | 127.0.0.1 | 200 ✅ | cert-ok ✅ |
| provider | https://sd-ui.provider.simpl.test/ | 127.0.0.1 | 503 ⏸ | cert-ok ✅ |
| provider | https://superset.provider.simpl.test/ | 127.0.0.1 | 503 ⏸ | cert-ok ✅ |

### STACKIT (SKE, `simplhack.runs.onstackit.cloud`)

| Namespace | URL | IP | HTTP | Certificate |
|---|---|---|---|---|
| argocd | https://argocd.simplhack.runs.onstackit.cloud/ | 188.34.68.120 | 200 ✅ | cert-ok ✅ |
| authority | https://authority.be.authority.simplhack.runs.onstackit.cloud/ | 188.34.68.120 | 401 ✅ | cert-ok ✅ |
| authority | https://authority.fe.authority.simplhack.runs.onstackit.cloud/ | 188.34.68.120 | 200 ✅ | cert-ok ✅ |
| authority | https://authority.fe.authority.simplhack.runs.onstackit.cloud/identity-provider | 188.34.68.120 | 200 ✅ | cert-ok ✅ |
| authority | https://authority.fe.authority.simplhack.runs.onstackit.cloud/onboarding | 188.34.68.120 | 200 ✅ | cert-ok ✅ |
| authority | https://authority.fe.authority.simplhack.runs.onstackit.cloud/participant-utility | 188.34.68.120 | 200 ✅ | cert-ok ✅ |
| authority | https://authority.fe.authority.simplhack.runs.onstackit.cloud/sap | 188.34.68.120 | 200 ✅ | cert-ok ✅ |
| authority | https://authority.fe.authority.simplhack.runs.onstackit.cloud/users-roles | 188.34.68.120 | 200 ✅ | cert-ok ✅ |
| authority | https://quality-scoring-service.authority.simplhack.runs.onstackit.cloud/v1 | 188.34.68.120 | 404 ✅ | cert-ok ✅ |
| authority | https://schema-manager-fe.authority.simplhack.runs.onstackit.cloud/ | 188.34.68.120 | 200 ✅ | cert-ok ✅ |
| authority | https://vocabulary-manager.authority.simplhack.runs.onstackit.cloud/v1 | 188.34.68.120 | 500 ✅ | cert-ok ✅ |
| common | kafka-bootstrap.common.simplhack.runs.onstackit.cloud | 188.34.68.120 | passthrough ✅ | tls-ok ✅ |
| common | kafka0.common.simplhack.runs.onstackit.cloud | 188.34.68.120 | passthrough ✅ | tls-ok ✅ |
| common | https://mailpit.common.simplhack.runs.onstackit.cloud/ | 188.34.68.120 | 401 ✅ | cert-ok ✅ |
| common | https://redpanda.common.simplhack.runs.onstackit.cloud/ | 188.34.68.120 | 401 ✅ | cert-ok ✅ |
| common | https://secrets.common.simplhack.runs.onstackit.cloud/ | 188.34.68.120 | 307 ✅ | cert-ok ✅ |
| consumer | https://catalogue-ui.consumer.simplhack.runs.onstackit.cloud/ | 188.34.68.120 | 302 ✅ | cert-ok ✅ |
| consumer | https://participant.be.consumer.simplhack.runs.onstackit.cloud/ | 188.34.68.120 | 401 ✅ | cert-ok ✅ |
| consumer | https://participant.fe.consumer.simplhack.runs.onstackit.cloud/ | 188.34.68.120 | 200 ✅ | cert-ok ✅ |
| consumer | https://participant.fe.consumer.simplhack.runs.onstackit.cloud/participant-utility | 188.34.68.120 | 200 ✅ | cert-ok ✅ |
| consumer | https://participant.fe.consumer.simplhack.runs.onstackit.cloud/users-roles | 188.34.68.120 | 200 ✅ | cert-ok ✅ |
| provider | https://catalogue-ui.provider.simplhack.runs.onstackit.cloud/ | 188.34.68.120 | 302 ✅ | cert-ok ✅ |
| provider | https://files.provider.simplhack.runs.onstackit.cloud/ | 188.34.68.120 | 403 ✅ | cert-ok ✅ |
| provider | https://gitea.provider.simplhack.runs.onstackit.cloud/ | 188.34.68.120 | 200 ✅ | cert-ok ✅ |
| provider | https://participant-oauth-client.provider.simplhack.runs.onstackit.cloud/ | 188.34.68.120 | 302 ✅ | cert-ok ✅ |
| provider | https://participant.be.provider.simplhack.runs.onstackit.cloud/ | 188.34.68.120 | 401 ✅ | cert-ok ✅ |
| provider | https://participant.fe.provider.simplhack.runs.onstackit.cloud/ | 188.34.68.120 | 200 ✅ | cert-ok ✅ |
| provider | https://participant.fe.provider.simplhack.runs.onstackit.cloud/consent-management | 188.34.68.120 | 200 ✅ | cert-ok ✅ |
| provider | https://participant.fe.provider.simplhack.runs.onstackit.cloud/participant-utility | 188.34.68.120 | 200 ✅ | cert-ok ✅ |
| provider | https://participant.fe.provider.simplhack.runs.onstackit.cloud/users-roles | 188.34.68.120 | 200 ✅ | cert-ok ✅ |
| provider | https://sd-ui.provider.simplhack.runs.onstackit.cloud/ | 188.34.68.120 | 302 ✅ | cert-ok ✅ |
| provider | https://superset.provider.simplhack.runs.onstackit.cloud/ | 188.34.68.120 | 302 ✅ | cert-ok ✅ |

## Cluster state at test time

### Local lab (kind on OrbStack, `simpl.test`)

```text
# nodes
NAME                  STATUS   ROLES           AGE    VERSION   INTERNAL-IP    EXTERNAL-IP   OS-IMAGE                       KERNEL-VERSION                                CONTAINER-RUNTIME
simpl-control-plane   Ready    control-plane   5d6h   v1.37.0   192.168.97.2   <none>        Debian GNU/Linux 13 (trixie)   7.2.12-orbstack-00394-gbecdd6130068 (arm64)   containerd://2.3.4

# pods per namespace (ready / running / all)
argocd                   5 /   5 /   5
authority               17 /  17 /  17
cert-manager             4 /   4 /   4
common                  11 /  11 /  13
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
provider   deployment/dagster-webserver                           0  4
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
provider   deployment/superset-worker                             0  1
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

### STACKIT (SKE, `simplhack.runs.onstackit.cloud`)

```text
# nodes
NAME                                                STATUS   ROLES    AGE     VERSION   INTERNAL-IP    EXTERNAL-IP   OS-IMAGE                                      KERNEL-VERSION     CONTAINER-RUNTIME
shoot--b22cf88a61--simplhack-simpl-z1-6d4c5-58whz   Ready    worker   4h17m   v1.35.9   10.250.2.76    <none>        Flatcar Container Linux by Kinvolk 4757.2.2   6.12.113-flatcar   containerd://2.2.10
shoot--b22cf88a61--simplhack-simpl-z1-6d4c5-dp898   Ready    worker   4h17m   v1.35.9   10.250.0.166   <none>        Flatcar Container Linux by Kinvolk 4757.2.2   6.12.113-flatcar   containerd://2.2.10
shoot--b22cf88a61--simplhack-simpl-z1-6d4c5-n25n5   Ready    worker   4h17m   v1.35.9   10.250.1.160   <none>        Flatcar Container Linux by Kinvolk 4757.2.2   6.12.113-flatcar   containerd://2.2.10

# pods per namespace (ready / running / all)
argocd                   5 /   5 /   5
authority               26 /  26 /  26
cert-manager             3 /   3 /   3
common                  13 /  13 /  15
common-vswh              2 /   2 /   2
consumer                23 /  23 /  25
ingress-nginx            1 /   1 /   1
kube-state-metrics       1 /   1 /   1
kube-system             30 /  30 /  30
nfs-server               1 /   1 /   1
provider                39 /  39 /  45

# pods not ready
```

## Run it again

```bash
tests/run-all.sh                    # both targets, writes tests/reports/<date>/
TARGETS=stackit tests/run-all.sh    # one target
OFFICIAL=1 tests/run-all.sh         # plus the official Simpl IAA smoke suite on STACKIT
```

Or in Bruno: open the collection **SIMPL**, pick the environment **simpl-local** or **simpl-stackit**, Runner → Run. `--exclude-tags dataexchange` gives the green core run.
