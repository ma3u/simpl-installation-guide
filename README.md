__WARNING__

Hashicorp Vault is [now under a BSL license](https://www.hashicorp.com/en/license-faq) which can cause non-compliance issues in specific use cases.
The team is actively working on mitigating this and will report back on this [GitLab issue](https://code.europa.eu/simpl/simpl-open/development/agents/data-provider/-/issues/2).
Until then, study their license to make sure your usage complies with their terms and conditions.

# Installation Guide

|![European Commission](https://european-union.europa.eu/sites/default/files/styles/oe_theme_medium_no_crop/public/2021-02/european-commission_0.jpg)                | EUROPEAN COMMISSION <br> DIRECTORATE-GENERAL FOR COMMUNICATIONS NETWORKS, CONTENT AND TECHNOLOGY <br>Future Networks <br> Cloud and Software |
|--------------------------------------------------------------------------------------------------------------------------------------------------------------------|:-----------------------------------------------------------------------------------------------------------------------------------------------------------|


| D1.6.1 Simpl-Open Installation Guide |
|--------------------------------------|
| **SC1**                              |


## Document Control Information

| Settings         | Value                                |
|------------------|--------------------------------------|
| Document Title:  | D1.6.1 Simpl-Open Installation Guide |
| Project Title:   | SC1                                  |
| Document Author: | Sovereign-X                          |
| Doc. Version:    | 2.3                                  |
| Sensitivity:     | Limited                              |
| Date:            | 10 Oct 2025                          |

## Document Approver(s) and Reviewer(s)

> **📘️** *NOTE: All Approvers are required. Records of each approver must be maintained. All Reviewers in the list are considered required unless explicitly listed as Optional.*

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
| 2.3      | 10 Oct 2025 | Sovereign-X | Updated architecture, components version and moved some chapters to User Manual.                                                                                                                   |
| 2.1      | 17 Jul 2025 | Sovereign-X | Updated components version.                                                                                                                                                                        |
| 2.0      | 12 Jun 2025 | Sovereign-X | Updated architecture and components version.                                                                                                                                                       |
| 1.3      | 06 May 2025 | Sovereign-X | Added generated pdf files. Updated links to newest documents version.                                                                                                                              |
| 1.1      | 10 Feb 2025 | Sovereign-X | Added generated pdf files. Updated links to newest documents version.                                                                                                                              |
| 1.0      | 20 Jan 2025 | Sovereign-X | Update of prerequisites. Added installation overview and installation details. Added document for manual testing and link to automated tests for onboarding. Version changes list and faq section. |
| 0.1      | 28 Jun 2024 | Sovereign-X | SfR M6 first iteration                                                                                                                                                                             |

<!-- TOC -->
* [Installation Guide](#installation-guide)
  * [Document Control Information](#document-control-information)
  * [Document Approver(s) and Reviewer(s)](#document-approvers-and-reviewers)
  * [Document history](#document-history)
  * [Overview Simpl-Open product](#overview-simpl-open-product)
  * [Simpl-Open agents architecture overview](#simpl-open-agents-architecture-overview)
* [Simpl-Open Agents Deployment](#simpl-open-agents-deployment)
  * [Prerequisites](#prerequisites)
    * [Hardware And Software requirements](#hardware-and-software-requirements)
      * [Hardware requirements](#hardware-requirements)
        * [Experimental environment](#experimental-environment)
        * [Production-like environment](#production-like-environment)
      * [Platform Requirements](#platform-requirements)
    * [Skills requirements](#skills-requirements)
    * [Tools requirements](#tools-requirements)
    * [Supported Configuration](#supported-configuration)
  * [Dataspace Installation Overview](#dataspace-installation-overview)
    * [1. Set-up Common Components](#1-set-up-common-components)
    * [2. Set-up the Dataspace Governance Authority](#2-set-up-the-dataspace-governance-authority)
    * [3. Set-up a Provider Participant](#3-set-up-a-provider-participant)
    * [4. Set-up a Data Consumer](#4-set-up-a-data-consumer)
  * [Version changes list](#version-changes-list)
  * [Components Changelogs](#components-changelogs)
  * [Common components installation](#common-components-installation)
    * [Installation description](#installation-description)
    * [Artefacts link](#artefacts-link)
    * [Troubleshooting](#troubleshooting)
  * [Governance agent installation](#governance-agent-installation)
    * [Installation description](#installation-description-1)
    * [Artefacts link](#artefacts-link-1)
    * [Troubleshooting](#troubleshooting-1)
  * [Data provider agent installation](#data-provider-agent-installation)
    * [Installation description](#installation-description-2)
    * [Artefacts link](#artefacts-link-2)
    * [Troubleshooting](#troubleshooting-2)
  * [Application provider agent installation](#application-provider-agent-installation)
    * [Installation description](#installation-description-3)
    * [Artefacts link](#artefacts-link-3)
    * [Troubleshooting](#troubleshooting-3)
  * [Infrastructure provider agent installation](#infrastructure-provider-agent-installation)
    * [Installation description](#installation-description-4)
    * [Artefacts link](#artefacts-link-4)
    * [Troubleshooting](#troubleshooting-4)
  * [Data consumer agent installation](#data-consumer-agent-installation)
    * [Installation description](#installation-description-5)
    * [Artefacts link](#artefacts-link-5)
    * [Troubleshooting](#troubleshooting-5)
* [Deployment validation and Testing topics](#deployment-validation-and-testing-topics)
  * [Testing artefacts](#testing-artefacts)
    * [Manual test cases](#manual-test-cases)
    * [Automated tests](#automated-tests)
      * [Onboarding](#onboarding)
  * [Troubleshooting](#troubleshooting-6)
    * [ArgoCD](#argocd)
    * [Known issues list](#known-issues-list)
  * [FAQ](#faq)
    * [General FAQ](#general-faq)
    * [Common Components FAQ](#common-components-faq)
    * [Governance Authority FAQ](#governance-authority-faq)
    * [Data Space Participant FAQ](#data-space-participant-faq)
* [Credits](#credits)
<!-- TOC -->

## Overview Simpl-Open product

With the ongoing exponential growth of data, there is a pressing need within the European Union to provide access to resilient and competitive data storage and processing capacities for both the private and the public sector.
In particular, the European Commission aims to address the need for more data sharing and decentralised data processing closer to the user (at the edge).
It is also critical to deploy EU data services in the public and private sectors to grant Europe a leading status as a data-driven society and improve data usage within the European Union.
The data services of various organisations within the same industry sector should be abstracted into sector-specific data spaces.
This could bring several benefits, such as greater productivity, improvements in health and well-being, adaptation to environment and climate change, transparent governance and convenient public services.
To support the above-mentioned objectives, the European Commission is creating an open source, multi-vendor, large-scale, modular and interoperable middleware called "Simpl-Open".
Simpl-Open will be the basis for a European Cloud Federation enabling the operation and interconnection within and in between various European data spaces and the safe migration of the users to the cloud.
Simpl-Open will federate data, application, and infrastructure across the European Union with secure, resilient, energy efficient, and accessible cloud-to-edge capabilities.
It will allow EU stakeholders to pool together resources to create more business value, increase resource usage efficiency, and reduce costs and duplication of efforts.
Simpl-Open considers both the public sector as well as EU business as core stakeholders.
Using the features provided by Simpl-Open, an open marketplace for EU resources will be created that enables energy-efficient reuse of efforts achieved by other EU participants.

The following figure displays how the architecture vision of Simpl-Open maps the five actor groups (see definition in Actors section) and different data spaces:

![Overview](images/overview1.png)

At the core of data spaces lie the five types of actors that Simpl-Open considers.
These actors are a symbolic representation of a distributed network of cooperating parties in an open ecosystem.
Simpl-Open, represented by the Simpl-Open Agent, spans across these actors, enabling asset sharing between them.
It provides common services on which data spaces can be built.
Simpl-Open stays agnostic to the specifics of a particular data space, allowing additional data space specific services to be added on top of Simpl-Open.
This added layer can, for example, contain standards on data representation, enforce common quality certifications, or define peer review rules to assess data quality.
The data space specific services tailor the ecosystem beyond simple sharing of assets; they make sure those assets become valuable to participants.

Simpl-Open does not only aim to be used to build data spaces, it also creates interoperability between data spaces.
As multiple data spaces incorporate Simpl-Open, data spaces become more connected.
This enables services to cross the boundaries of specific data spaces.
Such services will initially be more limited, as Simpl-Open cannot capture the details of all different data spaces.
It will be up to the user to deal with the specifics of each data space in interpreting the assets that it obtains.
To make this illustrative view more tangible, the following figure presents an example of how a set of distributed actors might interconnect to form a data space.
It is important to note that this figure displays one possible scenario of many possible ways different participants might interact.
The number of participants in a data space or the number of stakeholders behind a single actor is only limited by its technical feasibility.
This implies that large numbers of participants and stakeholders can interacts simultaneously.
The Simpl-Open Agent in the figure serves as an abstract component that actors need to deploy to become part of the data space.

![Overview](images/overview2.png)

## Simpl-Open agents architecture overview





![Components arhitecture](images/architecture.png)













# Simpl-Open Agents Deployment

## Prerequisites

### Hardware And Software requirements

Supported OS - any of the officially supported versions of Windows, macOS or Linux

#### Hardware requirements
Below are presented the hardware requirements for two different usage scenario:
- If you want to experiment with Simpl-Open in a minimalistic environment, please refer to section [Experimental environment](#experimental-environment)
- If you want to test and deploy Simpl-Open at scale, please refer to section [Production-like environment](#production-like-environment)

##### Experimental environment

The requirements presented in this section only considers idle resources without any load on them (which should be sufficient for a single person doing manual experiments).

All components should be deployed as single instance (without replicas, HA, performance).

Storage figures are highly dependent on Elastic configuration: the above figure is given for a retention limit configured to 10 GB. All the rest only requires 1 GB.


Common components minimum requirements:
- Kubernetes Cluster sizing:
    - Worker nodes: 1
    - Persistent volumes:
        - ReadWriteOnce: 11 GB
- Worker nodes sizing (by node):
    - CPU: 4
    - RAM: 16 GB

Governance Authority + Common components minimum requirements:
- Kubernetes Cluster sizing:
    - Worker nodes: 2
    - Persistent volumes:
        - ReadWriteOnce: 11 GB
- Worker nodes sizing (by node):
    - CPU: 4
    - RAM: 16 GB

Data Provider + Common components minimum requirements:
- Kubernetes Cluster sizing:
    - Worker nodes: 2
    - Persistent volumes:
        - ReadWriteOnce: 11 GB
- Worker nodes sizing (by node):
    - CPU: 4
    - RAM: 16 GB

Consumer minimum requirements:
- Kubernetes Cluster sizing:
    - Worker nodes: 2
    - Persistent volumes:
        - ReadWriteOnce: 11 GB
- Worker nodes sizing (by node):
    - CPU: 4
    - RAM: 16 GB


##### Production-like environment

Common components minimum requirements:
- Kubernetes Cluster sizing:
    - Worker nodes: 3
    - Persistent volumes:
        - ReadWriteOnce: 300 GB
- Worker nodes sizing (by node):
    - CPU: 8
    - RAM: 32 GB

Governance Authority minimum requirements:
- Kubernetes Cluster sizing:
    - Worker nodes: 3
    - Persistent volumes:
        - ReadWriteOnce: 50 GB
- Worker nodes sizing (by node):
    - CPU: 2
    - RAM: 10 GB

Data Provider minimum requirements:
- Kubernetes Cluster sizing:
    - Worker nodes: 3
    - Persistent volumes:
        - ReadWriteOnce: 35 GB
        - ReadWriteMany: 2 GB
- Worker nodes sizing (by node):
    - CPU: 4
    - RAM: 8 GB

Consumer minimum requirements:
- Kubernetes Cluster sizing:
    - Worker nodes: 3
    - Persistent volumes:
        - ReadWriteOnce: 20 GB
        - ReadWriteMany: 2 GB
- Worker nodes sizing (by node):
    - CPU: 2
    - RAM: 6 GB

Setting key **resourcePreset** in values of every agent:
  - "default": preset, request CPU and RAM for every application
  - "low": set the requests to 0 for every application and allow low usage of resources

#### Platform Requirements
- "Vanilla" Kubernetes
- If the cluster "Vanilla" Kubernetes is self-hosted, you need to install and configure a load balancer services
  - one external IP is required by ingress
  - two extra IP is required by agents (one for each TLS gateway)

### Skills requirements

- **Basic Knowledge of Kubernetes and ArgoCD** <br>
  Familiarity with Kubernetes concepts, including pods, services, deployments, and namespaces.
  Understanding of ArgoCD basics, such as application synchronization and managing GitOps workflows.

- **Previous Administration Experience (Optional but Recommended)**<br>
  Hands-on experience with administering Kubernetes clusters and managing ArgoCD configurations is highly recommended.

- **Understanding of TLS (Transport Layer Security)** <br>
  Knowledge of TLS principles, including certificate generation, management, and usage for secure communications.

- **Familiarity with ELK Stack for Monitoring** <br>
  Basic understanding of Elasticsearch, Logstash, and Kibana (ELK) for monitoring and analyzing application logs.

### Tools requirements

| Tool                |        Version        | Description                                                                                                                                                                                  | Official page                                                       |
|---------------------|:---------------------:|----------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------|---------------------------------------------------------------------|
| Git                 |   2.47.x or higher    | Version control system for tracking and managing changes to agents                                                                                                                           | https://git-scm.com                                                 |
| Helm                |   3.14.x or higher    | Package Manager for Kubernetes                                                                                                                                                               | https://helm.sh/                                                    |
| Kubernetes Cluster  |    1.29.x or newer    | Other version *might* work but tests were performed using 1.29.x version                                                                                                                     | https://kubernetes.io/                                              |
| Argo CD             |    2.11.x or newer    | Used as GitOps tool . App of apps concept. <br/> Other version *might* work but tests were performed using 2.11.x version. <br/> Image used: `quay.io/argoproj/argocd:v2.11.3`               | https://argo-cd.readthedocs.io/en/stable/                           |
| DNS sub-domain name |          N/A          | This domain will be used to address all services of the agent. <br/> example: `*.authority1.int.simpl-europe.eu`                                                                             |                                                                     |
| nginx-ingress       |    1.10.x or newer    | Used as ingress controller. <br/> Other version *might* work but tests were performed using 1.10.x version. <br/> Image used: `registry.k8s.io/ingress-nginx/controller:v1.10.0`             | https://kubernetes.github.io/ingress-nginx/                         |
| cert-manager        |    1.15.x or newer    | Used for automatic cert management. <br/> Other version *might* work but tests were performed using 1.15.x version. <br/> Image used: `quay.io/jetstack/cert-manager-controller::v1.15.3`    | https://cert-manager.io/                                            |
| Hashicorp Vault     |    1.17.x or newer    | Other version *might* work but tests were performed using 1.17.x version. <br/> Image used: `hashicorp/vault:1.17.2`                                                                         | https://www.vaultproject.io/                                        |
| nfs-provisioner     |    4.0.x or newer     | Backend for *Read/Write many* volumes. <br/> Other version *might* work but tests were performed using 4.0.x version. <br/> Image used: `registry.k8s.io/sig-storage/nfs-provisioner:v4.0.8` | https://github.com/kubernetes-sigs/nfs-subdir-external-provisioner  |

### Supported Configuration

## Dataspace Installation Overview

**Simpl-Open Agents high-level installation steps:**

### 1. Set-up Common Components

1. This is a prerequisite for any agents deployment. [Install/Deploy Common Components](https://code.europa.eu/simpl/simpl-open/development/agents/common_components/-/blob/main/documents/%20deployment-guide/README.md)

### 2. Set-up the Dataspace Governance Authority

  1. Prerequisites
     - [Common components installed](#1-set-up-common-components)
  2. [Install/deploy a Governance Authority agent](#installation-description)
  3. [Configure the Governance Authority credentials](https://code.europa.eu/simpl/simpl-open/development/iaa/documentation/-/blob/main/versioned_docs/2.5.x/EJBCA.md)
  4. [Dataspace Governance Authority Onboarding Procedure](https://code.europa.eu/simpl/simpl-open/development/iaa/documentation/-/blob/main/versioned_docs/2.5.x/user-manual/ONBOARD.md#authority)
  5. [Load in the Catalogue](https://code.europa.eu/simpl/simpl-open/development/data1/sdtooling-sd-schemas/-/tree/main/documents#upload-schema-and-ontology-in-federated-catalog):
     - Vocabulary definition
     - [Schema for infra](https://code.europa.eu/simpl/simpl-open/development/data1/sdtooling-sd-schemas/-/blob/main/yaml2shape/service-offering/infrastructure-offeringShape.ttl?ref_type=heads%29)
     - [Schema for data](https://code.europa.eu/simpl/simpl-open/development/data1/sdtooling-sd-schemas/-/blob/main/yaml2shape/service-offering/data-offeringShape.ttl?ref_type=heads%29)

### 3. Set-up a Provider Participant

  1. Prerequisites:
     - [Common components installed](#1-set-up-common-components)
     - [Existing Governance Authority with Created Onboarder Procedures](#2-set-up-the-dataspace-governance-authority)
     - [Follow Crossplane Installation Recommendations](https://code.europa.eu/simpl/simpl-open/development/infrastructure/infrastructure-crossplane/-/blob/main/documents/InstallGuide.md?ref_type=heads)
  2. Install/deploy a Provider agent
      - [Data Provider Agent Installation](https://code.europa.eu/simpl/simpl-open/development/agents/data-provider/-/blob/main/documents/deployment-guide/README.md)
      - [Infrastructure Provider Agent Installation](#infrastructure-provider-agent-installation)
      - [Application Provider Agent Installation](#application-provider-agent-installation)
  3. On the Governance authority, via the on-boarding front-end, onboard a Provider participant. [Onboarding a Participant](https://code.europa.eu/simpl/simpl-open/development/iaa/documentation/-/blob/main/versioned_docs/2.5.x/user-manual/ONBOARD.md#participant)
  4. The Governance Authority then approves, via the on-boarding front-end the Provider application [Authority Approval](https://code.europa.eu/simpl/simpl-open/development/iaa/documentation/-/blob/main/versioned_docs/2.5.x/user-manual/ONBOARD.md#3-the-notary-reviews-and-approves-the-onboarding-request)
  5. The Governance Authority generates key pair and CSR on the participant's frontend.
     - [Key-pair generation](https://code.europa.eu/simpl/simpl-open/development/iaa/documentation/-/blob/main/versioned_docs/2.5.x/user-manual/ONBOARD.md4-generate-the-key-pair)
     - [CRS generation](https://code.europa.eu/simpl/simpl-open/development/iaa/documentation/-/blob/main/versioned_docs/2.5.x/user-manual/ONBOARD.md#5-generate-the-certificate-signing-request-csr)
  6. Provider Participant user, on the on-boarding front-end, uploads the CSR and then download its credentials (certificate to connect to Gov. Authority).
     - [Upload CSR](https://code.europa.eu/simpl/simpl-open/development/iaa/documentation/-/blob/main/versioned_docs/2.5.x/user-manual/ONBOARD.md#6-upload-the-csr-to-the-authority-website)
     - [Download the Credential](https://code.europa.eu/simpl/simpl-open/development/iaa/documentation/-/blob/main/versioned_docs/2.5.x/user-manual/ONBOARD.md#7-download-the-credential-from-the-authority-website)
  7. Configure the downloaded credentials in the deployed Provider Participant. Upload the Credential to the Participant Agent. [Uploading the credentials](https://code.europa.eu/simpl/simpl-open/development/iaa/documentation/-/blob/main/versioned_docs/2.5.x/user-manual/ONBOARD.md#8-upload-the-credential-to-the-participant-agent)

### 4. Set-up a Data Consumer

  1. Prerequisites
     - [Common components installed](#1-set-up-common-components)
     - [Existing Governance Authority with Created Onboarder Procedures](#2-set-up-the-dataspace-governance-authority)
  2. Install/deploy a Data Consumer agent
     - [Data Consumer Agent Installation](https://code.europa.eu/simpl/simpl-open/development/agents/consumer/-/blob/main/documents/deployment-guide/README.md?ref_type=heads)
  3. On the Governance authority, via the on-boarding front-end, onboard a Data Consumer participant. [Onboarding a Participant](https://code.europa.eu/simpl/simpl-open/development/iaa/documentation/-/blob/main/versioned_docs/2.5.x/user-manual/ONBOARD.md#participant)
  4. The Governance Authority review and approves, via the on-boarding front-end the Data Consumer application. [Authority Approval](https://code.europa.eu/simpl/simpl-open/development/iaa/documentation/-/blob/main/versioned_docs/2.5.x/user-manual/ONBOARD.md#3-the-notary-reviews-and-approves-the-onboarding-request)
  5. The Governance Authority generates key pair and CSR on the participant's frontend.
      - [Key-pair generation](https://code.europa.eu/simpl/simpl-open/development/iaa/documentation/-/blob/main/versioned_docs/2.5.x/user-manual/ONBOARD.md#4-generate-the-key-pair)
      - [CRS generation](https://code.europa.eu/simpl/simpl-open/development/iaa/documentation/-/blob/main/versioned_docs/2.5.x/user-manual/ONBOARD.md#5-generate-the-certificate-signing-request-csr)
  6. Data Consumer user, on the on-boarding front-end, uploads the CSR and then download its credentials (certificate to connect to Gov. Authority or other dataspace participants agents).
      - [Upload CSR](https://code.europa.eu/simpl/simpl-open/development/iaa/documentation/-/blob/main/versioned_docs/2.5.x/user-manual/ONBOARD.md#6-upload-the-csr-to-the-authority-website)
      - [Download the Credential](https://code.europa.eu/simpl/simpl-open/development/iaa/documentation/-/blob/main/versioned_docs/2.5.x/user-manual/ONBOARD.md#7-download-the-credential-from-the-authority-website)
  7. Configure the downloaded credentials in the deployed Data Consumer. Upload the Credential to the Participant Agent. [Uploading the credentials](https://code.europa.eu/simpl/simpl-open/development/iaa/documentation/-/blob/main/versioned_docs/2.5.x/user-manual/ONBOARD.md#8-upload-the-credential-to-the-participant-agent)


## Version changes list

| Required artifact             | Version <br/> (patch version omitted as no technical differences between them) | Link                                                                                       | 
|-------------------------------|--------------------------------------------------------------------------------|--------------------------------------------------------------------------------------------|
| Common components             | 2.3.x                                                                          | https://code.europa.eu/simpl/simpl-open/development/agents/common_components/-/releases    |
| Governance authority          | 2.3.x                                                                          | https://code.europa.eu/simpl/simpl-open/development/agents/governance-authority/-/releases |
| Data Consumer agent           | 2.3.x                                                                          | https://code.europa.eu/simpl/simpl-open/development/agents/consumer/-/releases             |
| Data provider agent           | 2.3.x                                                                          | https://code.europa.eu/simpl/simpl-open/development/agents/data-provider/-/releases        |
| Infrastructure provider agent | 2.3.x                                                                          | https://code.europa.eu/simpl/simpl-open/development/agents/data-provider/-/releases        |

## Components Changelogs

| Component                                                                                     | Agent                                                           | Version                | Changelog                                                                                                                            |
|-----------------------------------------------------------------------------------------------|-----------------------------------------------------------------|------------------------|--------------------------------------------------------------------------------------------------------------------------------------|
| xfsc-catalogue - Neo4J, <br/> xfsc-catalogue - fc-postgres, <br/> xfsc-catalogue - fc-service | Governance Authority                                            | 1.0.11                 | https://code.europa.eu/simpl/simpl-open/development/gaia-x-edc/simpl-fc-service/-/blob/main/CHANGELOG.md?ref_type=heads              |
| catalogue query mapper adapter                                                                | Governance Authority                                            | 1.0.13                 | https://code.europa.eu/simpl/simpl-open/development/gaia-x-edc/simpl-fc-service/-/blob/main/CHANGELOG.md?ref_type=heads              |
| EJBCA                                                                                         | Governance Authority                                            | Keyfactor Chart: 1.0.7 | https://github.com/Keyfactor/ejbca-community-helm                                                                                    |
| Keycloak                                                                                      | Governance Authority, <br/> Data/Infra Provider, <br/> Consumer | Bitnami Chart: 22.2.5  | https://github.com/bitnami/charts/tree/keycloak/22.2.5/bitnami/keycloak                                                              |
| PostgreSQL                                                                                    | Common                                                          | 1.14.0                 | https://opensource.zalando.com/postgres-operator/                                                                                    |
| Onboarding                                                                                    | Governance Authority                                            | 2.4.0                  | https://code.europa.eu/simpl/simpl-open/development/iaa/onboarding/-/blob/main/CHANGELOG.md?ref_type=heads                           |
| Identity Provider                                                                             | Governance Authority                                            | 2.4.0                  | https://code.europa.eu/simpl/simpl-open/development/iaa/identity-provider/-/blob/main/changelog.md?ref_type=heads                    |
| Authentication Provider                                                                       | Governance Authority, <br/> Data/Infra Provider, <br/> Consumer | 2.4.2                  | https://code.europa.eu/simpl/simpl-open/development/iaa/authentication_provider/-/blob/main/changelog.md?ref_type=heads              |
| tier1-gateway (old SIMPL Cloud Gateway)                                                       | Governance Authority, <br/> Data/Infra Provider, <br/> Consumer | 2.4.0                  | https://code.europa.eu/simpl/simpl-open/development/iaa/tier1-gateway/-/blob/main/changelog.md?ref_type=heads                        |
| SIMPL FE                                                                                      | Governance Authority, <br/> Data/Infra Provider, <br/> Consumer | 2.4.0                  | https://code.europa.eu/simpl/simpl-open/development/iaa/simpl-fe/-/blob/main/changelog.md?ref_type=heads                             |
| User & Roles                                                                                  | Governance Authority, <br/> Data/Infra Provider, <br/> Consumer | 2.4.0                  | https://code.europa.eu/simpl/simpl-open/development/iaa/users-roles/-/blob/main/changelog.md?ref_type=heads                          |
| tier2-gateway (old TLS Gateway)                                                               | Governance Authority, <br/> Data/Infra Provider, <br/> Consumer | 2.4.0                  | https://code.europa.eu/simpl/simpl-open/development/iaa/tier2-gateway/-/blob/main/changelog.md?ref_type=heads                        |
| tier2-proxy                                                                                   | Governance Authority, <br/> Data/Infra Provider, <br/> Consumer | 1.0.1                  | https://code.europa.eu/simpl/simpl-open/development/iaa/tier2-proxy/-/blob/main/CHANGELOG.md?ref_type=heads                          |
| Security Attribute Provider                                                                   | Governance Authority                                            | 2.4.0                  | https://code.europa.eu/simpl/simpl-open/development/iaa/security-attributes-provider/-/blob/main/changelog.md?ref_type=heads         |
| Redis                                                                                         | Governance Authority, <br/> Data/Infra Provider, <br/> Consumer | 0.9.1                  | https://github.com/joeferner/redis-commander                                                                                         |
| Filebeat                                                                                      | Governance Authority, <br/> Data/Infra Provider, <br/> Consumer | 0.1.18                 | https://code.europa.eu/simpl/simpl-open/development/monitoring/eck-monitoring/-/blob/main/CHANGELOG.md?ref_type=heads                |
| catalogue-client-frontend                                                                     | Data/Infra Provider, <br/> Consumer                             | 1.2.7                  | https://code.europa.eu/simpl/simpl-open/development/gaia-x-edc/simpl-catalogue-client/-/blob/main/CHANGELOG.md?ref_type=heads        |
| SD creation wizard api (SD creator backend)                                                   | Data/Infra Provider                                             | 1.15.2                 | https://code.europa.eu/simpl/simpl-open/development/data1/sdtooling-api-be/-/blob/main/changelog.md?ref_type=heads                   |
| SD creator frontend (new UI)                                                                  | Data/Infra Provider                                             | 1.2.4                  | https://code.europa.eu/simpl/simpl-open/development/gaia-x-edc/simpl-sd-ui/-/blob/main/CHANGELOG.md?ref_type=heads                   |
| SD creation wizard api validation                                                             | Data/Infra Provider                                             | 1.14.0                 | https://code.europa.eu/simpl/simpl-open/development/data1/sdtooling-validation-api-be/-/blob/main/changelog.md?ref_type=heads        |
| Signer Service Backend                                                                        | Data/Infra Provider, <br/> Consumer                             | 0.0.5                  | https://code.europa.eu/simpl/simpl-open/development/gaia-x-edc/simpl-signer/-/blob/main/CHANGELOG.md?ref_type=heads                  |
| xfsc-advsearch-be                                                                             | Data/Infra Provider, <br/> Consumer                             | 1.14.2                 | https://code.europa.eu/simpl/simpl-open/development/data1/xfsc-advsearch-be/-/blob/main/changelog.md?ref_type=heads                  |
| edcconnectoradapter                                                                           | Data/Infra Provider, <br/> Consumer                             | 1.6.0                  | https://code.europa.eu/simpl/simpl-open/development/data1/edcconnectoradapter/-/blob/main/CHANGELOG.md?ref_type=heads                |
| simpl-edc                                                                                     | Data/Infra Provider, <br/> Consumer                             | 1.0.11                 | https://code.europa.eu/simpl/simpl-open/development/gaia-x-edc/simpl-edc/-/blob/main/CHANGELOG.md?ref_type=heads                     |
| simpl-files                                                                                   | Data/Infra Provider                                             | 1.1.0                  | https://code.europa.eu/simpl/simpl-open/development/data1/simpl-files/-/blob/main/CHANGELOG.md?ref_type=heads                        |
| Signer (Stubs)                                                                                | Data/Infra Provider, <br/> Consumer                             | 2.0.2                  | https://code.europa.eu/simpl/simpl-open/development/contract-billing/stubs/-/blob/main/CHANGELOG.md?ref_type=heads                   |
| Contract Manager                                                                              | Data/Infra Provider, <br/> Consumer                             | 2.0.9                  | https://code.europa.eu/simpl/simpl-open/development/contract-billing/contract/-/blob/main/CHANGELOG.md?ref_type=heads                |
| Gitea                                                                                         | Data/Infra Provider                                             | Gitea Chart: 10.4.1    | https://dl.gitea.com/charts                                                                                                          |
| Infrastructure-be                                                                             | Data/Infra Provider                                             | 1.0.7                  | https://code.europa.eu/simpl/simpl-open/development/infrastructure/infrastructure-be/-/blob/main/CHANGELOG.md?ref_type=heads         |
| Infrastructure-fe                                                                             | Data/Infra Provider                                             | 1.0.0                  | https://code.europa.eu/simpl/simpl-open/development/infrastructure/infrastructure-fe/-/blob/main/CHANGELOG.md?ref_type=heads         |
| Infrastructure-Crossplane                                                                     | Data/Infra Provider                                             | 2.1.3                  | https://code.europa.eu/simpl/simpl-open/development/infrastructure/infrastructure-crossplane/-/blob/main/CHANGELOG.md?ref_type=heads |
| Contract-Consumption-be                                                                       | Consumer                                                        | 1.11.0                 | https://code.europa.eu/simpl/simpl-open/development/data1/contract-consumption-be/-/blob/main/changelog.md?ref_type=heads            |
| Elastic Search, <br/> Kibana, <br/> Logstash, <br/> Metricbeat, <br/> Heartbeat               | Common                                                          | 0.1.18                 | https://code.europa.eu/simpl/simpl-open/development/monitoring/eck-monitoring/-/blob/main/CHANGELOG.md?ref_type=heads                |
| Elastic Operator Container                                                                    | Common                                                          | Elastic Chart: 3.0.0   |                                                                                                                                      |
| Kafka                                                                                         | Common                                                          | 1.2.0                  | https://code.europa.eu/simpl/simpl-open/development/common-components/kafka/-/blob/main/changelog.md?ref_type=heads                  |
| OpenBao                                                                                       | Common                                                          | 1.0.0                  |                                                                                                                                      |
| Notification                                                                                  | Common                                                          | 2.0.2                  | https://code.europa.eu/simpl/simpl-open/development/contract-billing/notification-service/-/blob/main/CHANGELOG.md?ref_type=heads    |
| PGAdmin                                                                                       | Common                                                          | 1.47.0                 | https://artifacthub.io/packages/helm/runix/pgadmin4                                                                                  |
| Common Agent                                                                                  | -                                                               | 2.3.0                  | https://code.europa.eu/simpl/simpl-open/development/agents/common_components/-/blob/main/changelog.md?ref_type=heads                 |
| Governance Agent                                                                              | -                                                               | 2.3.1                  | https://code.europa.eu/simpl/simpl-open/development/agents/governance-authority/-/blob/main/changelog.md?ref_type=heads              |
| Data/Infra Provider Agent                                                                     | -                                                               | 2.3.1                  | https://code.europa.eu/simpl/simpl-open/development/agents/data-provider/-/blob/main/changelog.md?ref_type=heads                     |
| Data Consumer Agent                                                                           | -                                                               | 2.3.1                  | https://code.europa.eu/simpl/simpl-open/development/agents/consumer/-/blob/main/changelog.md?ref_type=heads                          |

## Common components installation

### Installation description

[Common Components Installation Guide](https://code.europa.eu/simpl/simpl-open/development/agents/common_components/-/blob/main/documents/%20deployment-guide/README.md)

### Artefacts link

[Common Components Release Page](https://code.europa.eu/simpl/simpl-open/development/agents/common_components/-/releases)

### Troubleshooting

tbd

## Governance agent installation

### Installation description

[Governance Authority Installation Guide](https://code.europa.eu/simpl/simpl-open/development/agents/governance-authority/-/blob/main/documents/deployment-guide/README.md?ref_type=heads)

### Artefacts link

[Governance Authority Release Page](https://code.europa.eu/simpl/simpl-open/development/agents/governance-authority/-/releases)

### Troubleshooting

[Governance Authority Troubleshooting Section](https://code.europa.eu/simpl/simpl-open/development/agents/governance-authority/-/blob/main/documents/deployment-guide/README.md#troubleshooting)

## Data provider agent installation

### Installation description

[Data Provider Installation Guide](https://code.europa.eu/simpl/simpl-open/development/agents/data-provider/-/blob/main/documents/deployment-guide/README.md?ref_type=heads)

### Artefacts link

[Data Provider Release Page](https://code.europa.eu/simpl/simpl-open/development/agents/data-provider/-/releases)

### Troubleshooting

[Data Provider Troubleshooting Section](https://code.europa.eu/simpl/simpl-open/development/agents/data-provider/-/blob/main/documents/deployment-guide/README.md#troubleshooting)

## Application provider agent installation

> **📘️** *NOTE: This part of the documentation is not yet complete, as the corresponding feature is still under development. We will provide updates as soon as more details become available.*

### Installation description

### Artefacts link

### Troubleshooting

## Infrastructure provider agent installation

> **📘️** *NOTE: This part of the documentation is not yet complete, as the corresponding feature is still under development. We will provide updates as soon as more details become available.*

### Installation description

### Artefacts link

### Troubleshooting

## Data consumer agent installation

### Installation description

[Data Consumer Installation Guide](https://code.europa.eu/simpl/simpl-open/development/agents/consumer/-/blob/main/documents/deployment-guide/README.md?ref_type=heads)

### Artefacts link

[Data Consumer Release Page](https://code.europa.eu/simpl/simpl-open/development/agents/consumer/-/releases)

### Troubleshooting

[Data Consumer Troubleshooting Section](https://code.europa.eu/simpl/simpl-open/development/agents/consumer/-/blob/main/documents/deployment-guide/README.md?ref_type=heads#troubleshooting)

# Deployment validation and Testing topics

## Testing artefacts

### Manual test cases

[Manual Test Cases Documents](documents/manual_test_cases.pdf)

### Automated tests
 
#### Onboarding

https://code.europa.eu/simpl/simpl-open/testing/simpl-integration-testing/-/blob/develop/postman-onboarding/onboarding_collection.json?ref_type=heads

## Troubleshooting

### ArgoCD

| Issue                                                        | Solutions                                                                                                                                                                                                                                                 |
|--------------------------------------------------------------|-----------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------|
| ![alt text](./images/Troubleshooting/argocd_out_of_sync.png) | In ArgoCD, click on the Sync Apps Button, the following panel will appear on the right side ![alt text](./images/Troubleshooting/argocd_sync_prune_all_apps.png) Check the PRUNE option and click on ALL in the Apps section and click on the sync button |


### Known issues list

| Issue                          | Component                | Description                                                                                                                                                          |
|--------------------------------|--------------------------|----------------------------------------------------------------------------------------------------------------------------------------------------------------------|
| Data transfer input validation | contract-consumption-be  | https://code.europa.eu/simpl/simpl-open/development/data1/contract-consumption-be/-/blob/main/documents/user-manual/User%20Manual.md?ref_type=heads#possible-issues  |
|                                |                          |                                                                                                                                                                      |

## FAQ

### General FAQ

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

### Common Components FAQ

  1. `How do I set up the Common Components?`
     1. Install and deploy the shared infrastructure components needed for all agents. [Install/Deploy Common Components](#common-components-installation)

### Governance Authority FAQ

  1. `What is the Governance Authority Agent?`
     1. The data space participant that is accountable for creating, developing, operating, maintaining and enforcing the governance framework for a particular data space.
  2. `What is the prerequisite for governance authority installation`
     1. [Common components installed](#1-set-up-common-components)
  3. `What are the vault-related tasks during installation?`
     1. [Vault related tasks](https://code.europa.eu/simpl/simpl-open/development/agents/governance-authority#vault-related-tasks)
  4. `Are there additional steps after deployment?`
     1. Yes. Points 3-5 from [Set-up the Dataspace Governance Authority](#2-set-up-the-dataspace-governance-authority) describe the required steps to complete the governance authority set-up with post-installation configuration.
  5. `I am experiencing an error in the installation process. How to solve it?`
     1. [Troubleshooting Governance Authority](#troubleshooting-1)

### Data Space Participant FAQ

  1. `How do I install the SuperAdmin certificate in my browser?`
     1. Download the SuperAdmin certificate in PKCS#12 (*.p12) format.
     2. Follow browser-specific steps to import the certificate: [Example for Firefox](https://doc.primekey.com/ejbca-cloud/ejbca-cloud-aws/quick-start-guide/import-certificate-to-mozilla-firefox)
     3. Restart the browser if the certificate is not immediately recognized.
  2. `What is the purpose of the ManagementCA certificate, and how can I obtain it?`
     1. The ManagementCA certificate is used as the truststore for secure communications.
     2. Download it from the Admin Dashboard under CA Structure & CRL.
     3. Save the file in JKS format and securely store the password used during download.

# Credits

SIMPL-Open uses open source technologies to develop the data spaces. All the credits for each of the SIMPL-Open component are defined in the table below.



| Component                                                                                     | Agent                                                           | Credits                                                                                                                      |
|-----------------------------------------------------------------------------------------------|-----------------------------------------------------------------|------------------------------------------------------------------------------------------------------------------------------|
| xfsc-catalogue - Neo4J, <br/> xfsc-catalogue - fc-postgres, <br/> xfsc-catalogue - fc-service | Governance Authority                                            | https://code.europa.eu/simpl/simpl-open/development/gaia-x-edc/simpl-fc-service/-/blob/main/CREDITS.pdf?ref_type=heads       |
| catalogue query mapper adapter                                                                | Governance Authority                                            | https://code.europa.eu/simpl/simpl-open/development/gaia-x-edc/simpl-fc-service/-/blob/main/CHANGELOG.md?ref_type=heads      |
| EJBCA                                                                                         | Governance Authority                                            | https://github.com/Keyfactor/ejbca-community-helm/tree/v1.0.3?tab=readme-ov-file#license                                     |
| Keycloak                                                                                      | Governance Authority, <br/> Data/Infra Provider, <br/> Consumer | https://github.com/bitnami/charts/tree/keycloak/22.2.5/bitnami/keycloak#license                                              |
| PostgreSQL                                                                                    | Common                                                          | https://github.com/bitnami/charts/tree/postgresql/15.2.5/bitnami/postgresql#license                                          |
| Onboarding                                                                                    | Governance Authority                                            | https://code.europa.eu/simpl/simpl-open/development/iaa/onboarding/-/blob/main/CREDITS.pdf?ref_type=heads                    |
| Identity Provider                                                                             | Governance Authority                                            | https://code.europa.eu/simpl/simpl-open/development/iaa/identity-provider/-/blob/main/CREDITS.pdf?ref_type=heads             |
| Authentication Provider                                                                       | Governance Authority, <br/> Data/Infra Provider, <br/> Consumer | https://code.europa.eu/simpl/simpl-open/development/iaa/authentication_provider/-/blob/main/CREDITS.pdf?ref_type=heads       |
| tier1-gateway (old SIMPL Cloud Gateway)                                                       | Governance Authority, <br/> Data/Infra Provider, <br/> Consumer | https://code.europa.eu/simpl/simpl-open/development/iaa/tier1-gateway/-/blob/main/CREDITS.pdf?ref_type=heads                 |
| SIMPL FE                                                                                      | Governance Authority, <br/> Data/Infra Provider, <br/> Consumer | https://code.europa.eu/simpl/simpl-open/development/iaa/simpl-fe/-/blob/main/CREDITS.pdf?ref_type=heads                      |
| User & Roles                                                                                  | Governance Authority, <br/> Data/Infra Provider, <br/> Consumer | https://code.europa.eu/simpl/simpl-open/development/iaa/users-roles/-/blob/main/CREDITS.pdf?ref_type=heads                   |
| tier2-gateway (old TLS Gateway)                                                               | Governance Authority, <br/> Data/Infra Provider, <br/> Consumer | https://code.europa.eu/simpl/simpl-open/development/iaa/tier2-gateway/-/blob/main/CREDITS.pdf?ref_type=heads                 |
| Security Attribute Provider                                                                   | Governance Authority                                            | https://code.europa.eu/simpl/simpl-open/development/iaa/security-attributes-provider/-/blob/main/CREDITS.pdf?ref_type=heads  |
| Redis                                                                                         | Common                                                          | https://github.com/bitnami/charts/tree/redis/19.6.0/bitnami/redis#license                                                    |
| Filebeat                                                                                      | Governance Authority, <br/> Data/Infra Provider, <br/> Consumer | https://code.europa.eu/simpl/simpl-open/development/monitoring/eck-monitoring/-/blob/main/CREDITS.pdf                        |
| catalogue-client-frontend                                                                     | Data/Infra Provider, <br/> Consumer                             | https://code.europa.eu/simpl/simpl-open/development/gaia-x-edc/simpl-catalogue-client/-/blob/main/CREDITS.pdf?ref_type=heads |
| SD creation wizard api (SD creator backend)                                                   | Data/Infra Provider                                             | https://code.europa.eu/simpl/simpl-open/development/data1/sdtooling-api-be/-/blob/main/CREDITS.pdf                           |
| SD creator frontend (new UI)                                                                  | Data/Infra Provider                                             | https://code.europa.eu/simpl/simpl-open/development/gaia-x-edc/simpl-sd-ui/-/blob/main/CREDITS.pdf?ref_type=heads            |
| SD creation wizard api validation                                                             | Data/Infra Provider                                             | https://code.europa.eu/simpl/simpl-open/development/data1/sdtooling-validation-api-be/-/blob/main/CREDITS.pdf?ref_type=heads |
| Signer Service Backend                                                                        | Data/Infra Provider, <br/> Consumer                             |                                                                                                                              |
| xfsc-advsearch-be                                                                             | Data/Infra Provider, <br/> Consumer                             | https://code.europa.eu/simpl/simpl-open/development/data1/xfsc-advsearch-be/-/blob/main/CREDITS.pdf?ref_type=heads           |
| edcconnectoradapter                                                                           | Data/Infra Provider, <br/> Consumer                             |                                                                                                                              |
| simpl-edc                                                                                     | Data/Infra Provider, <br/> Consumer                             | https://code.europa.eu/simpl/simpl-open/development/gaia-x-edc/simpl-edc/-/blob/main/CREDITS.pdf?ref_type=heads              |
| simpl-files                                                                                   | Data/Infra Provider                                             |                                                                                                                              |
| Signer (Stubs)                                                                                | Data/Infra Provider, <br/> Consumer                             | https://code.europa.eu/simpl/simpl-open/development/contract-billing/stubs/-/blob/main/CREDITS.pdf?ref_type=heads            |
| Contract Manager                                                                              | Data/Infra Provider, <br/> Consumer                             | https://code.europa.eu/simpl/simpl-open/development/contract-billing/contract/-/blob/main/CREDITS.pdf?ref_type=heads         |
| Gitea                                                                                         | Data/Infra Provider                                             |                                                                                                                              |
| Infrastructure-be                                                                             | Data/Infra Provider                                             | https://code.europa.eu/simpl/simpl-open/development/infrastructure/infrastructure-be/-/blob/main/CREDITS.pdf?ref_type=heads  |
| Infrastructure-fe                                                                             | Data/Infra Provider                                             | https://code.europa.eu/simpl/simpl-open/development/infrastructure/infrastructure-fe/-/blob/main/CREDITS.pdf?ref_type=heads  |
| Infrastructure-Crossplane                                                                     | Data/Infra Provider                                             |                                                                                                                              |
| Contract-Consumption-be                                                                       | Consumer                                                        | https://code.europa.eu/simpl/simpl-open/development/data1/contract-consumption-be/-/blob/main/CREDITS.pdf?ref_type=heads     |
| Elastic Search, <br/> Kibana, <br/> Logstash, <br/> Metricbeat, <br/> Heartbeat               | Common                                                          | https://code.europa.eu/simpl/simpl-open/development/monitoring/eck-monitoring/-/blob/main/CREDITS.pdf?ref_type=heads         |
| Elastic Operator Container                                                                    | Common                                                          |                                                                                                                              |
| Kafka                                                                                         | Common                                                          |                                                                                                                              |
| Vault                                                                                         | Common                                                          | https://github.com/hashicorp/vault-helm/blob/main/LICENSE                                                                    |
| Notification                                                                                  | Common                                                          |                                                                                                                              |



