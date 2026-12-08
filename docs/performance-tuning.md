# Local Simpl-Open lab: optimisations and workarounds

Every change made to get Simpl-Open 4.1 running on a laptop (kind, Apple Silicon, ~25 GiB for Docker), why it was needed, and what it measurably did. All changes are **outside** the Simpl charts: admission policies, platform add-ons and helper scripts, so the official charts stay untouched. The ones Simpl should fix upstream are marked **↑ upstream** and listed in [FINDINGS.md](installation-findings.md).

## 1. Results

| What | Before | After |
|---|---|---|
| Keycloak start (Quarkus) | 45.8 s (minutes under load) | **4.6 s** |
| Keycloak pod created → ready | 89 s | **35 s** |
| Kafka (broker, controller, entity operator) | 2.48 GiB | **0.88 GiB** |
| Apprise notification | 1.51 GiB (2 replicas) | **0.76 GiB** |
| Keycloak ×2 | 1.36 GiB | **0.77 GiB** |
| 13 Spring back ends (running in both measurements) | 6.48 GiB | **5.83 GiB (−10 %)** |
| **Comparable components in total** | | **≈ −3 GiB** |
| Node memory (whole kind node, 30 Nov 23:2x) | 20.2 GiB | 19.9 GiB, *but now with all Provider services up, several of which were crash-looping at baseline* |
| EJBCA heap | **15.7 GiB maximum** (sized from the node) | capped by a 1.5 GiB limit |
| Scheduler reservations | 94 % of node memory requested (pods refused) | 54 % |
| 19 core Simpl JVMs, amd64 under Rosetta → native arm64 (6 Dec 2026) | 521 / 562 MiB per JVM (users-roles / authentication-provider) | **380 / 411 MiB (−27 %)**, JVM start **2× faster**; details below |
| Data services (17 more images), Rosetta → native arm64 (6 Dec 2026) | 3,651 MiB free after resuming all data services; data-exchange phase 6 min 46 s | **5,672 MiB free (+2.0 GiB)**; phase **4 min 14 s (−37 %)**; details below |
| EJBCA and 5 front ends, Rosetta → native arm64 (6 Dec 2026) | EJBCA 994 MiB, `ALLOK` after 151 s | **703 MiB (−29 %), `ALLOK` after 61 s**; tests unchanged; details below |
| Dagster (webserver, daemon, 3 code locations), Rosetta → native arm64 (6 Dec 2026) | 2,193 MiB, 1,292m CPU idle | **1,599 MiB (−27 %), 468m CPU**; all code locations load; details below |
| OpenBao unsealed after a restart (8 Dec 2026, upstream CronJob vs [25-openbao-fast-unseal.yaml](local-lab/25-openbao-fast-unseal.yaml)) | 163 s (CronJob every 4 min) | **25 s** |
| EJBCA init container on every start (8 Dec 2026, upstream preconfig vs [26-ejbca-skip-preconfig.yaml](local-lab/26-ejbca-skip-preconfig.yaml)) | 7 min 11 s (boots a second EJBCA under Rosetta) | **11 s** |
| Restart until all pods ready, data services paused (8 Dec 2026) | 596 s (Rosetta, 5 Dec), 510 s (native, 6 Dec) | **390 s**, CA at 200 after 210 s; details below |

Measurements: `kubectl top` per pod, [memory/baseline-pods.tsv](local-lab/memory/baseline-pods.tsv) vs [memory/after-pods.tsv](local-lab/memory/after-pods.tsv), comparison in [memory/compare.tsv](local-lab/memory/compare.tsv).

**Compared with upstream (8 Dec 2026).** Several rows above compare one step of the work with the step before (for example Rosetta with our tuning against native with our tuning). Against the untouched upstream install of 30 Nov 2026 (official charts and images, amd64 under Rosetta, [memory/baseline-pods.tsv](local-lab/memory/baseline-pods.tsv)) and today's lab (all changes, native arm64), measured the same way (`kubectl top`, same components, [memory/upstream-vs-now-2026-12-08.tsv](local-lab/memory/upstream-vs-now-2026-12-08.tsv)):

| What | Upstream | Now | Difference |
|---|---|---|---|
| Same 77 components, memory in total | 18.6 GiB | 14.2 GiB | **−24 %** |
| 9 Simpl Java services (IAA back ends and gateways) | 4,572 MiB | 2,931 MiB | **−36 %** |
| Kafka broker | 1,639 MiB | 616 MiB | −62 % |
| Keycloak start | 45.8 s | 4.6 s | −90 % |
| OpenBao unsealed after a restart | up to 4 min (163 s) | 25 s | −85 % |
| EJBCA init container on every start | 7 min 11 s | 11 s | −97 % |
| Memory requested by the pods | 94 % of the node (pods refused) | 54 % | |
| Full Bruno run on the laptop | not possible (pods refused, EJBCA sized up to 15.7 GiB heap) | 335/335 tests, two phases | |

The upstream baseline had some services crash-looping (they use less memory then; EJBCA, for example, showed 124 MiB), so the real saving is probably a bit larger. One measurement each.

**What didn't help as much as expected:** most Simpl Spring services already had a 1 GiB limit, so the JVM default heap was only 256 MiB. Capping metaspace and code cache, C1-only JIT and 2 visible CPUs saved only ~10 % per service. A heap of 50 % of the limit made things **worse** (OOM kills with the OpenTelemetry agent) and was reverted. Pods created while it was active kept it until they were recreated: 21 Provider pods, one of them OOM-killed 10 times. **After changing an admission policy, recreate every pod that was created with the old version.**

**Returning unused heap and switching off the OpenTelemetry agent saved nothing measurable (5 Dec 2026).** [03-trust.yaml](local-lab/03-trust.yaml) now adds `-XX:MinHeapFreeRatio=10 -XX:MaxHeapFreeRatio=20` and sets `OTEL_JAVAAGENT_ENABLED=false`, `OTEL_SDK_DISABLED=true`. Three measurements, all within noise:

| Comparison | Before | After | Difference |
|---|---|---|---|
| Whole node, 22 core JVMs restarted with the new flags (20:38 → 20:53 UTC) | 16,915 MiB used | 16,780 MiB used | −135 MiB |
| 13 core Spring/Keycloak pods, `kubectl top`, vs [memory/after-pods.tsv](local-lab/memory/after-pods.tsv) (30 Nov) | 5,594 MiB | 5,693 MiB | +99 MiB |
| Memory taken by resuming the data services per group (Authority / Provider / Consumer), two-phase run before vs after (`local-phases.log`) | 1,729 / 4,659 / 2,180 MiB | 1,721 / 4,233 / 2,637 MiB | +23 MiB in total |

Why: the core services run with a 256 MiB maximum heap and the Serial collector (`jcmd VM.flags`), which already shrinks the heap after a full GC; each process uses ~520 MiB, more than half of it outside the heap (metaspace, code cache, threads), which the heap-free ratio doesn't touch. None of the 22 core JVMs loads an OpenTelemetry agent; only six data-service images bundle one (`simpl-stubs`, contracts, signing, VC issuer, wallet with the Elastic agent; one with the upstream agent). The flags stay: they do no harm, and the agent's exports (no collector in the lab, every call 404) stop. The headroom that lets the two-phase run's data phase fit came from giving the OrbStack VM 28 GiB instead of 26 GiB.

### Native arm64 images instead of Rosetta (6 Dec 2026)

Every Simpl image is published for amd64 only **(L1)**, so on Apple Silicon all Simpl services ran as x86_64 under Rosetta: 42 processes with 10.5 GiB of the 21 GiB in use, while the third-party images (Keycloak, Postgres, Kafka, OpenBao, Neo4j, Redis) were already arm64. The Simpl back ends are a Spring Boot jar on `eclipse-temurin:21.0.13…-jdk-alpine` with user 1001 and `java -jar /app.jar`, and a jar doesn't depend on the CPU. [native/build.sh](local-lab/native/build.sh) copies `/app.jar` onto the same Temurin build for arm64 (it checks the layout first and skips other images), loads the result into kind as `simpl-local/<name>:<tag>-arm64`, and the admission policy `simpl-native-images` starts the pods from it (section 3). Images with another layout (the data services: jars under `/home/simpluser` or with their own names, OpenTelemetry agents, `/__cacert_entrypoint.sh`, JDK 25, Ubuntu bases) go to [native/rebase.py](local-lab/native/rebase.py), which rebuilds the official image on the arm64 build of the same Temurin base from its own layers. Since 6 Dec 2026 the same images (and the optimised Keycloak) are also public on ghcr.io, so colleagues can pull them instead of building: [native/README.md](local-lab/native/README.md).

Spike first, same image pair on two participants (Consumer on Rosetta, Provider native), measured with fresh pods on both sides ([memory/native-spike.tsv](local-lab/memory/native-spike.tsv)):

| Measurement | Rosetta (amd64) | Native (arm64) | Difference |
|---|---|---|---|
| Memory after ~15 min, users-roles-be / authentication-provider-be | 521 / 562 MiB | 380 / 411 MiB | **−27 %** |
| JVM start (`process running for`), users-roles-be / authentication-provider-be | 25.1 / 49.2 s | 11.0 / 26.2 s | **−56 % / −47 %** |
| Bruno 07-Users-and-roles, sum of 9 comparable requests (median of 3 warm runs) | 782 ms | 556 ms | **−29 %** (mostly logins: a.w 296 → 161 ms) |
| Pod created → ready | 126 s | 126 s | none: set by the probe timing, not the JVM |

Rolled out to all 19 core workloads (IAA back ends, tier-1/tier-2 gateways, tier-2 proxies of the three participants, 9 images): every pod ready on `aarch64`, OpenBao secrets injected, CA 200, core Bruno run **111/111 requests, 225/225 tests** (10:07 UTC; [tests/reports/2026-12-06](tests/reports/2026-12-06/REPORT.md) now holds the later full run below). The 19 JVMs dropped from **8,622 MiB to 5,531 MiB** and the node's available memory rose from 8.7 to 11.8 GiB ([memory/native-rss-before.tsv](local-lab/memory/native-rss-before.tsv), [memory/native-rss-after.tsv](local-lab/memory/native-rss-after.tsv)). Part of that −3.1 GiB is only because the pods were freshly started (the old ones had run 13 h); the like-for-like saving from the spike is ~140 MiB per JVM, **≈ 2.5 GiB for the 19**.

**Two-phase run with data exchange, same measurement points** (`MemAvailable` that [tests/local-phases.sh](tests/local-phases.sh) logs before resuming each group of data services; the data services themselves still on Rosetta; for the data services natively see below):

| Point in the run | 5 Dec 22:04 (Rosetta) | 6 Dec 10:34 (19 core JVMs native) | 6 Dec 11:09 (+ native federated catalogue) |
|---|---|---|---|
| Start of phase B | 10,790 MiB free | 12,684 MiB | 12,542 MiB |
| After the Authority's data services | 9,265 MiB | 11,196 MiB | 10,935 MiB |
| After the Provider's | 4,900 MiB | 6,793 MiB | 6,932 MiB |
| After the Consumer's | **1,767 MiB** | **3,905 MiB** | **3,807 MiB** |
| Phase A (111 core requests), summed response time | 17.3 s | 12.7 s | 12.5 s |
| Phase B (61 data-exchange requests), summed response time | 96.9 s | 79.0 s | 74.1 s |
| Whole run (incl. resume and restore) | 623 s | 564 s | 554 s |
| Result | 333/335 tests | 333/335 tests | **335/335 tests** |

Both earlier runs failed only at 06/11 "The data offering is published": the SD tooling gave up on the federated catalogue (`timeout executing POST …/fc/self-descriptions`, 503 after 17.8 s) although the offering arrived. The catalogue (`catalogue-be`) has its own layout (`/fc-service-server.jar`, user `dockerUser`, `/files`), rebuilt by [native/catalogue.Dockerfile](local-lab/native/catalogue.Dockerfile); its pod keeps its own command (`source /vault/secrets/config.txt && java -jar …`). Natively the publish answered **200 after 15.6 s** and the whole collection passed, **167/167 requests, 335/335 tests** ([tests/reports/2026-12-06](tests/reports/2026-12-06/REPORT.md)). One run, and the margin is small: a slower moment may still hit the timeout. The catalogue's first start still fails once because it is now ready before the schema manager (L43); Kubernetes restarts it.

**Data services native too (6 Dec 2026, 12:50 UTC).** The 17 data-service images (EDC connector and adapter, contracts, SD tooling and validation, catalogue client and query mapper, signer, VC issuer, wallet, schema and vocabulary managers, data quality, stubs, orchestration gateway) don't fit `build.sh`'s fixed Dockerfile. [native/rebase.py](local-lab/native/rebase.py) rebuilds each on the arm64 Temurin base it was built on (Alpine or Ubuntu 26.04, JDK 21 or 25) from the official image's own layers; `build.sh` hands every image it can't rebuild itself to it. Checked by listing both file systems: 8 of 17 identical, the others differ only in `/lib64` (the amd64 loader link, Ubuntu bases) and, for gateway-oauth2-client, in the group of `/app.jar`, as with the core images. All 17 are in the `simpl-native-images` list; pods that start with `java -jar /home/simpluser/app.jar` get that command, the others bring their own. Same two-phase run as above, before and after (`local-phases.log`, [tests/reports/2026-12-06](tests/reports/2026-12-06/REPORT.md)):

| Point in the run | 6 Dec 12:11 (core native, data services Rosetta) | 6 Dec 12:50 (data services native too) |
|---|---|---|
| Start of phase B | 12,525 MiB free | 12,592 MiB |
| After the Authority's data services | 10,761 MiB | 10,947 MiB |
| After the Provider's | 6,774 MiB | 8,085 MiB |
| After the Consumer's | **3,651 MiB** | **5,672 MiB (+2.0 GiB)** |
| Phase B (resume, wait for ready, data-exchange requests) | 6 min 46 s | **4 min 14 s** |
| Phase B requests, summed response time | 67.9 s (61 requests) | **40.9 s** (60; one poll round fewer) |
| 06/11 "The data offering is published" (SD tooling gives up at 17.8 s) | 13.7 s | **8.1 s** |
| Whole run (incl. restore and UI check) | 708 s | **556 s** |
| Result | 335/335 tests, 32/32 endpoints | **335/335 tests, 32/32 endpoints** |

Every data-service pod of the run started from its `simpl-local/…-arm64` image (kubelet `Pulled` events), no crash loops; the only warnings are readiness probes failing during start, as before. The publish step that failed twice on Rosetta now has more than twice the margin to the SD tooling's timeout. One run each.

**EJBCA and five front ends native too (6 Dec 2026, 17:37 UTC).** These are not built on Temurin, so [native/rebase.py](local-lab/native/rebase.py) got modes that put the official image's own layers on the arm64 build of the base it was built `FROM`, and stops if any reused layer still holds an x86-64 binary outside the paths allowed per image:

- **EJBCA** (`keyfactor/ejbca-ce:8.2.0.1`): Keyfactor's base (AlmaLinux 8.8 minimal, a jlink'd Java 11) has no arm64 build, so [native/ejbca-base.Dockerfile](local-lab/native/ejbca-base.Dockerfile) rebuilds it from the AlmaLinux 8.8 vault with the same 175 packages at the same versions and the same JDK modules; the WildFly and EJBCA layers go on top unchanged (deleted files and emptied directories in those layers are deleted with `rm` before each). Only WildFly's unused x86-64 native helpers under `modules/system/layers/base/` stay.
- **nginx front ends** (schema-manager-fe, vocabulary-manager-fe, simpl-files): on the arm64 build of the same `nginx-unprivileged` tag; the layers add only HTML, JavaScript and configuration.
- **Node front ends** (sd-tooling-fe, catalogue-client-fe): on the arm64 `node:22` image; [native/node-arm64.sh](local-lab/native/node-arm64.sh) adds the arm64 build of every native npm package (sharp, rollup, esbuild, …) at the same version next to the x64 one.

| EJBCA | Rosetta | Native arm64 |
|---|---|---|
| Memory, same container started alone (`docker stats`, CA ready) | 994 MiB | **703 MiB (−29 %)** |
| WildFly boot | 33.8 s | **7.5 s** |
| Until the health check answers `ALLOK` | 151 s | **61 s** |
| Memory in the cluster (`kubectl top`) | 1,068 MiB (after 20 h) | 653 MiB (after 11 min) |

In the cluster EJBCA starts with its vault-injected secrets, PostgreSQL and the three CAs (ManagementCA, OnBoardingCA, SimplCA) as before; the four front ends in the UI check load from the arm64 images, vocabulary-manager-fe was checked on its own (HTTP 200). Same two-phase run ([tests/reports/2026-12-06-native-ejbca](tests/reports/2026-12-06-native-ejbca/REPORT.md)): **335/335 tests, 32/32 endpoints**; free memory after resuming the data services **5,884 MiB** (5,672 MiB in the 12:50 run); whole run 574 s (556 s), data-exchange phase 4 min 34 s (4 min 14 s) — within run-to-run noise, with EJBCA restarted 11 min before. The tests' summed response times moved by a few seconds both ways, spread over single requests (largest: +0.9 s on one refusal test). One run.

**The six governance and IAA front ends native too (6 Dec 2026, 20:30 UTC).** Onboarding, users-roles, consent-management, authentication-provider, identity-provider and security-attribute-provider are built on the Docker Hardened Image `dhi.io/nginx:1.31.10-alpine3.24` (needs `docker login dhi.io`). Docker rebuilt that tag since with another layer layout, so [native/rebase.py](local-lab/native/rebase.py) drops the 5 base layers and puts the images' own layers (web app, nginx template) on the arm64 build of the same tag (`--skip 5 --onto`; same nginx 1.31.10, Alpine 3.24, user 65532). All 10 pods (Authority 5, Provider 3, Consumer 2) run on `aarch64`, and all 10 pages answer 200 (title and base path checked for onboarding and consent management). Memory hardly changes (nginx, ~6 MiB each).

**Dagster native too (6 Dec 2026, 21:20 UTC).** Dagster publishes arm64 images only from 1.13.23 on; the Provider's orchestration platform pins 1.12.8. Dagster's own image (`dagster/dagster-celery-k8s`, webserver and daemon) is rebuilt by [native/dagster.Dockerfile](local-lab/native/dagster.Dockerfile) with the 182 package versions `uv pip freeze` lists in the official image, on the arm64 build of the same Python base (3.10.19, Debian trixie). Simpl's three code locations (template-code-location-utils 0.5.2, dagster-workflow-template 0.1.0, semaphoreui-deployer-service-chart 0.2.3) are Python images built with uv: [native/rebase.py](local-lab/native/rebase.py) now replays such builds on the arm64 `python:3.12.14-slim-bookworm` with their own project files, so `uv sync` installs exactly what each `uv.lock` pins. Each rebuild matches its original in package list, file owners and modes under `/app`, user, Python and Dagster version, command and port, and has no x86-64 binary left. All 11 Dagster pods (5–7 webservers by the HPA) run on `aarch64` with their vault secrets; the webserver loads all three code locations (22, 1 and 1 jobs) and all 8 required daemons report healthy; the daemon's sensors only failed on their first tick while the code servers were restarting.

| Dagster pods, idle (`kubectl top`) | Rosetta, after 1.5 h | Native arm64, after 30 min |
|---|---|---|
| template-code-location | 667 MiB, 314m | 480 MiB, 126m |
| application-template-code-location | 305 MiB, 321m | 204 MiB, 69m |
| semaphore-ui | 248 MiB, 403m | 196 MiB, 140m |
| daemon | 151 MiB, 141m | 134 MiB, 83m |
| webserver (each) | ~164 MiB, ~23m | ~117 MiB, ~10m |
| **Total (5 webservers)** | **2,193 MiB, 1,292m** | **1,599 MiB (−27 %), 468m** |

One measurement each. Memory is the firmer number; the CPU figures also depend on the rest of the node (57 % CPU busy during the Rosetta reading, 17–27 % around the native one), so the CPU drop is not all Rosetta. The code-location images are as large as the originals (up to 5 GB: their build installs a C toolchain and copies the venv twice), so the first `kind load` takes several minutes.

Not covered: the front ends' init containers (copy the web app and exit) keep the official images; Dagster's init containers already run on arm64. The lab now runs different image builds than an amd64 cluster such as STACKIT, with the same jars and web assets; [scan-images.sh](local-lab/scan-images.sh) keeps scanning the official amd64 images.

**No more OOM kills of authentication-provider-be (checked 6 Dec 2026, 16:50 UTC).** Under Rosetta, `authority/authentication-provider-be` hit its 1 GiB limit every 1–2 h. The node's kernel log has three such kills on 6 Dec alone, at 05:32, 07:38 and 08:52 UTC, each at 977 MiB resident (`Memory cgroup out of memory: Killed process … (java) … anon-rss:1000632kB`). The native pod has run since the rollout at 09:39 UTC: **7 h 10 min, 0 restarts, 0 OOM events** in its cgroup (`memory.events`), through all five two-phase runs of the day. Its memory is **459 MiB now, with a peak of 601 MiB** (`memory.peak`, 59 % of the limit). That is four times as long as it used to survive, but not yet proof that there is no slow leak; to check again, look at the pod's restarts (`kubectl -n authority get pod`) and run `cat /sys/fs/cgroup/memory.peak /sys/fs/cgroup/memory.events` in the container.

### Full restart and test, all images native (8 Dec 2026)

All 153 containers run arm64: Simpl's 76 from the `simpl-local/…-arm64` builds, the other 77 from 46 multi-arch images (checked with `crictl inspecti`).

**Why the start was slow.** The timeline of a restart (`docker stop`/`start simpl-control-plane`, readiness per pod) showed two upstream delays, both now fixed in the lab:

- OpenBao starts sealed and the CronJob `watch-openbao-replicas` unseals it only every 4 minutes (finding L53). Unsealed after **163 s**; meanwhile every pod with `vault:` secrets crashed and went into Kubernetes' growing restart backoff. [25-openbao-fast-unseal.yaml](local-lab/25-openbao-fast-unseal.yaml) checks `/v1/sys/seal-status` every 5 s and runs the same unseal steps: unsealed after **25–41 s**. (A first version called the `bao` CLI every 3 s and cost ~0.3 CPU on the busy node; the HTTP check costs next to nothing.)
- EJBCA's init container boots a complete second EJBCA under Rosetta on every start, only to find "already bootstrapped" (finding L54): **7 min 11 s**, while the real EJBCA then started in 18 s. [26-ejbca-skip-preconfig.yaml](local-lab/26-ejbca-skip-preconfig.yaml) checks for the Secret the bootstrap creates last and exits at once: **11–18 s**.
- The kubelet's crash-loop backoff is capped at 20 s ([kind-simpl.yaml](local-lab/kind-simpl.yaml); existing node: `/var/lib/kubelet/config.yaml`), so pods retry soon after their dependencies answer. Its effect alone was not measured.

**Restart with the data services paused** (the lab's default; 08:30:40 UTC, all three changes): **all 90 pods ready after 390 s**, OpenBao unsealed after 25 s, EJBCA's init 11 s, the CA answered 200 after 210 s; node 15.4 GiB used. Earlier restarts in the same state took 596 s (Rosetta, 5 Dec) and 510 s (native, 6 Dec, restore test); upstream was never measured, because on a laptop it never reached a state with all pods ready.

**Full test after it** (`REPORT_DIR=tests/reports/2026-12-08-paused PHASES=1 tests/run-all.sh`, [report](tests/reports/2026-12-08-paused/REPORT.md)): **167/167 requests, 335/335 tests, 32/32 endpoints** in 757 s (phases A and B 463 s, restore 148 s, UI endpoint check 145 s; a read-only browser check of another session overlapped phase A). Node at most 22.1 GiB, at least 5.3 GiB free, load at most 23. The browser check of all 17 frontends afterwards, with the data-service back ends up: **17/17** ([checklist with screenshots](tests/reports/2026-12-08-e2e-all/CHECKLIST.md)).

**Everything at once is possible, but not stable.** In the morning the node had been stopped with every data service running; after the start all 139 pods were ready after 925 s, and `LOCAL_SKIP= tests/run-all.sh` passed all folders in one pass: 168/168 requests, 335/335 tests, 32/32 endpoints in **231 s** ([report](tests/reports/2026-12-08/REPORT.md)), node at 26.1 GiB with at least 1.35 GiB free. The second restart in that state (with the OpenBao watcher and the backoff cap) needed 1,022 s: the VM swapped (~27 MB/s read back), load 85–250 on 10 CPUs, the API server was killed once (07:46 UTC) and the bank-vaults webhook timed out once (07:57, so one EJBCA pod started without its secrets, L25). 28 GiB is the limit for all services; the two-phase run stays the default.

## 2. Platform (cluster add-ons)

| Change | File | Why |
|---|---|---|
| Single-node kind, 250 pods, **leader election off** | [kind-simpl.yaml](local-lab/kind-simpl.yaml) | Controller-manager and scheduler lost leader election under load and restarted in a loop |
| Crash-loop backoff capped at 20 s (`crashLoopBackOff.maxContainerRestartPeriod`, Kubernetes ≥ 1.35) | [kind-simpl.yaml](local-lab/kind-simpl.yaml) | After a restart the back ends crash until OpenBao, Keycloak and Postgres answer; the default backoff (up to 5 min) kept them waiting long after that |
| OpenBao unsealed within seconds (Deployment `openbao-fast-unseal`) | [25-openbao-fast-unseal.yaml](local-lab/25-openbao-fast-unseal.yaml) | Simpl unseals only by a CronJob every 4 min: 163 s → 25 s after a restart **↑ upstream (L53)** |
| MetalLB (L2 only, FRR off) | [01-prerequisites.sh](local-lab/01-prerequisites.sh) | LoadBalancer IPs for ingress and the tier-2 gateways; the FRR/BGP part crash-looped and isn't needed |
| ingress-nginx with `--enable-ssl-passthrough` | 01-prerequisites.sh | Kafka external listeners are passthrough ingresses **↑ upstream (L29)** |
| metrics-server | 01-prerequisites.sh | IAA charts create 12 HPAs **↑ upstream (L24)** |
| nfs-server-provisioner as StorageClass `nfs` | [05-storage.sh](local-lab/05-storage.sh) | ReadWriteMany volumes |
| SeaweedFS as S3, 3 buckets | [06-s3.yaml](local-lab/06-s3.yaml) | MinIO no longer publishes images **↑ upstream (L13)** |
| Private domain `simpl.test`: `simpl-dns` on the Mac + CoreDNS template/hosts in the cluster | [dns/Corefile](local-lab/dns/Corefile), [09-coredns.yaml](local-lab/09-coredns.yaml), [14-tier2-dns.sh](local-lab/14-tier2-dns.sh) | No public domain needed and no router DNS-rebind issues; tier-2 names resolve to their own gateway IPs |
| `simpl-ingress-443` (socat on 127.0.0.1:443) | 01-prerequisites.sh | The Mac can't reach the kind network directly |
| Local CA, **name-constrained to `*.simpl.test`**, trusted in the macOS keychain | [02-local-ca.yaml](local-lab/02-local-ca.yaml) | Trusted HTTPS without Let's Encrypt; safe to trust |
| Corporate proxy CA (if `corporate-ca.pem` exists) in node + trust bundle | 01-prerequisites.sh, [03-trust.yaml](local-lab/03-trust.yaml) | TLS inspection (SASE/Zscaler) broke chart downloads **↑ upstream (L11)** |

## 3. Admission policies (native Kubernetes MutatingAdmissionPolicy, no Kyverno)

| Policy | File | What it does | Why |
|---|---|---|---|
| `simpl-inject-local-ca` | [03-trust.yaml](local-lab/03-trust.yaml) | Mounts the CA bundle (PEM + JKS) into every container and init container; sets `JAVA_TOOL_OPTIONS` (truststore, metaspace 256m / Neo4j 512m, code cache 96m, C1 JIT, 2 CPUs, 512k stacks, heap-free ratio 10/20) and `OTEL_JAVAAGENT_ENABLED=false` / `OTEL_SDK_DISABLED=true`, `SSL_CERT_FILE`, `NODE_EXTRA_CA_CERTS`, `REQUESTS_CA_BUNDLE`, `VAULT_CACERT` | No chart has a custom-CA option **↑ upstream (L9)**; JVMs sized themselves from the node |
| `simpl-cap-memory-requests` | [12-cap-requests.yaml](local-lab/12-cap-requests.yaml) | Memory **requests** > 256 Mi → 256 Mi; CPU **requests** > 50m → 50m, for containers and init containers | Charts reserve 2 Gi per pod despite `resourcePreset: low` **↑ upstream (L21)**; with all four agents CPU requests reached 10/10 CPUs at ~2 CPUs real use, so the Consumer stayed Pending **↑ upstream (L32)** |
| `simpl-relax-liveness` | [13-relax-probes.yaml](local-lab/13-relax-probes.yaml) | Liveness 10 s / 20 s / 30 failures; startup 10 s / 10 s / 60 failures (also for the vault webhook) | Emulated JVMs were killed before finishing start-up **↑ upstream (L23, L25)** |
| `simpl-memory-tuning` | [15-memory-tuning.yaml](local-lab/15-memory-tuning.yaml) | Limits where missing (Keycloak 1 Gi, EJBCA 1.5 Gi, Strimzi operator 512 Mi, others 768 Mi), Kafka 4 Gi → 1280 Mi, Neo4j heap 384m / page cache 256m, Keycloak heap 60 % | No limits on several big JVMs; EJBCA heap 15.7 GiB |
| `simpl-single-node-affinity` | [20-single-node-affinity.yaml](local-lab/20-single-node-affinity.yaml) | Removes the OpenBao agent injector's pod anti-affinity | Its 2 replicas can't share one node; scaling to 1 by hand was undone by Argo CD **↑ upstream (L20)** |
| `simpl-postgres-failsafe` | [23-postgres-failsafe.yaml](local-lab/23-postgres-failsafe.yaml) | Sets Patroni `failsafe_mode: true`, `ttl: 60`, `retry_timeout: 25` on the `postgresql` resource | Patroni demoted the only Postgres 25 times when the API server was slow, and every demotion crashed all back ends **↑ upstream (L33)** |
| `simpl-keycloak-optimized` | [18-keycloak-optimized.yaml](local-lab/18-keycloak-optimized.yaml) + [keycloak-optimized/](local-lab/keycloak-optimized/) | Pre-built image (providers baked in, `kc.sh build`), `start --optimized`, explicit command (needed by the vault webhook), no `init-spi` download, DEBUG → INFO | Keycloak rebuilt itself on every start **↑ upstream (L26)** |
| `simpl-native-images` | [native/native-images.yaml](local-lab/native/native-images.yaml) + [native/build.sh](local-lab/native/build.sh) | For pods whose image is in its list: swaps in `simpl-local/<name>:<tag>-arm64` (`IfNotPresent`) and, if the pod has no command of its own, sets it explicitly (needed by the vault webhook). 19 core workloads, the federated catalogue, 17 data-service images, EJBCA, 11 front ends and 4 Dagster images (EJBCA gets `/opt/keyfactor/bin/start.sh`, the front ends keep their own entrypoint, the Dagster code locations get the first word of their args). Pods only, so Argo CD sees no drift; `01-prerequisites.sh` builds and applies it on Apple Silicon only. Off: delete the binding and restart the pods | Simpl images are amd64 only and ran under Rosetta: −27 % memory and 2× faster JVM start natively **↑ upstream (L1)** |
| `simpl-ejbca-skip-preconfig` | [26-ejbca-skip-preconfig.yaml](local-lab/26-ejbca-skip-preconfig.yaml) | EJBCA's init container `ejbca-init` first checks for the Secret `ejbca-rest-api-secret` (created last by the bootstrap) and exits if it exists; otherwise it runs the original entrypoint. Keeps the vault-env wrapper. Pods only, so Argo CD sees no drift | The init container booted a complete second EJBCA under Rosetta on every start: 7 min 11 s → 11 s **↑ upstream (L54)** |

## 4. Runtime adjustments (manual, reverted by an Argo CD sync)

| Change | Command | Why |
|---|---|---|
| Apprise 2 → 1 replica | `kubectl -n common scale deploy apprise-notification-apprise --replicas=1` | 760 MiB per replica |
| Pause the data-exchange workloads (EDC, contract, catalogue, schema, vocabulary, orchestration platform) | [22-pause-data-services.sh](local-lab/22-pause-data-services.sh) `pause` / `resume` / `status` | All four agents need more than 26 GiB; onboarding only needs IAA. Pausing took the node from 90 % to 60 % memory **(L34)** |

## 5. Operational helper scripts

| Script | Use |
|---|---|
| [11-fix-openbao-init-pvc.sh](local-lab/11-fix-openbao-init-pvc.sh) | Recreate OpenBao's RWX init volume on `nfs` **↑ upstream (L10)** |
| [16-sync-pg-passwords.sh](local-lab/16-sync-pg-passwords.sh) | Compare DB passwords in OpenBao with the ones the Postgres operator enforces |
| [17-fix-missed-vault-injection.sh](local-lab/17-fix-missed-vault-injection.sh) | Recreate pods that started without their OpenBao secrets **↑ upstream (L25)** |
| [19-release-liquibase-locks.sh](local-lab/19-release-liquibase-locks.sh) | Release stale Liquibase locks after forced restarts **↑ upstream (L30)** |
| [21-reset-service-db.sh](local-lab/21-reset-service-db.sh) | Back up and reset one service database whose migration was left half-applied, then let the service migrate from scratch **↑ upstream (L31)** |
| [50-onboard.sh](local-lab/50-onboard.sh) | Onboard Provider and Consumer through the real tier-1 APIs: templates, applicant + request + PDF + submit, NOTARY approval, keypair + CSR + credential + install **(L35)** |
| [24-fix-kubectl-job-role.yaml](local-lab/24-fix-kubectl-job-role.yaml) | Creates the ClusterRole the Consumer's secret-sync hook is bound to (chart names it wrongly); unblocks Consumer syncs **↑ upstream (L36)** |
| [check-endpoints.sh](local-lab/check-endpoints.sh) | Check all endpoints (DNS, TLS, HTTP, ready pods, tier-2) |
| [scan-images.sh](local-lab/scan-images.sh) | Trivy scan of all running images |
| [show-credentials.sh](local-lab/show-credentials.sh), [save-to-1password.sh](local-lab/save-to-1password.sh) | Logins → local file (mode 600) / 1Password vault Simpl-Open |

## 6. Values that differ from the official examples

| Value | Official example | Lab | Why |
|---|---|---|---|
| `secrets.role` | `<role_name>` (free choice) | `simpl-role` | Must be `<secretEngine>-role` **↑ upstream (L17)** |
| `resourcePreset` | `default` | `low` | Fit on one node |
| `kafka.ha`, `pg_cluster.ha`, `openbao.ha` | `true` | `false` | One node |
| `monitoring.enabled` / `*_monitoring.enabled` | `true` | `false` | ELK needs ~6 GiB |
| `pg_admin.enabled` | `true` | `false` | Not needed |
| `eidas.enabled` | `true` | `false` | External eIDAS demo node not needed **↑ upstream (L8)** |
| `development.enableAutomaticInitialization` | not in the example | `true` | Replaces 6 manual HTTP calls |
| `dataprovider_infrastructure.enabled` | `false` | `false` | OVH/Crossplane stack |
