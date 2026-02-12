# Installation Guide

| ![European Commission](https://european-union.europa.eu/sites/default/files/styles/oe_theme_medium_no_crop/public/2021-02/european-commission_0.jpg) | EUROPEAN COMMISSION <br> DIRECTORATE-GENERAL FOR COMMUNICATIONS NETWORKS, CONTENT AND TECHNOLOGY <br>Future Networks <br> Cloud and Software |
|------------------------------------------------------------------------------------------------------------------------------------------------------|:---------------------------------------------------------------------------------------------------------------------------------------------|

| D1.6.1 Simpl-Open Installation Guide |
|--------------------------------------|
| _SC1_                                |

## Document Control Information

| Settings         | Value                                |
|------------------|--------------------------------------|
| Document Title:  | D1.6.1 Simpl-Open Installation Guide |
| Project Title:   | SC1                                  |
| Document Author: | Sovereign-X                          |
| Doc. Version:    | 3.0                                  |
| Sensitivity:     | Limited                              |
| Date:            | 19 Dec 2025                          |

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

| Revision | Date        | Created by  | Short Description of Changes                                                                                                                                                                       |
|----------|-------------|-------------|----------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------|
| 3.0      | 19 Dec 2025 | Sovereign-X | Updated architecture and components version.                                                                                                                                                       |
| 2.4      | 14 Nov 2025 | Sovereign-X | Updated components version and refactoring the guide.                                                                                                                                              |
| 2.3      | 10 Oct 2025 | Sovereign-X | Updated architecture, components version and moved some chapters to User Manual.                                                                                                                   |
| 2.1      | 17 Jul 2025 | Sovereign-X | Updated components version.                                                                                                                                                                        |
| 2.0      | 12 Jun 2025 | Sovereign-X | Updated architecture and components version.                                                                                                                                                       |
| 1.3      | 06 May 2025 | Sovereign-X | Added generated pdf files. Updated links to newest documents version.                                                                                                                              |
| 1.1      | 10 Feb 2025 | Sovereign-X | Added generated pdf files. Updated links to newest documents version.                                                                                                                              |
| 1.0      | 20 Jan 2025 | Sovereign-X | Update of prerequisites. Added installation overview and installation details. Added document for manual testing and link to automated tests for onboarding. Version changes list and faq section. |
| 0.1      | 28 Jun 2024 | Sovereign-X | SfR M6 first iteration                                                                                                                                                                             |

<!-- TOC -->
- [Installation Guide](#installation-guide)
  - [Document Control Information](#document-control-information)
  - [Document Approver(s) and Reviewer(s)](#document-approvers-and-reviewers)
  - [Document history](#document-history)
  - [Overview Simpl-Open product](#overview-simpl-open-product)
  - [Simpl-Open agents architecture overview](#simpl-open-agents-architecture-overview)
  - [Simpl-Open Agents Deployment](#simpl-open-agents-deployment)
  - [Prerequisites](#prerequisites)
  - [Dataspace Installation Overview](#dataspace-installation-overview)
    - [1. Set-up Common Components](#1-set-up-common-components)
        - [Components Changelogs](#components-changelogs)
    - [2. Set-up the Dataspace Governance Authority](#2-set-up-the-dataspace-governance-authority)
      - [Components Changelogs](#components-changelogs-1)
    - [3. Set-up a Provider Participant](#3-set-up-a-provider-participant)
      - [Components Changelogs](#components-changelogs-2)
    - [4. Set-up a Data Consumer](#4-set-up-a-data-consumer)
      - [Components Changelogs](#components-changelogs-3)
- [Deployment validation and Testing topics](#deployment-validation-and-testing-topics)
  - [Testing artefacts](#testing-artefacts)
    - [Manual test cases](#manual-test-cases)
    - [Automated tests](#automated-tests)
      - [Onboarding](#onboarding)
  - [FAQ](#faq)
- [Credits](#credits)
<!-- /TOC -->

## Architecture overview Simpl-Open product

[Architecure overwiew](<https://code.europa.eu/simpl/simpl-open/architecture/-/blob/master/functional_and_technical_architecture_specifications/Functional-and-Technical-Architecture-Specifications.md?ref_type=heads#3-simpl-open-description>)

## Simpl-Open Agents Deployment

## Prerequisites

SIMPL-Open uses open source technologies to develop the data spaces.

The present installation guide is to be used to deploy the SIMPL middleware on a Kubernetes platform. Nevertheless the SIMPL middleware could be deployed on other platform such as bare bone system, virtual machine or docker.

In case of :

- virtual machines and bare bone system it will be necessary to start from the source code.
- docker platform it will be possible to start from the provided OCI containers images

All the credits for each of the SIMPL-Open component are defined following this link.
[Prerequisites : Hardware, software and tooling](./Prerequisites.md)

## Dataspace Installation Overview

**Simpl-Open Agents high-level installation steps:**

### 1. Set-up Common Components

This is a prerequisite for any agents deployment. [Install/Deploy Common Components](<https://code.europa.eu/simpl/simpl-open/development/agents/common_components/-/blob/main/documents/deployment-guide/README.md>)

#### Components Changelogs

Common Components Change logs <https://code.europa.eu/simpl/simpl-open/development/agents/common_components/-/blob/main/CHANGELOG.md>

### 2. Set-up the Dataspace Governance Authority

The Data Space participant that is accountable for creating, developing, operating, maintaining and enforcing the governance framework for a particular Data Space.

[Install/deploy a Governance Authority agent](https://code.europa.eu/simpl/simpl-open/development/agents/governance-authority/-/blob/main/documents/deployment-guide/README.md?ref_type=heads)

In case you want more detailled information on the releases of the DataSpace Governance Authority <https://code.europa.eu/simpl/simpl-open/development/agents/governance-authority/-/releases>

#### Components Changelogs

Governance Authority Change logs <https://code.europa.eu/simpl/simpl-open/development/agents/governance-authority/-/blob/main/CHANGELOG.md>

### 3. Set-up a Provider Participant

A provider offering data, applications, infrastructure resources and services to the consumers or any other type of participant to enable them to process the data provided by the data providers.

Install/deploy a Provider agent

- [Data Provider Agent Installation](https://code.europa.eu/simpl/simpl-open/development/agents/data-provider/-/blob/main/documents/deployment-guide/README.md)
- Infrastructure Provider Agent Installation
- Application Provider Agent Installation
  
In case you want more detailled information on the releases of the Provider Participant <https://code.europa.eu/simpl/simpl-open/development/agents/data-provider/-/releases>

#### Components Changelogs

Data Provider Change logs <https://code.europa.eu/simpl/simpl-open/development/agents/data_provider_change_logs.md>

### 4. Set-up a Data Consumer

A consumer aims at using data, applications and infrastructure shared by providers. They can search for these and use them as allowed by the policies. For data, this means typically either using them online by utilising the infrastructure and applications provided by application and infrastructure providers, or if policy allows, download them for local usage.

[Data Consumer Agent Installation](https://code.europa.eu/simpl/simpl-open/development/agents/consumer/-/blob/main/documents/deployment-guide/README.md?ref_type=heads) In case you want more detailled information on the releases of the Data Consumer agent <https://code.europa.eu/simpl/simpl-open/development/agents/consumer/-/releases>

### Components Changelogs

Data Consumer Change logs <https://code.europa.eu/simpl/simpl-open/development/agents/data_consumer_change_logs.md>

# Deployment validation and Testing topics

## Testing artefacts

### Manual test cases

[Manual Test Cases Documents](documents/manual_test_cases.pdf)

### Automated tests

#### Onboarding

<https://code.europa.eu/simpl/simpl-open/testing/simpl-integration-testing/-/blob/develop/postman-onboarding/onboarding_collection.json?ref_type=heads>

## FAQ

1. `What are data spaces, and how do they relate to Simpl-Open?`
   1. Data spaces are sector-specific ecosystems where organizations within the same industry can share and process data. Simpl-Open acts as a foundational layer for building and interconnecting these spaces, offering common services while allowing for additional customization specific to each data space.
2. `How does Simpl-Open ensure interoperability between data spaces?`
   1. By being incorporated into multiple data spaces, Simpl-Open creates connections between them, enabling cross-space services. While these services may initially be limited, Simpl-Open allows stakeholders to deal with data space specifics when interpreting shared assets.
3. `What types of customizations are possible with Simpl-Open?`
     1. Standards for data representation.
     2. Quality certifications.
     3. Peer review processes to ensure data quality and value for participants.
4. `How scalable is Simpl-Open?`
   1. Simpl-Open supports scenarios involving large numbers of participants and stakeholders. The number of participants is only limited by technical feasibility.
5. `Would it be possible for a contributor to use self-signed CA?`
   1. Supporting Self-signed CA is not supported by Simpl-Open because:
      - Some are using global container CA bundle in /etc/ssl/pki but we have multiple images that behave differently in this regard
      - Some are using CACERT from within the JDK/JRE used, they have to be identified and managed to inject and trust the custom CA
      - Using let's encrypt only requires to configure cert-manager + external-dns only.

## Credits

SIMPL-Open uses open source technologies to develop the data spaces.
All the credits for each of the SIMPL-Open component are defined following this link.
[Credits](./Credits.md)
