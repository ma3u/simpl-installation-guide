# Load and stress test – stress-20261209-152701

## Conclusions (read this first)

**1. The bottleneck of this run was our own load generator, not SIMPL.**
- All Bruno pods were scheduled onto one node (`v7lcz`), because they requested only 0.1 CPU and the image was cached there.
- Each pod used about 0.4 CPU, so the node reached 94 % (8 users) and 101 % (16 users). The other six nodes stayed below 20 %.
- Throughput hit a ceiling of about 28 requests/s (31 test runs per minute) at both 8 and 16 users.
- **Server-side latency did not grow** (0.7–1.4× per endpoint family). Only the wall time per run grew (10.2 → 15.2 s), and that time was spent inside the starved generator.
- Fixed in `run-load.sh`: 0.5 CPU request per pod, and a topology spread over all nodes.

**2. Our load disturbed the shared cluster, and the watchdog stopped it.**
- At 16:01 CET, `crossplane-rbac-manager` and the `argo-events` controller in `dataprovider01` lost their leader election. They couldn't renew their leases in time ("context deadline exceeded") and restarted.
- Both run on the saturated node, so CPU starvation from our generator looked like the most likely cause. *(Revised after the second run: `crossplane-rbac-manager` restarted again at 17:01, four minutes after the load had stopped and at 11 % node CPU. Both restarts came at xx:01, one hour apart, which points to an hourly API server/etcd stall rather than our load.)* There was also an `etcdserver: request timed out` event at the same time.
- The watchdog deleted the load jobs. The 40-user peak and the recovery phase did not run.

**3. SIMPL had plenty of headroom at about 28 requests/s.**
- No SIMPL container exceeded 43 % of its CPU limit.
- The tightest were:
  - `authority01/authentication-provider`: 205 m of 500 m (41 %), the most growth (1.8×).
  - `common01/pg-cluster` (PostgreSQL behind Keycloak and the services): 213 m of 500 m (43 %).
  - The three Keycloaks: at most 15 % of 1 CPU.
- Linear extrapolation: the Authority's `authentication-provider` hits its 500 m limit first, at roughly 2.5–3× this throughput (≈ 70–80 requests/s). PostgreSQL follows. **These two are the expected bottleneck** once the generator is spread out.

**4. Fan-out.**
- Each external request causes about 16 internal calls, mostly authorisation lookups at `authentication-provider` and `users-roles` (727,000 internal calls in the hour, per the Kibana onboarding dashboard).
- This explains why `authentication-provider`, not the gateway or Keycloak, grows fastest.

**5. Slowest operations per call:**
- Keycloak password logins: mean 120–190 ms, p95 up to 750 ms.
- Tier-2 pings between agents: p95 750 ms, max 1.6 s.
- Everything else stays below 100 ms (p50).

**6. Errors in the logs during the test: none caused by load.**
- There are exactly 4 ERROR lines per test run in every phase (116 / 470 / 230 runs). They come from three chains:
  - (a) the deliberately refused second onboarding request (409), logged as ERROR by `onboarding`;
  - (b) "Active credential not found" (404) at the Authority's `authentication-provider`;
  - (c) our own negative test 05-Refusals/06 "Ping to an unknown participant fails" (`fqdn=tls.unknown.dev01.simpl-hackathon.eu`): the refusal is expected and the test passes, but `authentication-provider` logs it as ERROR with a stack trace (`UnknownHostException`). That's log noise, not a fault. *(Corrected; an earlier version wrongly called this a broken Provider → Authority ping.)*
- Separately, at 16:16 CET `dataprovider01/sd-ui` crashed with "JavaScript heap out of memory". It isn't on the tested path and runs on another node.

**Next run:** with the spread generator, repeat stress (16) → peak (40) to confirm the `authentication-provider` / PostgreSQL limit. Then repeat it with the data exchange (folder 12) once the VC issuer is fixed.

Folders: identity, onboarding and tier-2 paths of the SIMPL 4.0 collection, run inside dev01 (Bruno CLI pods in `g1-loadtest`). Each pod is one virtual user that runs the folders back to back.

## Screenshots (Kibana)

The three audit dashboards at about 16:03 CET, for the last hour: the baseline from about 15:27 (2 users), the load phase from about 15:38 (8 users), and the start of the stress phase from about 15:54 (16 users).

| Dashboard | What it shows |
|---|---|
| ![Onboarding and participant lifecycle, first run](img/kibana-16-load-api-calls.jpg) | Onboarding and participant lifecycle: 726,832 internal API calls in the hour. The rate rises from about 7,000 to 27,000 calls a minute at 8 users and only to about 30,000 at 16 users: the limit of our own load generator, all on one node. Most calls go to `authentication-provider` and `users-roles`. |
| ![Identity and access, first run](img/kibana-15-load-keycloak-events.jpg) | Identity and access: 2,538 sign-ins, up to about 110 a minute; two thirds in the `authority` realm, one third in `onboarding`. The table lists the 25 failed sign-ins of the hour by test user and source IP. |
| ![Data access and breach detection, first run](img/kibana-14-load-breach-dashboard.jpg) | Data access and breach detection: 5,020 tier-2 requests from the test user `a.w`, no 401/403. The request-spike alert fired at 15:36 for `a.w`; the brute-force alert at 15:07 is from before the load test. |

## Phases

| Phase | Pods | Duration | Runs | Requests | Requests/s | Failed requests | Run time median | Run time p95 |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| baseline | 2 | 10 min | 116 | 6148 | 10.2 | 233 (3.8 %) | 10.2 s | 11.9 s |
| load | 8 | 15 min | 470 | 24910 | 27.7 | 940 (3.8 %) | 15.2 s | 16.8 s |
| stress | 16 | 10 min | 0 | 0 | 0.0 | 0 (0.0 %) | 0.0 s | 0.0 s |

## Slowest requests at the peak (8 pods) compared with the baseline

Latency in ms (percentiles from histogram buckets, so they are upper bounds). *Growth* = mean at peak ÷ mean at baseline.

| Request | Endpoint | Base p50 | Base p95 | Peak p50 | Peak p95 | Peak max | Growth | Failed at peak | Status codes at peak |
|---|---|---:|---:|---:|---:|---:|---:|---:|---|
| 09-Credentials/19-Onboarder a.w logs in (Consumer) | `consumer_be/auth/realms/participant/protocol/openid-connect/token` | 300 | 750 | 200 | 750 | 856 | 0.8× | 0.0 % | 200: 470 |
| 04-Trust/04-Consumer pings the Provider | `consumer_be/authApi/tier1/v2/ping?fqdn=provider_tier2` | 300 | 750 | 300 | 750 | 1615 | 0.9× | 0.0 % | 200: 470 |
| 04-Trust/03-Provider pings the Consumer | `provider_be/authApi/tier1/v2/ping?fqdn=consumer_tier2` | 500 | 750 | 300 | 750 | 1399 | 0.9× | 0.0 % | 200: 470 |
| 01-Tokens/02-Notary m.t logs in (Authority) | `ga/auth/realms/authority/protocol/openid-connect/token` | 300 | 750 | 200 | 750 | 926 | 0.9× | 0.0 % | 200: 470 |
| 01-Tokens/01-Tier-2 manager e.j logs in (Authority) | `ga/auth/realms/authority/protocol/openid-connect/token` | 300 | 750 | 200 | 750 | 1051 | 0.9× | 0.0 % | 200: 470 |
| 09-Credentials/10-Onboarder a.w logs in (Provider) | `provider_be/auth/realms/participant/protocol/openid-connect/token` | 300 | 500 | 150 | 500 | 966 | 0.8× | 0.0 % | 200: 470 |
| 04-Trust/02-Consumer echo says connected as CONSUMER | `consumer_be/authApi/tier1/v2/echo` | 300 | 750 | 200 | 500 | 872 | 0.7× | 0.0 % | 200: 470 |
| 04-Trust/01-Provider echo says connected as DATA_PROVIDER | `provider_be/authApi/tier1/v2/echo` | 200 | 750 | 200 | 500 | 1154 | 0.7× | 0.0 % | 200: 470 |
| 01-Tokens/05-Consumer onboarder a.w logs in | `consumer_be/auth/realms/participant/protocol/openid-connect/token` | 300 | 500 | 200 | 500 | 779 | 0.9× | 0.0 % | 200: 470 |
| 01-Tokens/04-Provider onboarder a.w logs in | `provider_be/auth/realms/participant/protocol/openid-connect/token` | 200 | 500 | 200 | 500 | 797 | 1.0× | 0.0 % | 200: 470 |
| 04-Trust/05-Provider pings the Authority | `provider_be/authApi/tier1/v2/ping?fqdn=authority_tier2` | 200 | 500 | 150 | 300 | 821 | 0.8× | 0.0 % | 200: 470 |
| 09-Credentials/20-The Consumer's active credential | `consumer_be/authApi/tier1/v2/credentials/active` | 75 | 200 | 75 | 200 | 436 | 1.1× | 0.0 % | 200: 470 |
| 09-Credentials/12-The Provider's active credential | `provider_be/authApi/tier1/v2/credentials/active` | 50 | 150 | 50 | 200 | 751 | 1.2× | 0.0 % | 200: 470 |
| 09-Credentials/07-The Provider's public profile | `provider_be/authApi/tier1/v2/identity/participant` | 50 | 150 | 50 | 200 | 663 | 1.1× | 0.0 % | 200: 470 |
| 09-Credentials/03-The Authority's public profile | `ga/authApi/tier1/v2/identity/participant` | 50 | 200 | 75 | 200 | 733 | 1.0× | 0.0 % | 200: 470 |
| 09-Credentials/16-The Consumer's public profile | `consumer_be/authApi/tier1/v2/identity/participant` | 75 | 150 | 75 | 150 | 395 | 1.0× | 0.0 % | 200: 470 |
| 01-Tokens/03-Provider applicant logs in | `ga/auth/realms/onboarding/protocol/openid-connect/token` | 75 | 150 | 75 | 150 | 234 | 1.1× | 0.0 % | 200: 470 |
| 02-Governance-Authority/05-Both onboarding requests are approved | `ga/onboardingManagementApi/v1/onboardingRequests?page=0&size=50` | 30 | 75 | 30 | 100 | 215 | 1.1× | 0.0 % | 200: 470 |
| 09-Credentials/18-The Consumer's certificate chain as PEM | `consumer_cert_url` | 20 | 50 | 30 | 75 | 105 | 1.2× | 0.0 % | 200: 470 |
| 09-Credentials/17-The Consumer's DID document | `consumer_be/authApi/tier1/v2/identity/did` | 20 | 75 | 20 | 75 | 219 | 1.1× | 0.0 % | 200: 470 |

## Mean latency by endpoint family

| Endpoint family | Baseline mean ms | Peak mean ms | Growth | Peak calls |
|---|---:|---:|---:|---:|
| `consumer_be/auth/realms` | 188 | 163 | 0.9× | 1410 |
| `provider_be/auth/realms` | 150 | 138 | 0.9× | 1410 |
| `ga/auth/realms` | 126 | 119 | 0.9× | 2350 |
| `consumer_be/authApi/tier1` | 101 | 89 | 0.9× | 3760 |
| `provider_be/authApi/tier1` | 80 | 71 | 0.9× | 6110 |
| `ga/authApi/tier1` | 33 | 37 | 1.1× | 1880 |
| `ga/identityManagementApi/tier1` | 27 | 30 | 1.1× | 470 |
| `{{authority_cert_url}}` | 21 | 26 | 1.3× | 470 |
| `{{consumer_cert_url}}` | 21 | 25 | 1.2× | 470 |
| `ga/onboardingApplicantApi/tier1` | 25 | 24 | 1.0× | 470 |
| `{{provider_cert_url}}` | 22 | 24 | 1.1× | 470 |
| `ga/onboardingManagementApi/v1` | 15 | 19 | 1.3× | 3760 |
| `ga/sapApi/tier1` | 17 | 19 | 1.1× | 940 |
| `ga/onboardingApplicantApi/v1` | 10 | 15 | 1.4× | 940 |

## Workloads: CPU and memory of the SIMPL services (baseline vs stress)

CPU in millicores (avg/max over the phase), *of limit* = max CPU at the peak ÷ CPU limit. Sorted by CPU growth from baseline to peak. A service near 100 % of its limit is throttled.

| Namespace | Pod | Container | Base avg | Peak avg | Peak max | Growth | CPU request | CPU limit | Peak max of limit | Peak memory Mi | Memory limit |
|---|---|---|---:|---:|---:|---:|---:|---:|---:|---:|---|
| authority01 | authentication-provider | authentication-provider | 95 | 172 | 205 | 1.8× | 500.0 | 500.0 | 41 % | 517 | 1Gi |
| common01 | logstash-beats-ls-0 | logstash | 62 | 128 | 158 | 2.1× | 200.0 | 500.0 | 32 % | 1872 | 4Gi |
| consumer01 | keycloak-0 | keycloak | 59 | 110 | 146 | 1.9× | 500.0 | 1000.0 | 15 % | 650 | 2G |
| authority01 | keycloak-0 | keycloak | 58 | 108 | 146 | 1.9× | 500.0 | 1000.0 | 15 % | 880 | 2G |
| dataprovider01 | authentication-provider | authentication-provider | 71 | 119 | 151 | 1.7× | 500.0 | 500.0 | 30 % | 524 | 1Gi |
| common01 | elastic-elasticsearch-es-node-0 | elasticsearch | 98 | 144 | 250 | 1.5× | 500.0 | 1500.0 | 17 % | 2811 | 4Gi |
| consumer01 | authentication-provider | authentication-provider | 64 | 106 | 137 | 1.7× | 500.0 | 500.0 | 27 % | 524 | 1Gi |
| dataprovider01 | keycloak-0 | keycloak | 45 | 79 | 100 | 1.8× | 500.0 | 1000.0 | 10 % | 682 | 2G |
| common01 | pg-cluster-0 | postgres | 154 | 185 | 213 | 1.2× | 400.0 | 500.0 | 43 % | 887 | 1Gi |
| common01 | elastic-elasticsearch-es-node-1 | elasticsearch | 52 | 80 | 107 | 1.5× | 500.0 | 1500.0 | 7 % | 2784 | 4Gi |
| dataprovider01 | dagster-template-code-location | dagster-user-deployments | 154 | 168 | 178 | 1.1× | 200.0 | 1000.0 | 18 % | 641 | 2Gi |
| authority01 | filebeat-beat | filebeat | 8 | 20 | 24 | 2.4× | 100.0 | 100.0 | 24 % | 75 | 1Gi |
| common01 | metricbeat-beat | metricbeat | 28 | 39 | 41 | 1.4× | 100.0 | 300.0 | 14 % | 119 | 512Mi |
| authority01 | tier1-gateway | tier1-gateway | 21 | 31 | 38 | 1.5× | 400.0 | 400.0 | 10 % | 299 | 1Gi |
| dataprovider01 | tier1-gateway | tier1-gateway | 17 | 24 | 32 | 1.4× | 250.0 | 500.0 | 6 % | 272 | 1Gi |
| dataprovider01 | filebeat-beat | filebeat | 6 | 11 | 14 | 2.0× | 2.0 | 100.0 | 14 % | 73 | 1Gi |
| consumer01 | tier1-gateway | tier1-gateway | 13 | 19 | 32 | 1.4× | 250.0 | 500.0 | 6 % | 267 | 1Gi |
| common01 | elastic-elasticsearch-es-node-2 | elasticsearch | 87 | 92 | 104 | 1.1× | 500.0 | 1500.0 | 7 % | 2786 | 4Gi |
| authority01 | filebeat-beat | filebeat | 4 | 9 | 10 | 2.1× | 100.0 | 100.0 | 10 % | 71 | 1Gi |
| authority01 | tier2-gateway | tier2-gateway | 29 | 34 | 44 | 1.2× | 400.0 | 400.0 | 11 % | 384 | 1Gi |

Load generator at the peak: 27 pod samples, CPU avg 415 m, max 547 m per pod (no CPU limit).

## Nodes: max CPU % per phase

| Phase | 5j5nj | 8bb59 | fnxx6 | kq5p7 | rlwzv | sggsk | v7lcz |
|---|---:|---:|---:|---:|---:|---:|---:|
| baseline | 6 | 6 | 7 | 11 | 14 | 7 | 46 |
| load | 9 | 9 | 9 | 13 | 17 | 7 | 94 |
| stress | 8 | 8 | 10 | 13 | 18 | 7 | 101 |

## Watchdog

```
job.batch "load-20261209-142631-00-preflight" deleted from g1-loadtest namespace
job.batch "load-20261209-142719-00-preflight" deleted from g1-loadtest namespace
job.batch "load-20261209-142758-01-tokens" deleted from g1-loadtest namespace
job.batch "load-20261209-142832-02-governance-authority" deleted from g1-loadtest namespace
job.batch "load-20261209-142920-00-preflight" deleted from g1-loadtest namespace
job.batch "load-20261209-143006-00-preflight" deleted from g1-loadtest namespace
job.batch "load-20261209-143116-00-preflight" deleted from g1-loadtest namespace
job.batch "load-20261209-143154-13-load-catalogue-search" deleted from g1-loadtest namespace
job.batch "load-20261209-143228-12-load-data-exchange" deleted from g1-loadtest namespace
job.batch "load-20261209-143408-00-preflight" deleted from g1-loadtest namespace
job.batch "load-20261209-143503-13-load-catalogue-search" deleted from g1-loadtest namespace
job.batch "load-20261209-143522-12-load-data-exchange" deleted from g1-loadtest namespace
job.batch "load-20261209-143610-06-data-exchange" deleted from g1-loadtest namespace
job.batch "load-20261209-145133-13-load-catalogue-search" deleted from g1-loadtest namespace
job.batch "load-20261209-145330-12-load-data-exchange" deleted from g1-loadtest namespace
job.batch "load-20261209-145539-13-load-catalogue-search" deleted from g1-loadtest namespace
job.batch "load-20261209-150021-01-tokens" deleted from g1-loadtest namespace
job.batch "load-20261209-150655-13-load-catalogue-search" deleted from g1-loadtest namespace
job.batch "load-20261209-150740-13-load-catalogue-search" deleted from g1-loadtest namespace
job.batch "load-20261209-151135-01-tokens" deleted from g1-loadtest namespace
job.batch "load-20261209-151214-13-load-catalogue-search" deleted from g1-loadtest namespace
job.batch "load-20261209-151225-00-preflight" deleted from g1-loadtest namespace
job.batch "load-20261209-151649-13-load-catalogue-search" deleted from g1-loadtest namespace
job.batch "load-20261209-152124-13-load-catalogue-search" deleted from g1-loadtest namespace
job.batch "load-20261209-152254-smoke-00-preflight" deleted from g1-loadtest namespace
job.batch "load-20261209-152558-13-load-catalogue-search" deleted from g1-loadtest namespace
job.batch "load-20261209-152725-baseline-00-preflight" deleted from g1-loadtest namespace
job.batch "load-20261209-153033-13-load-catalogue-search" deleted from g1-loadtest namespace
job.batch "load-20261209-153507-13-load-catalogue-search" deleted from g1-loadtest namespace
job.batch "load-20261209-153804-load-00-preflight" deleted from g1-loadtest namespace
job.batch "load-20261209-153941-13-load-catalogue-search" deleted from g1-loadtest namespace
job.batch "load-20261209-154416-13-load-catalogue-search" deleted from g1-loadtest namespace
job.batch "load-20261209-154850-13-load-catalogue-search" deleted from g1-loadtest namespace
job.batch "load-20261209-155325-13-load-catalogue-search" deleted from g1-loadtest namespace
job.batch "load-20261209-155359-stress-00-preflight" deleted from g1-loadtest namespace
job.batch "load-20261209-155408-mbcheck-13-load-catalogue-searc" deleted from g1-loadtest namespace
2026-12-09T15:16:57Z WATCHDOG restart detected, deleting load jobs:
dataprovider01/sd-ui-647766c98d-ln472/sd-ui 1 Error
job.batch "load-20261209-160538-mbcheck2-13-load-catalogue-sear" deleted from g1-loadtest namespace
job.batch "load-20261209-160625-dx06-06-data-exchange" deleted from g1-loadtest namespace
```

## Kubernetes warning events (SIMPL namespaces)

```
dataprovider01   17m         Warning   FailedUpdateStatus                horizontalpodautoscaler/dagster-webserver-hpa                                           etcdserver: request timed out
dataprovider01   9m41s       Warning   OCIArtifactPullFailed             ocirepository/aws-package                                                               failed to determine artifact digest: GET https://ghcr.io/token?scope=repository%!A(MISSING)tf-controller%!F(MISSING)aws-primitive-modules%!A(MISSING)pull&service=ghcr.io: DENIED: requested access to the resource is denied
common01         3m46s       Warning   FailedToRetrieveImagePullSecret   pod/confluent-operator-common01-666b6d7f86-kmjbl                                        Unable to retrieve some image pull secrets (confluent-registry); attempting to pull the image may not succeed.
dataprovider01   3m33s       Warning   ProbeWarning                      pod/catalogue-ui-57c6bd4b47-4qlqn                                                       Readiness probe warning: Probe terminated redirects, Response body:
dataprovider01   2m37s       Warning   Unhealthy                         pod/sd-ui-647766c98d-ln472                                                              Readiness probe failed: Get "http://10.240.0.29:4322/status": context deadline exceeded (Client.Timeout exceeded while awaiting headers)
consumer01       75s         Warning   ProbeWarning                      pod/catalogue-ui-75b47dd9b8-fmfk5                                                       Readiness probe warning: Probe terminated redirects, Response body:
```
