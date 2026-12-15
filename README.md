> **Unofficial mirror with proposed changes** by Matthias Buchhorn-Roth, prepared for the Simpl-Open hackathon (9 Dec 2026).
> Upstream: [code.europa.eu/simpl/simpl-open/cross-cutting/documentation/installation-guide](https://code.europa.eu/simpl/simpl-open/cross-cutting/documentation/installation-guide) (EUPL-1.2, unchanged copy on branch [`upstream`](https://github.com/ma3u/simpl-installation-guide/tree/upstream)).
>
> **Our two goals for Simpl-Open 4.1**
>
> 1. **A better developer experience on the Mac.** The whole data space (Governance Authority, Data Provider, Consumer, Common Components) runs on one MacBook with Apple silicon; with the upstream settings it does not fit on a laptop. **−24 % memory** for the same components, native arm64 images (Java services start twice as fast), **a restart in 6.5 min** to all pods ready, **all 335 Bruno tests in about one minute**. [Measurements](./docs/performance-tuning.md) · [Single-path guide](./docs/single-path-guide.md)
> 2. **A second, German cloud provider: STACKIT.** Next to OVHcloud, the same agent manifests run on STACKIT Kubernetes Engine, the sovereign cloud of the Schwarz Group: **53 min** from an empty project to onboarded participants, 111 pods, 32 public endpoints with Let's Encrypt, data exchange end to end, about €1.55 per hour while running. [Plan and result](./docs/multi-cloud-stackit.md) · [Install log](./docs/stackit/README.md)
>
> Both are on slide 7 of the [narrated presentation](https://ma3u.github.io/simpl-installation-guide/).
>
> | Start here | |
> |---|---|
> | [Single-path installation guide](./docs/single-path-guide.md) | 12 tested steps from an empty cluster to onboarded Provider and Consumer (Simpl-Open 4.1) |
> | [Local lab profile](./docs/local-lab/) | kind, private domain `simpl.test`, trusted local CA, scripted onboarding |
> | [Multi-cloud: Simpl-Open on STACKIT](./docs/stackit/README.md) | all four agents on STACKIT SKE (German sovereign cloud) in 53 minutes, scripted, with timings and screenshots |
> | [Hackathon: Simpl-Open 4.0 on OVHcloud](./docs/hackathon/ovh-r4.0-findings.md) · [Sandbox access](./docs/hackathon/ovh-sandbox-access.md) | Team 1 installed 4.0 with the official Ansible runbook: 14/14 stages, both participants onboarded, 37 findings |
> | [**4.1 issues and changes**](./docs/simpl-4.1-issues.md) · [Installation findings](./docs/installation-findings.md) · [Testing](./docs/testing.md) · [Tuning](./docs/performance-tuning.md) · [Versions](./docs/versions.md) | 56 findings, test levels, measurements, tested versions |
> | [Test report 5 Dec 2026](./docs/tests/reports/2026-12-05/REPORT.md) · [Bruno collection](./docs/tests/bruno/) | all Bruno tests and an endpoint check on the local lab and STACKIT: STACKIT 113/113 tests incl. data exchange (publish → search → contract → S3 transfer) |
> | [STACKIT endpoints and logins](./docs/stackit/ACCESS.md) · [Browser check](./docs/stackit/BROWSER-CHECK.md) | every public URL with a screenshot, portal roles, log scan, passwords from the CLI |
> | [Image security scanning](./docs/security-scanning.md) | Trivy scan of all release images in CI |
> | [Cryptography (CBOM) and post-quantum readiness](./docs/local-lab/security/CBOM.md) · [Roadmap](./docs/local-lab/security/PQC-ROADMAP.md) · [JDK 25 experiment](./docs/local-lab/security/PQC-TIER2-JDK25.md) | which algorithms Simpl uses (CycloneDX CBOM), how ready it is for post-quantum cryptography, hybrid ML-KEM between participants proven with JDK 25 |
> | Proposed changes (pull requests against `upstream`) | [#1 guide and fixes](https://github.com/ma3u/simpl-installation-guide/pull/1) · [#2 security scanning](https://github.com/ma3u/simpl-installation-guide/pull/2) · [#3 STACKIT multi-cloud](https://github.com/ma3u/simpl-installation-guide/pull/3) |
>
> **What each component of the local lab is for.** We built the [one-click overview](./docs/local-lab/ACCESS.md#one-click-overview-every-endpoint-login-and-password-on-one-page) because the lab has 30 endpoints, 15 different logins, 10 passwords that change with every deployment, and components whose purpose is not clear from their names. Every component of the three agents and the Common components, in 3–5 words, with the demo user who logs in. The same lines are in the boxes of the overview and on slide 11 of the [presentation](https://ma3u.github.io/simpl-installation-guide/).
>
> | Agent | Component | What it is for | Demo user |
> |---|---|---|---|
> | **Platform** | Argo CD | Deploys and syncs all agents (GitOps) | `admin` |
> | **Governance Authority** | Authority portal | Public start page, no login | – |
> |  | Onboarding | Applicants request to join | `applicant.provider@simpl.test` |
> |  | Approve requests | Notary approves requests | `m.t` |
> |  | Participants | Members and credentials | `m.m` |
> |  | Security attributes | Define identity attributes | `m.m` |
> |  | Users and roles | Authority users and roles | `m.f` |
> |  | Participant utility | Keypair, credential, echo | `e.j` |
> |  | Schema Manager | SHACL schemas for offers | `ga.manager` |
> |  | Keycloak admin | Logins, realms and users | `admin` |
> | **Data Provider** | Provider portal | Public start page, no login | – |
> |  | SD wizard | Describe and publish offers | `provider.user` |
> |  | Catalogue | Search the data catalogue | `provider.user` |
> |  | Participant utility | Credential and echo test | `t.w` |
> |  | Users and roles | Sync roles and attributes | `t.w` |
> |  | Consent management | Consents for shared data | `d.c` |
> |  | Keycloak admin | Logins, realms and users | `admin` |
> | **Consumer** | Consumer portal | Public start page, no login | – |
> |  | Catalogue | Find, contract, transfer data | `m.b` |
> |  | Participant utility | Credential and echo test | `t.w` |
> |  | Users and roles | Sync roles and attributes | `t.w` |
> |  | Keycloak admin | Logins, realms and users | `admin` |
> | **Common components** | OpenBao | Secrets of all agents | `token` |
> |  | Mailpit | Catches every outgoing e-mail | `admin` |
> |  | Redpanda Console | Kafka topics and messages | `admin` |
> |  | PostgreSQL | Databases of all agents | `postgres` |
> |  | S3 (SeaweedFS) | Buckets for data transfer | `simpladmin` |
>
> <details><summary>The overview diagram</summary>
>
> ![Overview of the local lab: Governance Authority, Data Provider and Consumer with their portals, Keycloak and tier-2 gateways, and the Common components; every box names its purpose and demo user](./docs/presentation/img/local-overview.png)
>
> </details>

# Installation Guide

| ![European Commission](https://european-union.europa.eu/sites/default/files/styles/oe_theme_medium_no_crop/public/2021-02/european-commission_0.jpg) | EUROPEAN COMMISSION <br> DIRECTORATE-GENERAL FOR COMMUNICATIONS NETWORKS, CONTENT AND TECHNOLOGY <br>Future Networks <br> Cloud and Software |
|------------------------------------------------------------------------------------------------------------------------------------------------------|:---------------------------------------------------------------------------------------------------------------------------------------------|

| D1.6.5 Simpl-Open Installation Guide |
|--------------------------------------|
| _SC1_                                |

## Document Control Information

| Settings         | Value                                |
|------------------|--------------------------------------|
| Document Title:  | D1.6.5 Simpl-Open Installation Guide |
| Project Title:   | SC1                                  |
| Document Author: | Sovereign-X                          |
| Doc. Version:    | 4.1                                  |
| Sensitivity:     | Limited                              |
| Date:            | 5 Nov 2026                           |

## Document Approver(s) and Reviewer(s)

> Note : All Approvers are required. Records of each approver must be maintained. All Reviewers in the list are considered required unless explicitly listed as Optional.

| Name | Role | Action               | Date |
|------|------|----------------------|------|
|      |      | _<Approve / Review>_ |      |

## Document history

The Document Author is authorised to make the following types of changes to the document without requiring that the document be re-approved:

- Editorial, formatting, and spelling
- Clarification

<br>
To request a change to this document, contact the Document Author or Owner.

Changes to this document are summarized in the following table in reverse chronological order (latest version first).

| Revision | Date        | Created by  | Short Description of Changes                                                                                                                                                                        |
|----------|-------------|-------------|-----------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------|
| 4.1      | 5 Nov 2026  | Sovereign-X | Updated components version.                                                                                                                                                                         |
| 4.0      | 7 Jul 2026  | Sovereign-X | Updated components version and add individual component installation. Documentation bug fixing.                                                                                                     |
| 3.1      | 24 Apr 2026 | Sovereign-X | Updated architecture and components version                                                                                                                                                         |
| 3.0      | 19 Dec 2025 | Sovereign-X | Updated architecture and components version. Documentation bug fixing.                                                                                                                              |
| 2.4      | 14 Nov 2025 | Sovereign-X | Updated components version and refactoring the guide.                                                                                                                                               |
| 2.3      | 10 Oct 2025 | Sovereign-X | Updated architecture, components version and moved some chapters to User Manual.                                                                                                                    |
| 2.1      | 17 Jul 2025 | Sovereign-X | Updated components version.                                                                                                                                                                         |
| 2.0      | 12 Jun 2025 | Sovereign-X | Updated architecture and components version.                                                                                                                                                        |
| 1.3      | 06 May 2025 | Sovereign-X | Added generated pdf files. Updated links to newest documents version.                                                                                                                               |
| 1.1      | 10 Feb 2025 | Sovereign-X | Added generated pdf files. Updated links to newest documents version.                                                                                                                               |
| 1.0      | 20 Jan 2025 | Sovereign-X | Update of prerequisites. Added installation overview and installation details. Added document for manual testing and link to automated tests for onboarding. Version changes list and faq section.  |
| 0.1      | 28 Jun 2024 | Sovereign-X | SfR M6 first iteration                                                                                                                                                                              |

<!-- TOC -->
* [Installation Guide](#installation-guide)
  * [Document Control Information](#document-control-information)
  * [Document Approver(s) and Reviewer(s)](#document-approvers-and-reviewers)
  * [Document history](#document-history)
  * [Architecture overview Simpl-Open product](#architecture-overview-simpl-open-product)
  * [Actors Simpl-Open product](#actors-simpl-open-product)
  * [Release Version Strategy](#release-version-strategy)
  * [Simpl-Open Deployment](#simpl-open-deployment)
    * [Prerequisites](#prerequisites)
    * [Simpl-Open Individual Component Installation](#simpl-open-individual-component-installation)
      * [Mandatory Component](#mandatory-component)
      * [Optional Component](#optional-component)
    * [Simpl-Open Agents Deployment](#simpl-open-agents-deployment)
      * [Set-up Common Components](#set-up-common-components)
        * [Components Changelogs](#components-changelogs)
      * [Set-up the Dataspace Governance Authority](#set-up-the-dataspace-governance-authority)
        * [Components Changelogs](#components-changelogs-1)
      * [Set-up a Provider Participant](#set-up-a-provider-participant)
        * [Components Changelogs](#components-changelogs-2)
      * [Set-up a Data Consumer](#set-up-a-data-consumer)
      * [Components Changelogs](#components-changelogs-3)
  * [FAQ](#faq)
  * [Credits](#credits)
<!-- TOC -->

## Architecture overview Simpl-Open product

[Architecture overview](<https://code.europa.eu/simpl/simpl-open/foundations/architecture/-/blob/main/README.md?ref_type=heads>)

## Actors Simpl-Open product

[Actors](<https://code.europa.eu/simpl/simpl-open/foundations/architecture/-/blob/main/actors.md>)

## Release Version Strategy

The components, agents, and documentation of Simpl-Open use the standard versioning strategy [SemVer2.0](https://semver.org/spec/v2.0.0.html).

The version number is generated as follows: **MAJOR.MINOR.PATCH**:
- MAJOR version when incompatible API changes are made
- MINOR version when functionality in a backwards-compatible manner is added
- PATCH version when backwards-compatible bug fixes are made

## Simpl-Open Deployment

In the following sections, the installation steps for the Simpl-Open product are described. The first required step is follow the prerequisites.

### Prerequisites

Simpl-Open uses open source technologies to develop the data spaces.

The present installation guide is to be used to deploy the Simpl middleware on a Kubernetes platform. Nevertheless the Simpl middleware could be deployed on other platform such as bare metal, virtual machines or Docker.

In case of :

- virtual machines and bare metal it will be necessary to start from the source code.
- docker platform it will be possible to start from the provided OCI containers images

[Prerequisites: hardware, software and tooling](./Prerequisites.md)

> **New to Simpl-Open?** Follow the [single-path installation guide](./docs/single-path-guide.md). It takes you from an empty cluster to onboarded participants in 12 steps, with a check after every step, and can be tried on a laptop with the [local evaluation profile](./docs/local-lab/).
>
> | Document | Content |
> |---|---|
> | [docs/single-path-guide.md](./docs/single-path-guide.md) | All four agents + onboarding, step by step, tested end to end on Simpl-Open 4.1 |
> | [docs/local-lab/](./docs/local-lab/) | Local profile: kind, private domain `simpl.test`, browser-trusted local CA, admission policies instead of chart changes, scripted onboarding |
> | [docs/multi-cloud-stackit.md](./docs/multi-cloud-stackit.md) | Multi-cloud: every prerequisite mapped to STACKIT (German sovereign cloud) managed services |
> | [docs/plans/](./docs/plans/README.md) | What comes next: EDC 1.0 + CFM migration, vulnerability fixes, post-quantum, SDLC |
> | [docs/simpl-4.1-issues.md](./docs/simpl-4.1-issues.md) | Every 4.1 finding on MacBook, STACKIT and OVHcloud with its issue, workaround and status |
> | [docs/installation-findings.md](./docs/installation-findings.md) | 56 hands-on findings with evidence |
> | [docs/hackathon/ovh-r4.0-findings.md](./docs/hackathon/ovh-r4.0-findings.md) | Simpl-Open 4.0 on OVHcloud at the hackathon: stage record and 37 findings |
> | [docs/performance-tuning.md](./docs/performance-tuning.md) | Sizing and tuning with measurements |
> | [docs/testing.md](./docs/testing.md) | How to verify an installation: levels 1–4, official data-exchange test flows |
> | [docs/versions.md](./docs/versions.md) | Which chart versions and 4.1 patches were tested |
> | [docs/local-lab/security/CBOM.md](./docs/local-lab/security/CBOM.md) | Cryptography inventory (CBOM), post-quantum readiness and [roadmap](./docs/local-lab/security/PQC-ROADMAP.md) |

### Simpl-Open Individual Component Installation

**Simpl-Open Individual Component installation steps:**

#### Mandatory Component

[Mandatory Component Installation](./mandatory_component_installation.md)

#### Optional Component

The optional component are used for development purposes only. The list of optional components is as follows:
- RedPanda - UI for Kafka
- PgAdmin - UI for Postgres
- MailPit - mock SMTP server with UI

These components can be enabled/disabled by values in Common Components agent - [manifest example](https://code.europa.eu/simpl/simpl-open/cross-cutting/agents/common-components-chart/-/blob/v4.1.0/documents/deployment-guide/ARGOCD_DEPLOYMENT.md?ref_type=tags#example-argocd-application-manifest-with-values-that-must-be-replaced)

The exact part:

```yaml
        mailpit:
          enabled: true
        redpanda:
          enabled: true
        pg_admin:
          enabled: true
```

### Simpl-Open Agents Deployment

**Simpl-Open Agents high-level installation steps:**

#### Set-up Common Components

This is a prerequisite for any agents deployment. [Install/Deploy Common Components](https://code.europa.eu/simpl/simpl-open/cross-cutting/agents/common-components-chart/-/blob/v4.1.0/README.md?ref_type=tags)

In case you want more detailed information on the releases of the Common <https://code.europa.eu/simpl/simpl-open/cross-cutting/agents/common-components-chart/-/releases>

##### Components Changelogs

Common Components Change logs <https://code.europa.eu/simpl/simpl-open/cross-cutting/agents/common-components-chart/-/blob/v4.1.0/CHANGELOG.md?ref_type=tags>

#### Set-up the Dataspace Governance Authority

The Data Space participant that is accountable for creating, developing, operating, maintaining and enforcing the governance framework for a particular Data Space.

[Install/deploy a Governance Authority agent](https://code.europa.eu/simpl/simpl-open/cross-cutting/agents/governance-authority-agent-chart/-/blob/v4.1.2/README.md?ref_type=tags)

In case you want more detailed information on the releases of the DataSpace Governance Authority <https://code.europa.eu/simpl/simpl-open/cross-cutting/agents/governance-authority-agent-chart/-/releases>

##### Components Changelogs

Governance Authority Change logs <https://code.europa.eu/simpl/simpl-open/cross-cutting/agents/governance-authority-agent-chart/-/blob/v4.1.2/CHANGELOG.md?ref_type=tags>

#### Set-up a Provider Participant

A provider offering data, applications, infrastructure resources and services to the consumers or any other type of participant to enable them to process the data provided by the data providers.

[Install/deploy a Data Provider Agent](https://code.europa.eu/simpl/simpl-open/cross-cutting/agents/data-provider-agent-chart/-/blob/v4.1.1/README.md?ref_type=tags)
  
In case you want more detailed information on the releases of the Provider Participant <https://code.europa.eu/simpl/simpl-open/cross-cutting/agents/data-provider-agent-chart/-/releases>

##### Components Changelogs

Data Provider Change logs <https://code.europa.eu/simpl/simpl-open/cross-cutting/agents/data-provider-agent-chart/-/blob/v4.1.1/CHANGELOG.md?ref_type=tags>

#### Set-up a Data Consumer

A consumer aims at using data, applications and infrastructure shared by providers. They can search for these and use them as allowed by the policies. For data, this means typically either using them online by utilising the infrastructure and applications provided by application and infrastructure providers, or if policy allows, download them for local usage.

[Data Consumer Agent Installation](https://code.europa.eu/simpl/simpl-open/cross-cutting/agents/consumer-agent-chart/-/blob/v4.1.3/README.md?ref_type=tags)

In case you want more detailed information on the releases of the Data Consumer <https://code.europa.eu/simpl/simpl-open/cross-cutting/agents/consumer-agent-chart/-/releases>

##### Components Changelogs

Data Consumer Change logs <https://code.europa.eu/simpl/simpl-open/cross-cutting/agents/consumer-agent-chart/-/blob/v4.1.3/CHANGELOG.md?ref_type=tags>

## FAQ

1. `What are data spaces, and how do they relate to Simpl-Open?`
   </br> Data spaces are sector-specific ecosystems where organizations within the same industry can share and process data. Simpl-Open acts as a foundational layer for building and interconnecting these spaces, offering common services while allowing for additional customization specific to each data space.
2. `How does Simpl-Open ensure interoperability between data spaces?`
   </br> By being incorporated into multiple data spaces, Simpl-Open creates connections between them, enabling cross-space services. While these services may initially be limited, Simpl-Open allows stakeholders to deal with data space specifics when interpreting shared assets.
3. `What types of customizations are possible with Simpl-Open?`
   </br> Standards for data representation.
   </br> Quality certifications.
   </br> Peer review processes to ensure data quality and value for participants.
4. `How scalable is Simpl-Open?`
   </br> Simpl-Open supports scenarios involving large numbers of participants and stakeholders. The number of participants is only limited by technical feasibility.

## Credits

Simpl-Open uses open source technologies to develop the data spaces.
All the credits for each of the Simpl-Open component are defined following this link.
[Credits](./Credits.md)
