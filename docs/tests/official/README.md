# Official Simpl test suite against our STACKIT install

Can the Simpl test team's own automation ([simpl-open/testing](https://code.europa.eu/simpl/simpl-open/testing)) run against our install, and how does it compare with our Bruno collection (`~/Documents/bruno/SIMPL`, run by `../run-all.sh`)?

> **STACKIT was torn down on 5 Dec 2026** after this run. Rebuild it (`../../stackit/README.md`) before running the suite again.

**Short answer (5 Dec 2026):** yes, `simpl-iaa-test-automation` runs against STACKIT without code changes. Only our dataspace config is needed. The read-only part of its smoke suite passes **50/50 scenarios** (224 steps, about 25 s, 1:21 min with the Maven build). The other 7 smoke scenarios are tagged `@non_destructive` but still write to the dataspace, so they were not run (see [below](#what-was-not-run-and-why)). `simpl-test-automation` (data exchange) was assessed but not run: it has no destructive/non-destructive tags and mostly writes.

## How to run it

Prerequisites (once):

```bash
git clone https://code.europa.eu/simpl/simpl-open/testing/simpl-iaa-test-automation.git ~/projects/simpl-open/repos/simpl-iaa-test-automation
```

- Java 21 (Temurin is installed) and Maven 3.9. There is no Maven wrapper in the repo; a Maven binary is in `~/.local/share/apache-maven-3.9.11` (the script finds it if `mvn` isn't on the `PATH`). The first build downloads about 350 MB into `~/.m2`. The Simpl artifacts (`simpl-api-iaa`, `simpl-http-client`) come from the public code.europa.eu package registry, so no login is needed.
- Branch `main` (b4b19d02, simpl-common 2.16.0, project 2.13.0), which matches the 4.1 line. `develop` already uses simpl-common 3.4.0, the next release.
- The demo password in `../../stackit/.demo-user-password` (mode 600). Written by a STACKIT install; deleted with the teardown on 5 Dec 2026, so a run needs a rebuild first (the script stops with "Missing …").

Run:

```bash
~/projects/simpl-open/tests/official/run-iaa-smoke.sh
```

Output goes to `reports/<date>/`: `SUMMARY.md` (one row per scenario), `cucumber.json` and `mvn-test.log` (all mode 600).

As part of the daily run: `OFFICIAL=1 tests/run-all.sh` (STACKIT only; skipped with a note if `TARGETS` doesn't include `stackit`). It runs in the background next to the Bruno runs and writes into `tests/reports/<UTC date>/official-stackit/`. `REPORT.md`/`.html` then gets a section **Official Simpl IAA suite (STACKIT)** with the score, links to the scenario list and the Maven log, and each failing scenario with its first failing step.

Files here:

| File | Purpose |
|---|---|
| `stackit.yaml` | Dataspace config for STACKIT: agents `authority` and `consumer` with their URLs, organisations (`Authority`, `Local Consumer`), tier-2 hosts and the demo users with their roles. **No passwords.** The script copies it into the repo as `src/test/resources/environments/stackit.yaml` and selects it with `-Denv=stackit`. |
| `run-iaa-smoke.sh` | Builds the passwords into `ENVIRONMENTS_PATCH` (a JSON Patch over the config, held in memory only), runs `mvn test`, scans the log and report for the password (and deletes the log if it finds it), and writes the summary. |
| `summarize.py` | Turns `cucumber.json` into `SUMMARY.md`. |

Safety settings in the script:
- `unset KUBECONFIG`: the suite reads `KUBECONFIG` as kubeconfig *content* and would otherwise build a Kubernetes client. It uses that client to edit ConfigMaps and restart deployments. Our config also sets `deployment.type: LOCAL`, so no Kubernetes calls are made.
- `cleanup.enabled: false`: cleanup works by deleting rows through PostgREST, which our install doesn't have. It must never delete anything on STACKIT anyway.
- `REQUEST_LOG_DETAIL=URI`, `RESPONSE_LOG_DETAIL=STATUS`: by default the suite logs whole requests and responses. That would put the password (token form body) and access tokens into the log.
- `and not @destructive` is always added to the tag expression. Other selections: `TAGS='@usersroles and @rbac' ./run-iaa-smoke.sh`.

### Point it at another install

Copy `stackit.yaml` and change the domain and organisations. Read the organisation names with `GET /identityManagementApi/tier1/v2/participants` as `m.t`. For the local lab (`simpl.test`) you'd also need the mkcert CA in the Java truststore. Token requests use `relaxedHTTPSValidation`, but the API clients may not. This hasn't been tried, because the local lab is in use by another session.

## Which tests ran

The README's suite "smoke integrated" is `@trustComponents and @lvl_smoke and @non_destructive`: **57 scenarios**. We ran the 50 of them that are also tagged `@rbac`:

`@trustComponents and @lvl_smoke and @non_destructive and @rbac and not @destructive`

These 50 scenarios check that every protected IAA endpoint refuses a caller who isn't logged in (401), has the wrong role (403) or sends a malformed query (400). Their `Given the following participant / credentials / keypairs / roles …` steps only fill in-memory state with made-up IDs and write nothing. Every POST/PUT/PATCH they send comes from an anonymous or wrong-role user, so a correct install refuses it.

| Component (agent) | Scenarios | Endpoints checked |
|---|---|---|
| Authentication provider (`/authApi`, Consumer) | 19 | automatic renewal get/set, identity attribute sync, credential install, CSR submit, keypair list/active/algorithm/renew |
| Identity provider (`/identityManagementApi`, `/identityApplicantApi`, Authority) | 15 | participant list/details/CSR, CSR replace, issue credential, list credentials, credential status PATCH, default renewal config |
| Users & roles (`/userApi`, Authority and Consumer) | 13 | create/update role, role identity attributes, role requests (get/search, malformed), roles search (bad request), users get/search |
| Onboarding (`/onboardingManagementApi`, `/onboardingApplicantApi`, Authority) | 3 | eIDAS attributes (wrong role, anonymous), session user info |

## Result

**5 Dec 2026, STACKIT: 50/50 scenarios passed** ([SUMMARY.md](reports/2026-12-05/SUMMARY.md)).

- 73 HTTP calls: 23 Keycloak logins (200), then 27 × 401, 22 × 403 and 1 × 400. Every non-login call was refused as the scenario expected. No call succeeded with a write.
- Hosts: `authority.be.authority.simplhack.runs.onstackit.cloud` and `participant.be.consumer.simplhack.runs.onstackit.cloud`, all through the public tier-1 gateway.
- Config check: the demo users of the official config (`e.j`, `m.t`, `m.f`, `m.m`, `f.a`, `s.d`, `s.m`, `s.v`; `a.w`, `t.w`, `m.b`, `j.r`, `s.p`, `s.v`) exist on STACKIT with the same e-mail addresses and roles. The one difference: `s.m` also has `GA_SCHEMA_VIEWER`. The suite logs in with the e-mail address through client `frontend-cli`, the same way Bruno does.
- No test code was changed. The config file and `-Denv` were enough.

## What was not run, and why

The 7 scenarios in `src/test/resources/smoke/` are tagged `@non_destructive`, which the repo defines as "only inserts or reads data". On a shared install they still change state, partly in ways that break it:

| Scenario | What it would do on STACKIT |
|---|---|
| `Onboarding.feature`: onboarding non-regression | creates a keypair on the Consumer, onboards it again (request, approval, CSR, credential) and **installs the new credential on the Consumer** |
| `Credentials.feature` | **suspends** the Consumer's credential (tier-2 fails) and then reactivates it |
| `ABAC.feature` (2) | overwrites the Consumer's identity attributes at the Authority, once with an **empty list**; uses the `cli` service account and tier-2 mTLS as the agent |
| `Sync-identity-attributes.feature` | creates identity attributes, assigns them to the Consumer, syncs |
| `Users-roles.feature` | creates a user (password `Passw0rd!`) and a role, assigns identity attributes, syncs |
| `Participant-details.feature` | creates a participant through `POST /identityManagementApi/tier1/v2/participants` |

They would also need what our config leaves out: the secret of the `cli` service account (`service-account-cli` in each realm), Keycloak service accounts (`onboarding-sa`, `test-client`), and tier-2 client certificates. With PostgREST missing, nothing would be cleaned up afterwards. Run them only on a throwaway install that we can reset, never on the hackathon cluster. The same goes for the `@lvl_regression` suites.

## How it maps to the Bruno collection (folders 00–06)

| Bruno folder | Official IAA smoke (as run) | Comment |
|---|---|---|
| 00-Preflight (realms answer, gateway refuses a call without a token) | ≈ covered | the 27 anonymous scenarios are a much broader "refuses without a token", per endpoint |
| 01-Tokens (logins + roles) | partly | 23 logins with role assertions (`loginUserWithoutAnyRoles` checks the token's roles); no applicant login |
| 02-Governance-Authority (templates, approvals, participants) | ✗ positive flow | only refusals for participants, CSR, credentials, renewal config |
| 03-Applicant | ✗ | only the anonymous call to the session user info |
| 04-Trust (echo, ping, tier-2 mTLS, active keypair) | ✗ positive flow | refusals on keypair/credential endpoints only; tier-2 checks are in the excluded ABAC/Credentials scenarios |
| 05-Refusals (6 negative tests) | **✓ much wider** | 50 refusals across 4 components vs our 6; different cases: Bruno also checks a forged token, a token from another agent and a second request (409) |
| 06-Data-exchange | ✗ | not an IAA topic: `simpl-test-automation` |
| — | Provider agent | the official config has only Authority + Consumer; Bruno covers all three |

In short, the two complement each other. Bruno proves the install works end to end: onboarding approved, tier-2 trust, data moved. The official read-only smoke proves that authorisation is enforced on every IAA endpoint, which Bruno samples in only 6 requests. It is in `../run-all.sh` as an optional step: `OFFICIAL=1`. It adds about 70 s, runs in parallel with Bruno, and changes nothing on the cluster.

## `simpl-test-automation` (data exchange): could it run the same way?

Cloned into `../../repos/simpl-test-automation` (branch `develop`, 3 Dec 2026). **Not run.** Reasons:

- **No destructiveness tags.** None of its features uses `@destructive` / `@non_destructive`. The features contain about 660 POST/PUT/PATCH/DELETE steps (432 POST, 99 DELETE) and about 690 GETs, and `@lvl_smoke` scenarios also create schemas, self-descriptions and contracts. There is no tag that safely selects a read-only set.
- **Config is per environment as properties** (`src/test/resources/_config/<env>.properties`, `-Denv=…`), with about 40 base URLs that follow the `authority01/consumer01/dataprovider01.integrated.simpl-europe.eu` pattern. Several point at hosts our install doesn't expose (`contract-consumption-be.*`, `signer.*`, `infrastructure-be.*`, Kibana). Some steps hard-code hosts in Java (`S3CallbackAssetOrchestratorFlowSteps`, `InfraSteps`, the Rancher helpers).
- **Secrets via `.env`**: `PASSWORD` (demo users), `PASSWORD_ELASTIC`, `X_API_KEY_CONTRACT`. We'd have to supply these, and Elastic isn't part of our install.
- Its `develop` targets the next release (contract manager, policy manager, infrastructure provisioning). Many of these services aren't in 4.1 or are paused locally.

A `stackit.properties` would be possible for a few GET-only features (for example `catalogue_connector/schemaManager`, `fcSchemas`, health checks), but that means picking scenarios by hand. Our Bruno folder 06 already covers the 4.1 flow end to end (publish → search → contract → S3 transfer). Its origin, the PSO Postman flows, is in `../pso-postman/`.
