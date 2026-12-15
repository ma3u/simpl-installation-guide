# Plan: move Simpl-Open's connectors to EDC 1.0 and the Connector Fabric Manager

| | |
|---|---|
| **Goal** | Simpl-Open's data-exchange connectors run on **Eclipse Dataspace Components (EDC) 1.0**. Their participant contexts are provisioned by the **Eclipse Connector Fabric Manager (CFM)**, so a new participant gets its connector without hand-written values. |
| **Today** | simpl-edc `connector-be` 1.1.3, built on **EDC 0.10.1** (released 2024). The newest upstream release line is 0.18.2 (12 Nov 2026). |
| **Expected date** | The EDC core team expects **1.0 final at the end of 2026**. Sources agree: the GitHub milestone "1.0.0" is due 16 Dec 2026 and has 0 open issues; the newest build is **1.0.0-RC9 (3 Dec 2026)**; a maintainer wrote on 26 Nov 2026 "targeted for late 2026, but we can't pinpoint an exact date". |
| **Status** | Plan, 15 Dec 2026. Facts checked against the EDC and CFM repositories on 15 Dec 2026 ([sources](#sources)). |
| **Related** | [Slide "What comes next"](https://ma3u.github.io/simpl-installation-guide/#s8), card 1 ([picture](../images/slides/s8.jpg)) · [vulnerabilities](vulnerability-remediation.md) · [SDLC improvement](sdlc-improvement.md) · [post-quantum roadmap](../local-lab/security/PQC-ROADMAP.md) |

## 1. What changes between EDC 0.10 and 1.0

This is not one upgrade but **three jumps at once**. In addition, **there is no database migration from pre-1.0 schemas**: the EDC decision record of 7 Dec 2026 recommends starting EDC 1.0 with an empty database.

| Area | Simpl today (EDC 0.10.1) | EDC 1.0 | Consequence for Simpl |
|---|---|---|---|
| **Dataspace Protocol** | DSP 0.8 / 2024-1 | **DSP 2025-1 only** (0.8 and 2024-1 removed in 0.16) | A 1.0 connector can't negotiate with a 0.10 connector. All participants of a data space move together, or Simpl keeps a compatibility module (Tractus-X moved DSP 0.8 downstream). |
| **Management API** | v3 | **v3 removed**; v4 and v5 stable; v5 has the participant context in the path | `edc-connector-adapter-be`, `contract-consumption-adapter-be` and every Simpl service that calls the connector must move to v4 or v5. |
| **Data plane** | EDC data-plane framework (our S3 push transfer) | **framework removed**; the control plane speaks Data Plane Signaling (DPS); data planes are external (Data Plane SDKs, `siglet`) | Simpl needs its own S3 data plane on DPS, or the upstream one. Biggest single work item. |
| **Modules** | `connector-core`, `keys-lib`, `keys-spi`, `token-spi`, `secrets-spi`; elsewhere `identity-did-spi` 0.16.0 | ~45 SPI modules merged: `core-spi` (with token, keys, identity-did), `control-plane-spi` (with secrets), `decentralized-claims-spi`; `core-lib` (with keys-lib, token-lib) | Every Simpl extension changes its Maven coordinates and imports. `authentication-provider-be` (identity-did-spi) is affected too. |
| **Identity** | Simpl's own IAA: EJBCA certificates, tier-2 mTLS, authentication provider | DCP 1.0 with IdentityHub and issuer service (STS moved into IdentityHub) | Decide: keep Simpl's IAA behind EDC's identity SPI (custom extension) **or** adopt DCP. See decision D2. |
| **Policies** | ODRL policy engine, Simpl policy-manager (5.0 line) | Policy evaluation moving to **CEL** expressions; `Operator.IN` renamed `IS_PART_OF` | Policy functions and stored policies need rewriting. |
| **Multi-tenancy** | One connector per participant | "Virtual connector" is the default: one runtime, many participant contexts, several dataspace profiles each | Fewer pods per participant; this is where CFM comes in. |
| **Secrets** | `InMemoryVault` found in the 4.0 install ([data-provider-agent-chart#17](https://code.europa.eu/simpl/simpl-open/cross-cutting/agents/data-provider-agent-chart/-/issues/17)) | Vault extension; CFM bundles Vault | Use OpenBao, which Simpl already runs. |
| **Database** | Simpl's own schema | Flyway migrations and a `controlplane-migrations` image from 1.0 on | Contract agreements and transfer history must be exported and re-imported by Simpl, or kept read-only in the old store. |
| **Other** | Jackson 2, EDR cache | Jackson 3; EDR classes, Atomikos and `responseChannel` removed; extensions loaded via `edc.feature.*` | Code and configuration changes in every custom extension. |
| **Java** | Temurin 21 | builds with JDK 17 in CI, Java 25 supported, upstream images on Temurin 27 (**minimum not documented**) | Our JDK 25 work ([PQC-TIER2-JDK25](../local-lab/security/PQC-TIER2-JDK25.md)) fits. |

## 2. What the Connector Fabric Manager is today

| | |
|---|---|
| What | A generic **workflow engine in Go** (NATS JetStream, PostgreSQL). Its dataspace part (`cfm-dataspace`) has a **tenant manager** and agents for EDC-V, IdentityHub, registration, onboarding and the data plane (`siglet`). The name is now "Component Fabric Manager". |
| Releases | `cfm` v0.1.0 and `cfm-dataspace` v0.1.0 (24 Nov 2026); Eclipse project **incubating** |
| Deployment | One Helm chart, `core-platform-distribution` 0.0.48 (7 Dec 2026): PostgreSQL, Vault, NATS, EDC control plane, IdentityHub, issuer service, `siglet`, Flyway jobs; needs the **Kubernetes Gateway API with Traefik**; described as suitable for local and development clusters |
| EDC versions | **EDC 1.0 only** (the EDC-V agent uses Management API v5); no support for 0.x |
| What it would do for Simpl | Provision a participant's connector context (tenant, keys, DIDs, data-plane registration) when the Governance Authority approves onboarding, instead of a deployer manifest per participant |

**Assessment:** CFM is promising but young. Plan for it as a **second step** after the connector runs on EDC 1.0, and evaluate it in the lab first. It also overlaps with Simpl's onboarding and IAA, which is decision D3.

## 3. Simpl components affected

| Component | Today | Change |
|---|---|---|
| simpl-edc `connector-be` (Provider, Consumer) | 1.1.3, EDC 0.10.1 | Rebuild on the EDC 1.0 BOM; new modules; DSP 2025-1; Management API v4/v5; Vault; Flyway |
| simpl-edc in the next line (5.0) | 1.3.0, with a new **policy-manager** 1.0.0 | Check its EDC base first. If it is 0.1x, plan from there. |
| `edc-connector-adapter-be` | 1.19.2 (Management API v3, API key) | Move to v4 (or v5 with CFM) |
| `contract-consumption-adapter-be`, contract manager | 1.25.1, 3.7.1 | Follow the new contract and agreement model |
| `authentication-provider-be` | 3.0.7, `identity-did-spi` 0.16.0 | Move to `core-spi`, or drop the dependency |
| S3 data transfer | EDC data plane | DPS data plane (Data Plane SDK or `siglet`) |
| Agent charts (`data-provider-agent-chart`, `consumer-agent-chart`) | One connector per participant | Control plane + data plane + migrations job; later CFM |
| Gaia-X/EDC in the Authority (`authority-cc`, XFSC catalogue) | Federated catalogue of XFSC | Not EDC's catalogue; check the DSP 2025-1 catalogue mapping |
| Tests | Bruno folder 06 data exchange (publish, search, contract, S3 transfer) | New API paths; the same flow must pass |

## 4. Plan

```mermaid
gantt
    dateFormat YYYY-MM-DD
    title EDC 1.0 and CFM for Simpl-Open
    section Prepare
    Spike on RC9 in the lab          :p1, 2026-12-15, 2027-01-08
    Decisions D1-D4                  :p2, 2027-01-04, 2027-01-15
    section EDC 1.0
    EDC 1.0 final released (expected):milestone, 2026-12-31, 0d
    Connector on the 1.0 BOM         :e1, 2027-01-11, 2027-02-19
    DPS S3 data plane                :e2, 2027-01-18, 2027-03-05
    Adapters on Management API v4    :e3, 2027-02-01, 2027-03-05
    Data migration and cutover tests :e4, 2027-03-01, 2027-03-26
    section CFM
    CFM evaluation in the lab        :c1, 2027-02-15, 2027-03-26
    CFM pilot with onboarding        :c2, 2027-04-01, 2027-05-28
    section Release
    Test on MacBook, STACKIT, OVH    :r1, 2027-03-15, 2027-04-09
```

| Phase | When | Work | Done when |
|---|---|---|---|
| **0. Spike** | now – 8 Jan 2027 | Build simpl-edc on the 1.0.0-RC9 BOM in the lab; list every compile error and removed module; run the upstream `controlplane` image next to Simpl's on kind | A list of all breaking changes with effort per item |
| **1. Decisions** | 4 – 15 Jan | D1–D4 below, with the Simpl architects | Decisions recorded as ADRs |
| **2. Connector on 1.0** | 11 Jan – 19 Feb | New module coordinates, DSP 2025-1, Vault on OpenBao, Flyway, Jackson 3, CEL policies; start from the upstream image plus Simpl's extensions | Provider and Consumer negotiate a contract on 1.0 in the lab |
| **3. Data plane** | 18 Jan – 5 Mar | S3 data plane on DPS (`siglet` or the Data Plane SDK); push transfer between Provider and Consumer buckets | Bruno 06 transfer COMPLETED |
| **4. Adapters** | 1 Feb – 5 Mar | `edc-connector-adapter-be`, contract consumption and the UIs on Management API v4 | The whole publish → search → contract → transfer flow works through the Simpl UIs |
| **5. Migration and cutover** | 1 – 26 Mar | Export agreements and transfer history from 0.10; import or archive; rehearse a cutover of a whole data space | Rehearsed twice on STACKIT, rollback tested |
| **6. Three platforms** | 15 Mar – 9 Apr | Full collection on MacBook, STACKIT and OVHcloud; vulnerability and CBOM scans | 335 tests green everywhere, no fixable CRITICAL in the new images |
| **7. CFM** | 15 Feb – end of May | Evaluate `core-platform-distribution` in the lab; then a pilot where onboarding approval triggers CFM to provision the participant | A new participant gets a working connector context with no manual values |

The dates assume EDC 1.0 final arrives by early January. If it slips, phases 0–2 continue on the newest release candidate; the cutover (phase 5) waits for the final release.

## 5. Decisions needed

| # | Decision | Options | Recommendation |
|---|---|---|---|
| D1 | **Interoperability during the move** | (a) everyone in a data space moves on one date; (b) Simpl keeps DSP 2024-1 / Management API v3 as a downstream module for a while, as Tractus-X does | (a) for new data spaces, (b) only if a production data space has to move gradually |
| D2 | **Identity** | (a) keep Simpl's IAA (EJBCA, tier-2 mTLS) as an EDC identity extension; (b) adopt DCP 1.0 with IdentityHub | (a) first, so the connector move doesn't also change identity; (b) as a separate step with the SSI work of the 5.0 line |
| D3 | **CFM vs Simpl onboarding** | (a) CFM provisions, Simpl's onboarding approves; (b) no CFM, the deployer charts stay | (a), after the evaluation in phase 7 |
| D4 | **Upstream image or own image** | (a) upstream `controlplane` image with configuration, CEL policies and seed data; (b) own image from the BOM with Simpl extensions | (a) wherever Simpl needs no custom code; the EDC maintainers confirmed on 9 Dec 2026 that this is the intended use of 1.0 |

## 6. Risks

| Risk | Mitigation |
|---|---|
| EDC 1.0 final slips into 2027 | Work on RC9 and later candidates; only the cutover waits |
| No database migration upstream | Simpl writes and tests its own export/import (phase 5) |
| CFM is incubating and its chart is for development clusters | Production stays on the deployer charts until the pilot passes |
| 1.0 is not an LTS release | Follow upstream minor releases with Renovate and the nightly STACKIT run ([SDLC](sdlc-improvement.md)) |
| A security fix lands only in 1.x | Moving off 0.10.1 is itself the fix for the old libraries in `connector-be` ([vulnerabilities](vulnerability-remediation.md)) |

## Sources

Checked 15 Dec 2026:

- EDC releases: [github.com/eclipse-edc/Connector/releases](https://github.com/eclipse-edc/Connector/releases) (0.18.2 of 12 Nov 2026; 1.0.0-RC1 of 7 Sep to RC9 of 3 Dec 2026)
- EDC milestone 1.0.0: [milestone 22](https://github.com/eclipse-edc/Connector/milestone/22) (due 16 Dec 2026)
- Release timing: [discussion 6273](https://github.com/eclipse-edc/Connector/discussions/6273) (26 Nov 2026)
- Path to 1.0: [EDC blog, 6 Mar 2026](https://eclipse-edc.github.io/blog/2026/03/06/the-path-to-version-1-for-the-eclipse-dataspace-components/)
- RC1 changes: [release notes](https://github.com/eclipse-edc/Connector/releases/tag/v1.0.0-RC1), [EDC blog, 7 Sep 2026](https://eclipse-edc.github.io/blog/2026/09/07/eclipse-dataspace-components-1.0.0-rc1-released/)
- Management API versions: [EDC blog, 19 Feb 2026](https://eclipse-edc.github.io/blog/2026/02/19/management-api-upcoming-versions/)
- Data plane migration: [EDC blog, 19 May 2026](https://eclipse-edc.github.io/blog/2026/05/19/data-plane-migration/); data planes: [eclipse-dataplane-core](https://github.com/eclipse-dataplane-core)
- Database migrations and Docker images: decision records `2026-12-07-database-migrations` and `2026-12-09-docker-images` in the Connector repository
- Upstream image with configuration only: [discussion 6341](https://github.com/eclipse-edc/Connector/discussions/6341)
- DCP 1.0: [release review](https://projects.eclipse.org/projects/technology.dataspace-dcp/releases/1.0.0/review)
- CFM: [eclipse-cfm/cfm](https://github.com/eclipse-cfm/cfm), [cfm-dataspace](https://github.com/eclipse-cfm/cfm-dataspace), [core-platform-distribution](https://github.com/eclipse-cfm/core-platform-distribution), [project page](https://projects.eclipse.org/projects/technology.cfm)
- Tractus-X upgrade tactics: [migration guide 0.13 → 0.14](https://github.com/eclipse-tractusx/tractusx-edc/blob/main/docs/migration/2026_12-Version_0.13.x_0.14.x.md)
- Simpl versions: [versions](../versions.md), [cryptography inventory](../local-lab/security/cbom-app-inventory.md) (EDC 0.10.1 in `connector-be` 1.1.3)
