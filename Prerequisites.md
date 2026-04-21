# Prerequisites

<!-- TOC -->
- [Prerequisites](#prerequisites)
  - [Hardware And Software requirements](#hardware-and-software-requirements)
    - [Hardware requirements](#hardware-requirements)
      - [Experimental environment](#experimental-environment)
      - [Production-like environment](#production-like-environment)
    - [Platform Requirements](#platform-requirements)
  - [Skills requirements](#skills-requirements)
  - [Tools requirements](#tools-requirements)
<!-- /TOC -->

## Hardware And Software requirements

Supported OS - any of the officially supported versions of Windows, macOS or Linux

### Hardware requirements

Below are presented the hardware requirements for two different usage scenario:

- If you want to experiment with Simpl-Open in a minimalistic environment, please refer to section [Experimental environment](#experimental-environment)
- If you want to test and deploy Simpl-Open at scale, please refer to section [Production-like environment](#production-like-environment)

#### Experimental environment

The requirements presented in this section only considers idle resources without any load on them (which should be sufficient for a single person doing manual experiments).

All components should be deployed as single instance (without replicas, HA, performance).
In all the following steps with will required value file for the deployment the variable "resourcePreset" will have to be set to low.  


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

Consumer + Common components minimum requirements:

- Kubernetes Cluster sizing:
  - Worker nodes: 2
  - Persistent volumes:
    - ReadWriteOnce: 11 GB
- Worker nodes sizing (by node):
  - CPU: 4
  - RAM: 16 GB

#### Production-like environment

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

Setting key _resourcePreset_ in values of every agent:

- "default": preset, request CPU and RAM for every application
- "low": set the requests to 0 for every application and allow low usage of resources

### Platform Requirements

- "Vanilla" Kubernetes
- If the cluster "Vanilla" Kubernetes is self-hosted, you need to install and configure a load balancer services
  - one external IP is required by ingress
  - two extra IP is required by agents (one for each TLS gateway)

## Skills requirements

- **Basic Knowledge of Kubernetes and ArgoCD** <br>
  Familiarity with Kubernetes concepts, including pods, services, deployments, and namespaces.
  Understanding of ArgoCD basics, such as application synchronization and managing GitOps workflows.

- **Previous Administration Experience (Optional but Recommended)**<br>
  Hands-on experience with administering Kubernetes clusters and managing ArgoCD configurations is highly recommended.

- **Understanding of TLS (Transport Layer Security)** <br>
  Knowledge of TLS principles, including certificate generation, management, and usage for secure communications.

- **Familiarity with ELK Stack for Monitoring** <br>
  Basic understanding of Elasticsearch, Logstash, and Kibana (ELK) for monitoring and analyzing application logs.

## Tools requirements

| Tool                |        Version        | Description                                                                                                                                                                                                                    | Official page                                                       |
|---------------------|:---------------------:|--------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------|---------------------------------------------------------------------|
| Git                 |   2.47.x or higher    | Version control system for tracking and managing changes to agents                                                                                                                                                             | <https://git-scm.com>                                                 |
| Helm                |   3.14.x or higher    | Package Manager for Kubernetes                                                                                                                                                                                                 | <https://helm.sh>                                                    |
| Kubernetes Cluster  |    1.29.x or newer    | Other version _might_ work but tests were performed using 1.29.x version                                                                                                                                                       | <https://kubernetes.io>                                              |
| Argo CD             |    2.11.x or newer    | Used as GitOps tool . App of apps concept. <br/> Other version _might_ work but tests were performed using 2.11.x version. <br/> Image used: `quay.io/argoproj/argocd:v2.11.3`                                                 | <https://argo-cd.readthedocs.io/en/stable>                           |
| DNS sub-domain name |          N/A          | This domain will be used to address all services of the agent. <br/> example: `*.authority1.int.simpl-europe.eu`                                                                                                               |                                                                     |
| nginx-ingress       |    1.10.x or newer    | Used as ingress controller. <br/> Other version _might_ work but tests were performed using 1.10.x version. <br/> Recommend setting up custom error page. <br/> Image used: `registry.k8s.io/ingress-nginx/controller:v1.10.0` | <https://kubernetes.github.io/ingress-nginx>                         |
| cert-manager        |    1.15.x or newer    | Used for automatic cert management. <br/> Other version _might_ work but tests were performed using 1.15.x version. <br/> Image used: `quay.io/jetstack/cert-manager-controller::v1.15.3`                                      | <https://cert-manager.io>                                            |
| nfs-provisioner     |    4.0.x or newer     | Backend for _Read/Write many_ volumes. <br/> Other version _might_ work but tests were performed using 4.0.x version. <br/> Image used: `registry.k8s.io/sig-storage/nfs-provisioner:v4.0.8`                                   | <https://github.com/kubernetes-sigs/nfs-subdir-external-provisioner>  |
