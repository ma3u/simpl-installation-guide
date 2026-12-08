# Testing the local Simpl-Open lab

**Run everything:** `tests/run-all.sh` runs the Bruno collection **SIMPL** (folders 00–11, about 166 requests incl. poll rounds, 335 tests; 138 and 279 before the Consumer checks of 5 Dec evening) and the endpoint check against the local lab and STACKIT and writes `tests/reports/<date>/REPORT.md` and the same as `REPORT.html` for the browser (secrets redacted). Latest: **[5 Dec 2026](tests/reports/2026-12-05/REPORT.md)** ([HTML](tests/reports/2026-12-05/REPORT.html)): STACKIT all green, 138/138 requests and 279/279 tests (core 00–05 64/64, data exchange 06 end to end: publish → find → contract → S3 transfer, management and negative folders 07–11 165/165; the quality scoring Ingress is locked down, 31 public endpoints); the local-lab row in that report comes from a separate two-phase local run (see below). The demo users of all agents need the demo password first: `local-lab/50-onboard.sh demousers`.

**Local lab: folders 06, 10 and 11 are skipped by default.** Their data services stay paused, because the laptop VM (26 GiB) can't run them next to the IAA core: resuming them OOM-kills IAA pods and EJBCA. The local run therefore covers 00–05 and 07–09 (5 Dec 2026: 83/83 requests, 169/169 tests), and the report shows the others as "skipped locally"; they ran on STACKIT until its teardown on 5 Dec 2026 (all green, report above). `LOCAL_SKIP= tests/run-all.sh` runs them anyway. `PHASES=1 tests/run-all.sh` tries a two-phase run ([local-phases.sh](tests/local-phases.sh): core first, then the data services with EJBCA, onboarding and Apprise held); on 5 Dec the first attempt stopped phase B at 0.9 GiB free and restored the lab. The second attempt (20:53 UTC, VM at 27.4 GiB, heap and OTel flags of `local-lab/03-trust.yaml`) ran phase B with at least 3.6 GiB free: 137/137 requests, 261/279 tests, core 00–05 64/64; still failing are folder 06 from the Provider EDC offer on (steps 18–23, HTTP 502/404/400) and five checks of folder 10 (schema versions, SHACL, unknown asset). Likely cause of the 502s: that run held EJBCA at 0 in phase B, and the gateways check certificates against `/ca/OnBoardingCA` ("PKIX path building failed"); `local-phases.sh` now keeps EJBCA up. **Third attempt (21:31 UTC, EJBCA up in phase B): 139/139 requests, 279/279 tests, all folders 00–11 green**; the folder 10 failures had been the schema manager still starting. That run is the local row of the report linked above. **With native arm64 images (6 Dec 2026, 11:09 UTC; [OPTIMIZATIONS.md](performance-tuning.md#native-arm64-images-instead-of-rosetta-6-dec-2026)): 167/167 requests, 335/335 tests, all folders 00–11 green including the Consumer checks** ([report](tests/reports/2026-12-06/REPORT.md)). Before, with the Consumer checks, 06/11 timed out publishing to the federated catalogue (503 after 17.8 s; 5 Dec 22:04 and 6 Dec 10:34); the native catalogue answered in 15.6 s. **Endpoint check, 6 Dec 12:11 UTC: 32/32.** After the restore, `local-phases.sh` now resumes only the data services' web UIs (schema and vocabulary manager, catalogue UIs, SD UI, files, OAuth client, Gitea, Superset; they are not part of the data-exchange set, so they stay paused in phase B too), checks the endpoints and pauses them again. That takes about 2.5 min (run 708 s instead of 554 s) and is skipped below 1.5 GiB free. Before, the report showed 23/32 because those 9 UIs answered 503 in the default paused state.

**8 Dec 2026, all images native arm64:** two-phase run after a clean restart (`REPORT_DIR=tests/reports/2026-12-08-paused PHASES=1 tests/run-all.sh`): **167/167 requests, 335/335 tests, 32/32 endpoints** in 757 s ([report](tests/reports/2026-12-08-paused/REPORT.md)); browser check of all 17 frontends with the data-service back ends up: **17/17** ([checklist with screenshots](tests/reports/2026-12-08-e2e-all/CHECKLIST.md), `node tests/e2e/frontends.mjs <dir>`). In the morning, with every data service running, `LOCAL_SKIP= tests/run-all.sh` also passed all folders in **one pass in 231 s** ([report](tests/reports/2026-12-08/REPORT.md)), but that state is not stable on the 28 GiB VM (swapping, API server killed once), so `PHASES=1` stays the default; details in [OPTIMIZATIONS.md](performance-tuning.md#full-restart-and-test-all-images-native-8-dec-2026). `REPORT_DIR=<dir>` writes a run to its own folder instead of `reports/<UTC date>/`.

**STACKIT was torn down on 5 Dec 2026** after the run above. `tests/run-all.sh` now tests the local lab only; after rebuilding STACKIT (`stackit/README.md`), run `TARGETS="local stackit" tests/run-all.sh`.

**Cryptography (CBOM), local lab:** every local run also writes a CycloneDX 1.6 CBOM measured from the live lab after the Bruno run (`cbom.cdx.json`, `cbom-summary.md`), what changed since the last report folder with a CBOM (`cbom-diff.md`), the CBOM gate against [`cbom-allowlist.yaml`](local-lab/security/cbom-allowlist.yaml) (`cbom-gate.md`, PASS or FAIL), and the key exchange of every TLS handshake on port 443 during the Bruno run (`tls-groups.tsv`, hybrid ML-KEM or classical). The report shows the readiness numbers in its own section. Adds about two minutes; `CBOM=0` switches it off. How it works: [CBOM.md](local-lab/security/CBOM.md#regenerate-it).

**Optional, the Simpl test team's own suite:** `OFFICIAL=1 TARGETS="local stackit" tests/run-all.sh` also runs the read-only smoke selection of [simpl-iaa-test-automation](https://code.europa.eu/simpl/simpl-open/testing/simpl-iaa-test-automation) against STACKIT. It covers 50 refusal checks on the IAA endpoints (5 Dec 2026: 50/50) and takes about 70 s, in parallel with Bruno. The results go into the same report. Setup, scope and how it compares with Bruno: [official/README.md](tests/official/README.md).

How to check that the installation works, from "pods are up" to "data moved from Provider to Consumer". Levels 1–3 pass today (1 Dec 2026). Level 4 passes on STACKIT and, since 5 Dec 2026, in the local lab with the two-phase run (`PHASES=1 tests/run-all.sh`), which resumes the paused data-exchange services only for folders 06, 10 and 11.

| Level | What it proves | How | Status |
|---|---|---|---|
| 1. Platform | Pods ready, DNS, trusted TLS, every endpoint answers | `local-lab/check-endpoints.sh` | ✅ |
| 2. Identity (tier 1) | Keycloak logins, gateway JWT checks, onboarding APIs | `local-lab/50-onboard.sh all` (idempotent; reruns as a check) | ✅ |
| 3. Trust (tier 2, mTLS) | Credentials installed, participants reach each other | echo + ping, see below | ✅ Provider↔Consumer, Provider→Authority |
| 4. Data exchange | Publish an offer → find it → contract → transfer | Bruno folder 06-Data-exchange after `local-lab/33-data-exchange-prereqs.sh`, see below | ✅ STACKIT · ✅ local in the two-phase run (`PHASES=1`) |

## Participants and test sequence

The lab is one dataspace with **three participants**, each with its own agent (Keycloak realm, tier-1 gateway for users and tools, tier-2 gateway for mTLS between participants):

| Participant | Role in the tests | Namespace | Public gateway (local) |
|---|---|---|---|
| Governance Authority | Onboarding, identity attributes (SAP), CA (EJBCA), schema manager, federated catalogue, quality scoring | `authority` | `authority.be.authority.simpl.test` |
| Data Provider | Publishes data offerings, EDC connector (data source), consent management | `provider` | `participant.be.provider.simpl.test` |
| Consumer | Searches the catalogue, negotiates contracts, EDC connector (data sink) | `consumer` | `participant.be.consumer.simpl.test` |

`common` (OpenBao, Kafka, Redpanda, Apprise) is shared infrastructure, not a participant. Bruno only calls the **public gateways**; the arrows between participants below are their own tier-2 mTLS calls, which need the Authority's CA (EJBCA) running. The overview below sums up each folder; **every request** (165, one arrow each, with the status it expects) is in [SEQUENCE.md](tests/SEQUENCE.md), together with the onboarding and seeding before the run, generated from the collection by `python3 tests/sequence.py`.

```mermaid
sequenceDiagram
  participant B as Bruno runner
  participant A as Governance Authority
  participant P as Data Provider
  participant C as Consumer
  participant S as S3 buckets
  Note over B,C: 00 Preflight
  B->>A: Keycloak realms authority and onboarding, call without token: 401
  B->>P: Keycloak realm participant
  B->>C: Keycloak realm participant
  Note over B,C: 01 Tokens
  B->>A: e.j, m.t, applicant log in
  B->>P: a.w logs in (Provider realm)
  B->>C: a.w logs in (Consumer realm)
  Note over B,A: 02 Governance, 03 Applicant
  B->>A: participant types, templates, PDF document type, identity attributes
  B->>A: both onboarding requests APPROVED, participants with active credentials
  B->>A: applicant: public participant types, own applicant data
  Note over B,C: 04 Trust (tier-2 mTLS)
  B->>P: echo, ping Consumer and Authority
  P->>C: mTLS ping
  P->>A: mTLS ping
  B->>C: echo, ping Provider
  C->>P: mTLS ping
  B->>P: keypair
  Note over B,P: 05 Refusals
  B->>A: forged token, participant token, applicant approves: refused
  B->>A: second onboarding request: 409
  B->>P: onboarder reads identity attributes: 403, ping unknown participant: error
  Note over B,S: 06 Data exchange
  B->>A: DataOffering schema in schema manager
  B->>P: role mapping, policies, finalize, publish
  P->>A: self-description to federated catalogue
  B->>C: m.b searches the catalogue
  C->>A: search offerings
  B->>C: catalog, contract negotiation
  C->>P: EDC DSP over tier-2 until FINALIZED
  B->>C: start transfer
  P->>S: simpl-sample.csv to Consumer bucket
  B->>S: object arrived, COMPLETED
  Note over B,C: 07 Users and roles
  B->>P: t.w: users, roles, test role round
  B->>C: t.w: users, SD_CONSUMER, test role round
  Note over B,C: 08 Identity attributes
  B->>A: m.m: test attribute assigned to Provider
  B->>P: t.w sync, a.w echo shows it, cleanup
  P->>A: sync attributes over tier-2
  B->>C: Consumer attributes, t.w sync, a.w echo
  B->>A: f.a: federation reads
  Note over B,C: 09 Credentials
  B->>A: public profile, DID, PEM chain
  B->>P: profile, DID, PEM, active credential
  B->>C: profile, DID, PEM, active credential
  Note over B,P: 10 Catalogue and contract, negative
  B->>C: searches, unknown negotiation and transfer
  B->>A: schemas, SHACL, unknown version
  B->>P: SD tooling, no offer for unknown asset
  Note over B,P: 11 Consent and quality
  B->>A: m.m: quality score of an offering
  B->>P: d.c: consent assertions, a.w refused
```

**Coverage per participant:**

| Folder | Authority | Provider | Consumer |
|---|---|---|---|
| 00 Preflight, 01 Tokens | ✅ | ✅ | ✅ |
| 02 Governance, 03 Applicant | ✅ | – | – |
| 04 Trust | via ping | ✅ | ✅ |
| 05 Refusals | ✅ | ✅ | – |
| 06 Data exchange | ✅ schema, catalogue | ✅ | ✅ |
| 07 Users and roles | – | ✅ | ✅ |
| 08 Identity attributes, 09 Credentials | ✅ | ✅ | ✅ |
| 10 Catalogue and contract, negative | ✅ | ✅ | ✅ |
| 11 Consent and quality | ✅ quality scoring | ✅ consent | – by design (no consent management in the Consumer agent) |

02 and 03 are Authority-only by design: onboarding is the Authority's job.

## Level 3: echo and ping

As `a.w` (realm `participant`) on `https://participant.be.<provider|consumer>.simpl.test`:

- `GET /authApi/tier1/v2/echo` → `connectionStatus: CONNECTED`, own participant ID and identity attributes
- `GET /authApi/tier1/v2/ping?fqdn=tls.participant.consumer.simpl.test` → the other participant's ID and identity attributes

The same check is the **Echo** page in `https://participant.fe.<agent>.simpl.test/participant-utility`.

## Level 4: data exchange (Bruno folder 06-Data-exchange)

The Simpl-Open 4.1 flow, 23 steps: schema `DataOffering` in the Authority's Schema Manager → Provider role mapping → access and usage policies → `selfDescriptions/finalized` (registers asset, policies and contract definition in the Provider EDC and signs the VC) → `selfDescriptions/publications` → Consumer search → catalog → contract until `FINALIZED` → MinIO S3 transfer of `simpl-sample.csv` into the Consumer bucket until `COMPLETED`.

Once per install: `local-lab/33-data-exchange-prereqs.sh` (VC issuer test identity for `actor_1`, catalogue ontology fix, sample object in the Provider bucket; FINDINGS L51, L52; STACKIT values in its header and in `stackit/README.md`). Then `bru run 06-Data-exchange --env simpl-stackit` in the Bruno collection.

### Origin: the test team's PSO Postman collection

The Bruno flow started as a port of it; it needed the changes in FINDINGS L44, L45.


Source: [simpl/pso/pso-test/pso-testing-postman-collection](https://code.europa.eu/simpl/pso/pso-test/pso-testing-postman-collection) (the Simpl test team's collection, public). Copies in [pso-postman/](tests/pso-postman/).

1. **Data-Provider-SD-Publication-Flow**: GA schema (`/fc/schemas`, as `ga.manager`) → Provider user → access and usage policies (`/sdtooling-api/v1/policies/…`) → publish a self-description (`/sdtooling-api/v1/selfDescriptions/publications`).
2. **Consumer-Search-And-Consume-Flow**: Consumer user with `SD_CONSUMER`/`DATA_SEARCHER` → search (`/xfsc-advsearch-be/v1/selfDescriptions`) → catalogue assets (`/contract-consumption/v1/connectorCatalog/assets`) → contract negotiation until `FINALIZED` → transfer until `FINALIZED`.

Local values: `dp_base_url=https://participant.be.provider.simpl.test`, `consumer_base_url=https://participant.be.consumer.simpl.test`, `ga_base_url=https://authority.be.authority.simpl.test`, realms `participant` / `authority`, client `frontend-cli`. The Consumer environment file here is already localised. Passwords stay empty: fill them in Postman from 1Password ("Simpl Local – Demo users"). Run with Postman or `npx newman run <collection> -e <environment>`.

Notes:
- Step "Generate Mock Data" calls `https://postman-echo.com` (an outside service) for random names.
- The flows need these paused services: Provider/Consumer `sd-*`, `xfsc-advsearch-be`, `contract-*`, `simpl-edc-deployment`, `edc-connector-adapter`, and the Authority's `xsfc-service`/`xsfc-neo4j` and schema manager.

## Management APIs and negative cases (Bruno folders 07–11)

Added on 5 Dec 2026 to cover the most important gaps compared with the official Cucumber suites ([simpl-iaa-test-automation](https://code.europa.eu/simpl/simpl-open/testing/simpl-iaa-test-automation) `usersroles`, `securityattributesprovider`, `authenticationprovider`; [simpl-test-automation](https://code.europa.eu/simpl/simpl-open/testing/simpl-test-automation) `catalogue_connector`, `sdSearch`, `sdTool`, `edc`, `metadataQuality`). Each request's Docs tab names the feature file it follows. Green on STACKIT (84 requests, 165 tests). On 5 Dec 2026 (evening) 07–09 got the same checks for the **Consumer** (+28 requests, +56 tests), green in the local lab; 11 stays Provider/Authority only, because the Consumer runs no consent management.

| Folder | Requests (positive / negative) | What it checks |
|---|---|---|
| 07-Users-and-roles | 22 / 6 | Provider and Consumer users and roles as each one's `t.w`; test role `BRUNO_TEST_ROLE`: create, map CATALOGUE_SEARCHER, duplicate 409, incomplete 400, onboarder 403, delete, gone; at the Consumer: SD_CONSUMER mapping, own test role round, onboarder 403, no login 401 |
| 08-Identity-attributes | 26 / 4 | Security attributes provider as `m.m`: test attribute `BRUNO_TEST_ATTR` assigned to the Data Provider, Provider sync, echo shows it, delete refused while assigned, original assignment restored, attribute deleted; the Consumer's attributes at the Authority, Consumer sync, echo with CONSUMER, onboarder sync 403; federation reads as `f.a` |
| 09-Credentials | 20 / 3 | Public (no login): dataspace information, public identity attributes, profile, DID document, PEM chain of Authority, Provider and Consumer; as `a.w` of Provider and Consumer: active credential, key algorithm, participant details (Provider also renewal configuration) |
| 10-Catalogue-and-contract-negative | 8 / 11 | Quick vs. advanced search, no hits, missing `q`, page 0, schema versions in catalogue and SD tooling, unknown schema/version, unknown negotiation/transfer 404, transfer for an unknown agreement 400 |
| 11-Consent-and-quality | 7 / 5 | Quality scoring through the Authority's gateway (`/qss`): health, scoring of the official sample offering as `m.m`, empty document 400, no token / Provider token 401; consent assertions as `d.c` (CONSENT_M), 401/403 for others |

07 and 08 write to the installation for a few seconds and undo it in the same run; leftovers of an aborted run are removed before the next one. Findings: the quality scoring service answered **without a token** on its own public Ingress; that Ingress was removed on STACKIT (`stackit/05-lockdown-quality-scoring.sh`, finding S10 in [stackit/README.md](stackit/README.md)), access is now only through the Authority's gateway with a token; the contract manager (`/contract/v1/agreements`) is not routed through the 4.1 tier-1 gateways, so the agreement lookup uses contract consumption instead. Not covered on purpose (they would change the installation or need a second dataspace): users CRUD, role requests, credential renewal and CSR submission, eIDAS onboarding rules, federation set-up.

## Other official test repos (for reference)

| Repo | Contents |
|---|---|
| [testing/simpl-test-automation](https://code.europa.eu/simpl/simpl-open/testing/simpl-test-automation) (branch `develop`) | 33 Cucumber features, incl. `s3CallbackEdcTransferFlowHappyPath.feature` (EDC transfer to S3) and infrastructure provisioning |
| [testing/simpl-iaa-test-automation](https://code.europa.eu/simpl/simpl-open/testing/simpl-iaa-test-automation) (`develop`) | IAA API tests, with the OpenAPI specs they use |
| [pso-test/pso-test-automation-unified](https://code.europa.eu/simpl/pso/pso-test/pso-test-automation-unified) (`develop`) | The test team's unified API/UI framework |
| [testing/simple-api-conformance-testing](https://code.europa.eu/simpl/simpl-open/testing/simple-api-conformance-testing) | Checks OpenAPI files against the Simpl API guidelines (versions, headers, examples, licence) |

## OpenAPI files

[../openapi/](https://code.europa.eu/simpl): 13 specs downloaded from the running gateways (Authority, Provider, Consumer: onboarding, identity provider, security attributes, authentication provider, users & roles, gateway), plus `contract-consumption` and `sdtooling-validation` from their repos. The gateways don't expose a Swagger UI; open the YAML in https://editor.swagger.io or the VS Code OpenAPI extension. The SD tooling and advanced-search services generate their specs at runtime (`/v3/api-docs`), which is only reachable while they run.
