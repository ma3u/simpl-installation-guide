# Load and stress test – stress-20261209-163123

## Conclusions (read this first)

Second run, 16:31–16:57 CET. Folders 00–05 and 09 plus **12-Load-data-exchange**, a real data exchange in every run: search → offering → contract → S3 transfer into `consumer01-edc`. The load pods were spread over all nodes this time; node CPU stayed at or below 56 %.

**1. The first real SIMPL limit: `tier2-proxy` leaks threads and gets OOMKilled.**
- At 16:56 CET, with 40 users, `consumer01/tier2-proxy-0` (image `iaa/tier2-proxy:1.6.5`) was **OOMKilled** at its 1 GiB limit. The watchdog then stopped the test.
- Cause, found with `jcmd Thread.print` on the Provider's proxy:
  - **5,916 of its 5,936 threads are `HttpClient-N-SelectorManager`**, idle in `EPoll.wait`.
  - The proxy creates a new `java.net.http.HttpClient` for each proxied call and never closes or reuses it. Each one leaves a selector thread with its stack and buffers behind.
  - The Java heap itself is small (serial GC, ~77 MB young generation), so the memory grows outside the heap.
- Memory grows with every request and **doesn't drop when idle** (see the table below).
  - The Provider's proxy is still at about 887 MiB of 1 GiB after the test, and will be OOMKilled by the next few thousand tier-2 calls.
  - The Authority's proxy has 23 threads: it hardly carries any traffic.
- This isn't only a load problem. Any long-running participant hits the limit after roughly 7,000 tier-2 calls (data exchange, pings, S3 traffic through the proxy).
- Fix in the code: one shared `HttpClient`, or close it (`HttpClient` is `AutoCloseable` since Java 21).
- Workaround: restart the pod regularly, or raise the memory limit. That only buys time.

| Time (CET) | Phase | consumer01 tier2-proxy | dataprovider01 tier2-proxy |
|---|---|---:|---:|
| 16:31 | start, 2 users | 159 MiB | 161 MiB |
| 16:38 | start, 16 users | 212 MiB | 210 MiB |
| 16:48 | end, 16 users | 672 MiB | 602 MiB |
| 16:55 | 40 users | 946 MiB | 850 MiB |
| 16:57 | OOMKilled / load stopped | 105 MiB (restarted) | 894 MiB |
| 17:11 | idle for 14 min | 215 MiB | **887 MiB** (no drop) |

**2. The CPU bottleneck predicted after the first run was confirmed.**
- At 40 users, two services ran at **87 % of their CPU limit**:
  - the Authority's `authentication-provider` (435 m of 500 m);
  - PostgreSQL `common01/pg-cluster` (436 m of 500 m).
- The Consumer's `authentication-provider` was at 78 %, Logstash at 74 %. The Keycloaks were below 32 %.
- So throughput hardly grew any more:
  - internal API calls: about 20,000 per minute with 16 users, only about 30,000–35,000 per minute with 40 (2.5× the users, about 1.6× the calls);
  - test runs: about 35 per minute with 16 users, about 47 per minute with 40 (estimated from Kibana, because the job deletion lost the pod logs).
- Raising `authentication-provider` from 500 m to 1 CPU and giving PostgreSQL more CPU would be the next step. Each external request causes about 16 internal calls, mostly at `authentication-provider` and `users-roles`; reducing that fan-out (caching) is the structural fix.

**3. Latency stayed good up to 16 users.**
- With 16 users, server-side response times grew by only 1.1–2.0× per endpoint family. The catalogue search (`xfsc-advsearch`) took 283 ms on average, the Keycloak logins 130–200 ms.
- A full test run, data exchange included, took 23.9 s (median) with 2 users and 28.0 s with 16.
- Throughput with 16 users: **37 requests/s**. In the first run it was 28/s, when the generator itself was the limit.

**4. Functional result under load: the only failures are the two known 403s.**
- 09-Credentials/14 and /22 get a 403 for `a.w`: wrong role for the participant-details endpoint.
- Everything else passes in every run up to 16 users, including contract and transfer.

**5. Logs: no errors caused by load.**
- There are exactly 4 ERROR lines per run, the same as in the first run:
  - our refused second onboarding request (409);
  - "Active credential not found" (404);
  - our negative test 05-Refusals/06 (ping to `tls.unknown…`).
- All of them are expected refusals that are logged as ERROR with a stack trace: log noise.

**6. The `crossplane-rbac-manager` restart is not caused by our load.**
- It restarted again at 17:01:24 CET, four minutes after the load was stopped, with node CPU at 11 %. The first restart was at 16:01:21.
- Both times it lost its leader-election lease ("context deadline exceeded" against the API server), one hour apart. That points to an hourly API server/etcd stall, not to the load.

**Not measured:** the 40-user phase ran 7.5 of 10 minutes; its per-request latencies are lost with the deleted jobs. The recovery phase did not run.

Folders: identity, onboarding and tier-2 paths of the SIMPL 4.0 collection, run inside dev01 (Bruno CLI pods in `g1-loadtest`). Each pod is one virtual user that runs the folders back to back.

## Screenshots (Kibana)

The three audit dashboards during the run. Times are CET.

**16 users, 16:25–16:49** (stress phase):

| Dashboard | What it shows |
|---|---|
| ![Identity and access, 16 users](img/kibana-17-stress16-keycloak.jpg) | Identity and access: 1,131 sign-ins, 1 failed, about 50 logins a minute from 16:38. |
| ![Onboarding and participant lifecycle, 16 users](img/kibana-18-stress16-api-calls.jpg) | Onboarding and participant lifecycle: 463,710 internal API calls, about 20,000 a minute, mostly `authentication-provider`. The 1,504 errors are the 4 expected refusals per run. |
| ![Data access and breach detection, 16 users](img/kibana-19-stress16-breach.jpg) | Data access and breach detection: the request-spike alert fired for the test user `m.b`; 281 KB delivered, no 401/403. |

**Whole run with the 40-user peak, 16:28–17:05:**

| Dashboard | What it shows |
|---|---|
| ![Onboarding and participant lifecycle, 40 users](img/kibana-20-peak40-api-calls.jpg) | 902,516 API calls. At 40 users (from 16:50) the rate rises only to about 30,000–35,000 a minute: the CPU limit of `authentication-provider` and PostgreSQL. It ends at 16:57, when `tier2-proxy` was OOMKilled and the watchdog stopped the test. |
| ![Identity and access, 40 users](img/kibana-21-peak40-keycloak.jpg) | 2,212 sign-ins; up to about 110 logins a minute at 40 users. |
| ![Data access and breach detection, 40 users](img/kibana-22-peak40-breach.jpg) | 6,609 requests between participants, 553 KB delivered by the S3 transfers, no 401/403. |

## Phases

| Phase | Pods | Duration | Runs | Requests | Requests/s | Failed requests | Run time median | Run time p95 |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| baseline | 2 | 5 min | 26 | 1648 | 5.5 | 52 (3.2 %) | 23.9 s | 28.1 s |
| stress | 16 | 10 min | 348 | 22193 | 37.0 | 696 (3.1 %) | 28.0 s | 32.3 s |
| peak | 40 | 10 min | 0 | 0 | 0.0 | 0 (0.0 %) | 0.0 s | 0.0 s |

## Slowest requests at the peak (16 pods) compared with the baseline

Latency in ms (percentiles from histogram buckets, so they are upper bounds). *Growth* = mean at peak ÷ mean at baseline.

| Request | Endpoint | Base p50 | Base p95 | Peak p50 | Peak p95 | Peak max | Growth | Failed at peak | Status codes at peak |
|---|---|---:|---:|---:|---:|---:|---:|---:|---|
| 12-Load-data-exchange/02-The Consumer searches the catalogue | `consumer_be/xfsc-advsearch-be/v1/selfDescriptions?q=load_query` | 200 | 500 | 300 | 750 | 849 | 1.3× | 0.0 % | 200: 348 |
| 12-Load-data-exchange/01-Consumer m.b logs in | `consumer_be/auth/realms/participant/protocol/openid-connect/token` | 200 | 500 | 300 | 750 | 1117 | 1.4× | 0.0 % | 200: 348 |
| 09-Credentials/19-Onboarder a.w logs in (Consumer) | `consumer_be/auth/realms/participant/protocol/openid-connect/token` | 200 | 750 | 300 | 750 | 966 | 1.1× | 0.0 % | 200: 348 |
| 09-Credentials/10-Onboarder a.w logs in (Provider) | `provider_be/auth/realms/participant/protocol/openid-connect/token` | 150 | 200 | 150 | 750 | 1420 | 1.5× | 0.0 % | 200: 348 |
| 04-Trust/04-Consumer pings the Provider | `consumer_be/authApi/tier1/v2/ping?fqdn=provider_tier2` | 200 | 500 | 300 | 750 | 1103 | 1.8× | 0.0 % | 200: 348 |
| 04-Trust/03-Provider pings the Consumer | `provider_be/authApi/tier1/v2/ping?fqdn=consumer_tier2` | 200 | 200 | 300 | 750 | 1264 | 2.0× | 0.0 % | 200: 348 |
| 01-Tokens/05-Consumer onboarder a.w logs in | `consumer_be/auth/realms/participant/protocol/openid-connect/token` | 200 | 500 | 300 | 750 | 962 | 1.4× | 0.0 % | 200: 348 |
| 01-Tokens/04-Provider onboarder a.w logs in | `provider_be/auth/realms/participant/protocol/openid-connect/token` | 150 | 500 | 200 | 750 | 981 | 1.2× | 0.0 % | 200: 348 |
| 01-Tokens/02-Notary m.t logs in (Authority) | `ga/auth/realms/authority/protocol/openid-connect/token` | 150 | 500 | 200 | 750 | 1245 | 1.6× | 0.0 % | 200: 348 |
| 01-Tokens/01-Tier-2 manager e.j logs in (Authority) | `ga/auth/realms/authority/protocol/openid-connect/token` | 150 | 500 | 200 | 750 | 1106 | 1.5× | 0.0 % | 200: 348 |
| 12-Load-data-exchange/05-The contract negotiation starts | `consumer_be/contract-consumption/v1/contracts` | 100 | 300 | 100 | 500 | 1028 | 1.2× | 0.0 % | 200: 348 |
| 12-Load-data-exchange/03-The Consumer opens the offering | `consumer_be/xfsc-advsearch-be/v1/selfDescriptions/load_resource_id` | 200 | 500 | 300 | 500 | 1169 | 1.3× | 0.0 % | 200: 348 |
| 04-Trust/05-Provider pings the Authority | `provider_be/authApi/tier1/v2/ping?fqdn=authority_tier2` | 100 | 150 | 150 | 500 | 761 | 1.8× | 0.0 % | 200: 348 |
| 04-Trust/02-Consumer echo says connected as CONSUMER | `consumer_be/authApi/tier1/v2/echo` | 150 | 300 | 200 | 500 | 919 | 1.5× | 0.0 % | 200: 348 |
| 04-Trust/01-Provider echo says connected as DATA_PROVIDER | `provider_be/authApi/tier1/v2/echo` | 150 | 500 | 200 | 500 | 900 | 1.3× | 0.0 % | 200: 348 |
| 12-Load-data-exchange/04-The Provider EDC offers the asset | `consumer_be/contract-consumption/v1/connectorCatalog/assets` | 100 | 200 | 100 | 300 | 661 | 1.3× | 0.0 % | 200: 348 |
| 09-Credentials/03-The Authority's public profile | `ga/authApi/tier1/v2/identity/participant` | 50 | 50 | 75 | 300 | 577 | 2.3× | 0.0 % | 200: 348 |
| 09-Credentials/20-The Consumer's active credential | `consumer_be/authApi/tier1/v2/credentials/active` | 50 | 200 | 50 | 200 | 494 | 1.3× | 0.0 % | 200: 348 |
| 09-Credentials/16-The Consumer's public profile | `consumer_be/authApi/tier1/v2/identity/participant` | 50 | 75 | 75 | 200 | 329 | 1.8× | 0.0 % | 200: 348 |
| 09-Credentials/07-The Provider's public profile | `provider_be/authApi/tier1/v2/identity/participant` | 50 | 75 | 50 | 200 | 598 | 1.4× | 0.0 % | 200: 348 |

## Mean latency by endpoint family

| Endpoint family | Baseline mean ms | Peak mean ms | Growth | Peak calls |
|---|---:|---:|---:|---:|
| `consumer_be/xfsc-advsearch-be/v1` | 211 | 283 | 1.3× | 696 |
| `consumer_be/auth/realms` | 156 | 204 | 1.3× | 1392 |
| `provider_be/auth/realms` | 118 | 154 | 1.3× | 1044 |
| `ga/auth/realms` | 93 | 134 | 1.4× | 1740 |
| `consumer_be/authApi/tier1` | 57 | 90 | 1.6× | 2784 |
| `provider_be/authApi/tier1` | 47 | 71 | 1.5× | 4524 |
| `consumer_be/contract-consumption/v1` | 47 | 60 | 1.3× | 2705 |
| `ga/authApi/tier1` | 19 | 37 | 2.0× | 1392 |
| `ga/identityManagementApi/tier1` | 25 | 29 | 1.1× | 348 |
| `{{provider_cert_url}}` | 19 | 26 | 1.4× | 348 |
| `{{authority_cert_url}}` | 20 | 26 | 1.3× | 348 |
| `{{consumer_cert_url}}` | 23 | 25 | 1.1× | 348 |
| `ga/onboardingApplicantApi/tier1` | 23 | 22 | 0.9× | 348 |
| `ga/sapApi/tier1` | 17 | 17 | 1.0× | 696 |
| `ga/onboardingManagementApi/v1` | 14 | 17 | 1.3× | 2784 |
| `ga/onboardingApplicantApi/v1` | 10 | 11 | 1.1× | 696 |

## Workloads: CPU and memory of the SIMPL services (baseline vs peak)

CPU in millicores (avg/max over the phase), *of limit* = max CPU at the peak ÷ CPU limit. Sorted by CPU growth from baseline to peak. A service near 100 % of its limit is throttled.

| Namespace | Pod | Container | Base avg | Peak avg | Peak max | Growth | CPU request | CPU limit | Peak max of limit | Peak memory Mi | Memory limit |
|---|---|---|---:|---:|---:|---:|---:|---:|---:|---:|---|
| authority01 | authentication-provider | authentication-provider | 29 | 291 | 435 | 10.0× | 500.0 | 500.0 | 87 % | 559 | 1Gi |
| consumer01 | authentication-provider | authentication-provider | 33 | 254 | 389 | 7.8× | 500.0 | 500.0 | 78 % | 571 | 1Gi |
| common01 | logstash-beats-ls-0 | logstash | 44 | 247 | 368 | 5.6× | 200.0 | 500.0 | 74 % | 1879 | 4Gi |
| consumer01 | keycloak-0 | keycloak | 25 | 211 | 322 | 8.5× | 500.0 | 1000.0 | 32 % | 691 | 2G |
| common01 | pg-cluster-0 | postgres | 159 | 333 | 436 | 2.1× | 400.0 | 500.0 | 87 % | 934 | 1Gi |
| dataprovider01 | authentication-provider | authentication-provider | 25 | 175 | 259 | 6.9× | 500.0 | 500.0 | 52 % | 554 | 1Gi |
| common01 | elastic-elasticsearch-es-node-0 | elasticsearch | 93 | 228 | 385 | 2.4× | 500.0 | 1500.0 | 26 % | 2958 | 4Gi |
| authority01 | keycloak-0 | keycloak | 20 | 132 | 194 | 6.7× | 500.0 | 1000.0 | 19 % | 921 | 2G |
| dataprovider01 | keycloak-0 | keycloak | 16 | 105 | 162 | 6.8× | 500.0 | 1000.0 | 16 % | 726 | 2G |
| common01 | elastic-elasticsearch-es-node-1 | elasticsearch | 48 | 136 | 179 | 2.8× | 500.0 | 1500.0 | 12 % | 2835 | 4Gi |
| consumer01 | tier2-proxy-0 | tier2-proxy | 24 | 82 | 121 | 3.4× | 500.0 | 500.0 | 24 % | 990 | 1Gi |
| dataprovider01 | tier2-proxy-0 | tier2-proxy | 30 | 85 | 120 | 2.8× | 500.0 | 500.0 | 24 % | 874 | 1Gi |
| dataprovider01 | simpl-edc-deployment | simpl-edc-container | 36 | 86 | 131 | 2.4× | 250.0 | 250.0 | 52 % | 321 | 1Gi |
| authority01 | tier1-gateway | tier1-gateway | 7 | 55 | 81 | 7.8× | 400.0 | 400.0 | 20 % | 323 | 1Gi |
| consumer01 | simpl-edc-deployment | simpl-edc-container | 29 | 76 | 124 | 2.6× | 250.0 | 250.0 | 50 % | 312 | 1Gi |
| authority01 | tier2-gateway | tier2-gateway | 11 | 50 | 91 | 4.5× | 400.0 | 400.0 | 23 % | 393 | 1Gi |
| consumer01 | tier1-gateway | tier1-gateway | 6 | 41 | 61 | 6.4× | 250.0 | 500.0 | 12 % | 288 | 1Gi |
| dataprovider01 | tier2-gateway | tier2-gateway | 9 | 38 | 66 | 4.2× | 250.0 | 500.0 | 13 % | 433 | 1Gi |
| consumer01 | tier2-gateway | tier2-gateway | 8 | 37 | 60 | 4.7× | 250.0 | 500.0 | 12 % | 403 | 1Gi |
| consumer01 | filebeat-beat | filebeat | 7 | 34 | 48 | 4.9× | 2.0 | 100.0 | 48 % | 87 | 1Gi |

Load generator at the peak: 60 pod samples, CPU avg 367 m, max 518 m per pod (no CPU limit).

## Nodes: max CPU % per phase

| Phase | 5j5nj | 8bb59 | fnxx6 | kq5p7 | rlwzv | sggsk | v7lcz |
|---|---:|---:|---:|---:|---:|---:|---:|
| baseline | 5 | 5 | 6 | 10 | 13 | 17 | 14 |
| stress | 31 | 28 | 32 | 31 | 40 | 36 | 31 |
| peak | 56 | 48 | 49 | 47 | 54 | 42 | 43 |

## Watchdog

```
2026-12-09T15:56:58Z WATCHDOG restart detected, deleting load jobs:
consumer01/tier2-proxy-0/tier2-proxy 1 OOMKilled
job.batch "load-20261209-163125-baseline-00-preflight" deleted from g1-loadtest namespace
job.batch "load-20261209-163732-stress-00-preflight" deleted from g1-loadtest namespace
job.batch "load-20261209-163743-s3check-06-data-exchange" deleted from g1-loadtest namespace
job.batch "load-20261209-164912-peak-00-preflight" deleted from g1-loadtest namespace
2026-12-09T16:01:24Z WATCHDOG restart detected, deleting load jobs:
dataprovider01/crossplane-rbac-manager-6f44b886bd-ntffv/crossplane 2 Error
No resources found
2026-12-09T16:12:31Z monitor done
```

## Kubernetes warning events (SIMPL namespaces)

```
dataprovider01   57m         Warning   Unhealthy                         pod/sd-ui-647766c98d-ln472                                                              Readiness probe failed: Get "http://10.240.0.29:4322/status": context deadline exceeded (Client.Timeout exceeded while awaiting headers)
consumer01       20m         Warning   Unhealthy                         pod/tier2-gateway-f57b75798-fnx8v                                                       Liveness probe failed: Get "http://10.240.13.221:8080/actuator/health/liveness": context deadline exceeded (Client.Timeout exceeded while awaiting headers)
dataprovider01   20m         Warning   Unhealthy                         pod/tier2-gateway-694dc59759-ptmbd                                                      Liveness probe failed: Get "http://10.240.0.69:8080/actuator/health/liveness": context deadline exceeded (Client.Timeout exceeded while awaiting headers)
consumer01       19m         Warning   Unhealthy                         pod/tier2-gateway-f57b75798-fnx8v                                                       Readiness probe failed: Get "http://10.240.13.221:8080/actuator/health/readiness": context deadline exceeded (Client.Timeout exceeded while awaiting headers)
dataprovider01   19m         Warning   Unhealthy                         pod/tier2-gateway-694dc59759-ptmbd                                                      Readiness probe failed: Get "http://10.240.0.69:8080/actuator/health/readiness": context deadline exceeded (Client.Timeout exceeded while awaiting headers)
consumer01       13m         Warning   FailedUpdateStatus                horizontalpodautoscaler/consumer01-consumer-iaa-tier2-gateway                           etcdserver: request timed out
common01         4m55s       Warning   FailedToRetrieveImagePullSecret   pod/confluent-operator-common01-666b6d7f86-kmjbl                                        Unable to retrieve some image pull secrets (confluent-registry); attempting to pull the image may not succeed.
dataprovider01   4m53s       Warning   OCIArtifactPullFailed             ocirepository/aws-package                                                               failed to determine artifact digest: GET https://ghcr.io/token?scope=repository%!A(MISSING)tf-controller%!F(MISSING)aws-primitive-modules%!A(MISSING)pull&service=ghcr.io: DENIED: requested access to the resource is denied
dataprovider01   3m47s       Warning   ProbeWarning                      pod/catalogue-ui-57c6bd4b47-4qlqn                                                       Readiness probe warning: Probe terminated redirects, Response body:
consumer01       89s         Warning   ProbeWarning                      pod/catalogue-ui-75b47dd9b8-fmfk5                                                       Readiness probe warning: Probe terminated redirects, Response body:
```
