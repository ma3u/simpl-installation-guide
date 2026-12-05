# SIMPL: Simpl-Open 4.1 end to end

Checks a running **Simpl-Open 4.1 (Hamburg)** data space: Governance Authority, Data Provider and Consumer agents with their IAA components (Keycloak, tier-1 gateway, onboarding, identity provider, authentication provider, security attributes provider, users and roles) and tier-2 mutual TLS between the participants.

Not to be mixed up with the Tractus-X collections: Simpl has no EDC management API at the agents' front door, no BPN and no DCP wallets; identity is Keycloak (tier 1) plus Authority-issued X.509 credentials (tier 2).

## How to use it
1. Install and onboard: `simpl-open/local-install/` (laptop, `simpl.test`) or `simpl-open/stackit/` (STACKIT, `simplhack.runs.onstackit.cloud`).
2. `tools/sync-secrets.sh` writes the demo password into `.env` (git ignores it). Reopen the collection.
3. Select the environment **simpl-local** or **simpl-stackit** (top right).
4. **Runner → Run**, or request by request: 00 → 01 → … → 11. Every folder from 06 on logs in by itself, so it also runs alone. Each request's **Docs** tab explains it; **Tests** shows what was checked.
5. Only a part: Runner → **Include / Exclude tags**: `smoke` (no password, seconds: realms, public identity endpoints, quality scoring health), exclude `negative` (no refusals), exclude `management` (07, 08: they create and delete a test role and a test attribute), exclude `dataexchange` (06, 10).

CLI: `bru run --env simpl-local --exclude-tags dataexchange` (or `--env simpl-stackit`) in this folder.

Both targets with an endpoint check and a report (secrets redacted): `~/projects/simpl-open/tests/run-all.sh`. Latest report: `~/projects/simpl-open/tests/reports/2026-12-05/REPORT.md` (and `REPORT.html` for the browser): STACKIT 138/138 requests, 279/279 tests, folders 00–11. Locally, `local-install/50-onboard.sh demousers` first gives every demo user the password (folders 06–11 also log in as `t.w`, `provider.user`, `m.b`, `m.m`, `f.a`, `d.c`). Folders 07–11 were added on 5 Dec 2026 and so far checked on STACKIT only.

## What is tested

| Folder | Positive / negative | Checks |
|---|---|---|
| 00-Preflight | 4 / 1 | Keycloak realms of all three agents answer with the public issuer; the gateway refuses a call without a token |
| 01-Tokens | 5 / 0 | Logins and roles: `e.j` (T2IAA_M), `m.t` (NOTARY), the Provider's applicant (APPLICANT), `a.w` (ONBOARDER_M) at Provider and Consumer |
| 02-Governance-Authority | 6 / 0 | Participant types, onboarding templates with identity attributes, PDF accepted, SAP identity attributes, both requests APPROVED, participants in the identity provider |
| 03-Applicant | 2 / 0 | Public registration data; the applicant's own data |
| 04-Trust | 6 / 0 | Echo CONNECTED for Provider and Consumer, ping Provider ↔ Consumer and Provider → Authority over tier-2 mTLS, active keypair |
| 05-Refusals | 0 / 6 | Forged token, token of another agent, applicant may not approve, onboarder may not read attributes, second request (409), ping to an unknown gateway |
| 06-Data-exchange | 23 / 0 | **Passes on STACKIT** (Simpl-Open 4.1 flow): data-offering schema in the Authority's Schema Manager, role mappings (SD_PUBLISHER → DATA_PROVIDER_PUBLISHER, SD_CONSUMER → DATA_SEARCHER), access and usage policies, finalize (EDC asset + contract definition, signed VC) and publish an offering, search as the Consumer, catalog, contract until FINALIZED, MinIO S3 transfer of `simpl-sample.csv` until COMPLETED. **Once per install first:** `~/projects/simpl-open/local-install/33-data-exchange-prereqs.sh` (VC issuer test identity, catalogue ontology fix, sample object; FINDINGS L51, L52). Local lab: data services paused on purpose. Tag `dataexchange`; exclude it for a core-only run. |
| 07-Users-and-roles | 13 / 3 | As the Provider's `t.w` (T1UAR_M): own session, users (search `a.w`), roles, SD_PUBLISHER → DATA_PROVIDER_PUBLISHER mapping; test role `BRUNO_TEST_ROLE` created, mapped to CATALOGUE_SEARCHER, read back, duplicate (409) and incomplete (400) refused, `a.w` may not create roles (403), deleted, gone (404). Tag `management` |
| 08-Identity-attributes | 19 / 3 | Security attributes provider (`/sapApi`) as `m.m` (IATTR_M): attributes, test attribute `BRUNO_TEST_ATTR` created and assigned to the Data Provider next to its own, delete refused while assigned (403), Provider `t.w` synchronises, local copy and **echo** show it, `a.w` may not sync (403); original assignment restored, attribute deleted, sync, echo clean again. Federation as `f.a` (FED_M): trusted authorities, unknown mapping 404. Tag `management` |
| 09-Credentials | 13 / 2 | Public, no login (tag `smoke`): Authority's dataspace information, public identity attributes, public profile, **DID document** (`did:web`, JsonWebKey2020, `x5u`) and **PEM chain**; unknown certificate 404; the same profile, DID and PEM for the Provider. As Provider `a.w`: renewal configuration, active credential (VALID), key algorithm (ECDSA P-256), participant details; renewal configuration without login 401 |
| 10-Catalogue-and-contract-negative | 8 / 11 | As Consumer `m.b`: quick search, advanced search by name and by language, no hits (quick and advanced), missing `q` 400, page 0 400, no login 401; schemas, schema version as SHACL in the catalogue and in the Provider's SD tooling, unknown version / schema 404; unknown negotiation and transfer 404, transfer for an unknown agreement 400, no offer for an unknown asset. Reads only. Tag `dataexchange` |
| 11-Consent-and-quality | 7 / 5 | Quality scoring (Authority) through the tier-1 gateway (`{{ga}}/qss`): health UP, as `m.m` the official sample offering gets rule, dimension and profile scores, empty document 400, no token 401, Provider token 401 (its public Ingress was removed on STACKIT: it answered without a token, `stackit/05-lockdown-quality-scoring.sh`). Consent management (Provider, `/consentManagementApi/tier1/v1`) as `d.c` (CONSENT_M): consent assertions; no login 401, `a.w` 403 |

07 and 08 change the installation for a moment and undo it in the same run; a leftover of an aborted run (test role, test attribute, its assignment) is removed before the next run creates them again. Reference for 07–11: the official Cucumber suites `simpl-iaa-test-automation` (usersroles, securityattributesprovider, authenticationprovider) and `simpl-test-automation` (catalogue_connector, sdSearch, sdTool, edc, metadataQuality); each request's Docs tab names its feature file. Not covered (would change the installation or need a second dataspace): users CRUD, role requests, credential renewal and CSR submission, eIDAS onboarding rules, federation set-up, the contract manager (`/contract/v1/agreements`, not routed through the 4.1 tier-1 gateways).

## API specs
The OpenAPI files of the Simpl components are in `specs/` and listed in the workspace as **SIMPL 4.1: …**.
