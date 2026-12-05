# SIMPL: Simpl-Open 4.1 end to end

Checks a running **Simpl-Open 4.1 (Hamburg)** data space: Governance Authority, Data Provider and Consumer agents with their IAA components (Keycloak, tier-1 gateway, onboarding, identity provider, authentication provider, security attributes provider, users and roles) and tier-2 mutual TLS between the participants.

Not to be mixed up with the Tractus-X collections: Simpl has no EDC management API at the agents' front door, no BPN and no DCP wallets; identity is Keycloak (tier 1) plus Authority-issued X.509 credentials (tier 2).

## How to use it
1. Install and onboard: `simpl-open/local-install/` (laptop, `simpl.test`) or `simpl-open/stackit/` (STACKIT, `simplhack.runs.onstackit.cloud`).
2. `tools/sync-secrets.sh` writes the demo password into `.env` (git ignores it). Reopen the collection.
3. Select the environment **simpl-local** or **simpl-stackit** (top right).
4. **Runner → Run**, or request by request: 00 → 01 → … → 06. Each request's **Docs** tab explains it; **Tests** shows what was checked.
5. Only a part: Runner → **Include / Exclude tags**: `smoke` (no password, seconds), exclude `negative` (no refusals).

CLI: `bru run --env simpl-local --exclude-tags dataexchange` (or `--env simpl-stackit`) in this folder.

Both targets with an endpoint check and a report (secrets redacted): `~/projects/simpl-open/tests/run-all.sh`. Latest report: `~/projects/simpl-open/tests/reports/2026-12-05/REPORT.md` (and `REPORT.html` for the browser). Locally, `local-install/50-onboard.sh demousers` first gives every demo user the password (folder 06 logs in as `t.w`, `provider.user`, `m.b`).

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

## API specs
The OpenAPI files of the Simpl components are in `specs/` and listed in the workspace as **SIMPL 4.1: …**.
