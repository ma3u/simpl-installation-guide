# Test report 2026-12-09-stackit

All tests of the Bruno collection **SIMPL** (166 requests incl. poll rounds, 335 tests) and an endpoint check of every public Ingress, run against the local lab and the STACKIT install with the same collection and [`tests/run-all.sh`](../../run-all.sh). Secrets are redacted in all files of this folder.

## Summary

| Target | Started (UTC) | Duration | Requests passed | Tests passed | Core 00–05 | Data exchange 06 | Management & negative 07–11 | Endpoints (valid cert / reachable) | Bruno report |
|---|---|---|---|---|---|---|---|---|---|
| STACKIT (SKE, `simplhack.runs.onstackit.cloud`) | 2026-12-09T10:12:40Z | 81 s | 166/166 ✅ | 335/335 ✅ | **64/64** ✅ | 50/50 ✅ | 221/221 ✅ | 31/31 ✅ / 31/31 ✅ | [HTML](stackit.html) · [JUnit](stackit.xml) · [log](stackit.log) |

**Legend:** ✅ passed · ❌ failed · 🟡 partly passed · ⏸ failed only because the services are paused on purpose (local lab, memory).

**Reading it:** folders 00–05 (platform, logins, Authority, applicant, tier-2 trust, refusals) must be green. Folder 06 publishes a data offering as the Provider, finds it as the Consumer, negotiates a contract and transfers a sample object S3 to S3 (Simpl-Open 4.1 flow; run `local-lab/33-data-exchange-prereqs.sh` once per install). In the local lab its data services are paused on purpose (see [Failures](#failures-and-causes)). Folders 07–11 add the management APIs and negative cases of the official suites: users and roles, identity attributes (each creates a test object and deletes it in the same run), public credential endpoints, catalogue and contract refusals (10 needs the data services), consent management and quality scoring.

## Results per folder

| Folder | stackit: requests | stackit: tests |
|---|---|---|
| 00-Preflight | 5/5 ✅ | 9/9 ✅ |
| 01-Tokens | 5/5 ✅ | 15/15 ✅ |
| 02-Governance-Authority | 6/6 ✅ | 16/16 ✅ |
| 03-Applicant | 2/2 ✅ | 4/4 ✅ |
| 04-Trust | 6/6 ✅ | 14/14 ✅ |
| 05-Refusals | 6/6 ✅ | 6/6 ✅ |
| 06-Data-exchange | 24/24 ✅ | 50/50 ✅ |
| 07-Users-and-roles | 28/28 ✅ | 50/50 ✅ |
| 08-Identity-attributes | 30/30 ✅ | 60/60 ✅ |
| 09-Credentials | 23/23 ✅ | 51/51 ✅ |
| 10-Catalogue-and-contract-negative | 19/19 ✅ | 35/35 ✅ |
| 11-Consent-and-quality | 12/12 ✅ | 25/25 ✅ |

## Official Simpl IAA suite (STACKIT)

The Simpl test team's own [simpl-iaa-test-automation](https://code.europa.eu/simpl/simpl-open/testing/simpl-iaa-test-automation), read-only part of its smoke suite: every protected IAA endpoint must refuse anonymous and wrong-role callers. Nothing is written. How and why: [`tests/official/README.md`](../../official/README.md).

| Target | Started (UTC) | Duration | Scenarios passed | Tags | Details |
|---|---|---|---|---|---|
| STACKIT (SKE, `simplhack.runs.onstackit.cloud`) | 2026-12-09T10:12:40Z | 49 s | **50/50** ✅ | `@trustComponents and @lvl_smoke and @non_destructive and @rbac and not @destructive` | [scenarios](official-stackit/SUMMARY.html) · [Cucumber JSON](official-stackit/cucumber.json) · [Maven log](official-stackit/mvn-test.log) |

## Failures and causes

### STACKIT (SKE, `simplhack.runs.onstackit.cloud`)

✅ None.

## Endpoints

Every host of every Ingress, called from this Mac: DNS answer, certificate verified by curl against the system trust store (Let's Encrypt on STACKIT, the lab CA in the keychain locally), HTTP status of the Ingress path. 401/302/307 are logins or redirects (the service is up); 503 means no ready backend.

### STACKIT (SKE, `simplhack.runs.onstackit.cloud`)

| Namespace | URL | IP | HTTP | Certificate |
|---|---|---|---|---|
| argocd | https://argocd.simplhack.runs.onstackit.cloud/ | 192.214.189.216 | 200 ✅ | cert-ok ✅ |
| authority | https://authority.be.authority.simplhack.runs.onstackit.cloud/ | 192.214.189.216 | 401 ✅ | cert-ok ✅ |
| authority | https://authority.fe.authority.simplhack.runs.onstackit.cloud/ | 192.214.189.216 | 200 ✅ | cert-ok ✅ |
| authority | https://authority.fe.authority.simplhack.runs.onstackit.cloud/identity-provider | 192.214.189.216 | 200 ✅ | cert-ok ✅ |
| authority | https://authority.fe.authority.simplhack.runs.onstackit.cloud/onboarding | 192.214.189.216 | 200 ✅ | cert-ok ✅ |
| authority | https://authority.fe.authority.simplhack.runs.onstackit.cloud/participant-utility | 192.214.189.216 | 200 ✅ | cert-ok ✅ |
| authority | https://authority.fe.authority.simplhack.runs.onstackit.cloud/sap | 192.214.189.216 | 200 ✅ | cert-ok ✅ |
| authority | https://authority.fe.authority.simplhack.runs.onstackit.cloud/users-roles | 192.214.189.216 | 200 ✅ | cert-ok ✅ |
| authority | https://schema-manager-fe.authority.simplhack.runs.onstackit.cloud/ | 192.214.189.216 | 200 ✅ | cert-ok ✅ |
| authority | https://vocabulary-manager.authority.simplhack.runs.onstackit.cloud/v1 | 192.214.189.216 | 500 ✅ | cert-ok ✅ |
| common | kafka-bootstrap.common.simplhack.runs.onstackit.cloud | 192.214.189.216 | passthrough ✅ | tls-ok ✅ |
| common | kafka0.common.simplhack.runs.onstackit.cloud | 192.214.189.216 | passthrough ✅ | tls-ok ✅ |
| common | https://mailpit.common.simplhack.runs.onstackit.cloud/ | 192.214.189.216 | 401 ✅ | cert-ok ✅ |
| common | https://redpanda.common.simplhack.runs.onstackit.cloud/ | 192.214.189.216 | 401 ✅ | cert-ok ✅ |
| common | https://secrets.common.simplhack.runs.onstackit.cloud/ | 192.214.189.216 | 307 ✅ | cert-ok ✅ |
| consumer | https://catalogue-ui.consumer.simplhack.runs.onstackit.cloud/ | 192.214.189.216 | 302 ✅ | cert-ok ✅ |
| consumer | https://participant.be.consumer.simplhack.runs.onstackit.cloud/ | 192.214.189.216 | 401 ✅ | cert-ok ✅ |
| consumer | https://participant.fe.consumer.simplhack.runs.onstackit.cloud/ | 192.214.189.216 | 200 ✅ | cert-ok ✅ |
| consumer | https://participant.fe.consumer.simplhack.runs.onstackit.cloud/participant-utility | 192.214.189.216 | 200 ✅ | cert-ok ✅ |
| consumer | https://participant.fe.consumer.simplhack.runs.onstackit.cloud/users-roles | 192.214.189.216 | 200 ✅ | cert-ok ✅ |
| provider | https://catalogue-ui.provider.simplhack.runs.onstackit.cloud/ | 192.214.189.216 | 302 ✅ | cert-ok ✅ |
| provider | https://files.provider.simplhack.runs.onstackit.cloud/ | 192.214.189.216 | 403 ✅ | cert-ok ✅ |
| provider | https://gitea.provider.simplhack.runs.onstackit.cloud/ | 192.214.189.216 | 200 ✅ | cert-ok ✅ |
| provider | https://participant-oauth-client.provider.simplhack.runs.onstackit.cloud/ | 192.214.189.216 | 302 ✅ | cert-ok ✅ |
| provider | https://participant.be.provider.simplhack.runs.onstackit.cloud/ | 192.214.189.216 | 401 ✅ | cert-ok ✅ |
| provider | https://participant.fe.provider.simplhack.runs.onstackit.cloud/ | 192.214.189.216 | 200 ✅ | cert-ok ✅ |
| provider | https://participant.fe.provider.simplhack.runs.onstackit.cloud/consent-management | 192.214.189.216 | 200 ✅ | cert-ok ✅ |
| provider | https://participant.fe.provider.simplhack.runs.onstackit.cloud/participant-utility | 192.214.189.216 | 200 ✅ | cert-ok ✅ |
| provider | https://participant.fe.provider.simplhack.runs.onstackit.cloud/users-roles | 192.214.189.216 | 200 ✅ | cert-ok ✅ |
| provider | https://sd-ui.provider.simplhack.runs.onstackit.cloud/ | 192.214.189.216 | 302 ✅ | cert-ok ✅ |
| provider | https://superset.provider.simplhack.runs.onstackit.cloud/ | 192.214.189.216 | 302 ✅ | cert-ok ✅ |

## Cluster state at test time

### STACKIT (SKE, `simplhack.runs.onstackit.cloud`)

```text
# nodes
NAME                                                STATUS   ROLES    AGE   VERSION    INTERNAL-IP    EXTERNAL-IP   OS-IMAGE                                      KERNEL-VERSION     CONTAINER-RUNTIME
shoot--b22cf88a61--simplhack-simpl-z1-6b749-chg58   Ready    worker   40m   v1.35.10   10.250.3.152   <none>        Flatcar Container Linux by Kinvolk 4757.2.3   6.12.114-flatcar   containerd://2.2.10
shoot--b22cf88a61--simplhack-simpl-z1-6b749-d2jmq   Ready    worker   40m   v1.35.10   10.250.0.28    <none>        Flatcar Container Linux by Kinvolk 4757.2.3   6.12.114-flatcar   containerd://2.2.10
shoot--b22cf88a61--simplhack-simpl-z1-6b749-dn2dd   Ready    worker   40m   v1.35.10   10.250.2.255   <none>        Flatcar Container Linux by Kinvolk 4757.2.3   6.12.114-flatcar   containerd://2.2.10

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
