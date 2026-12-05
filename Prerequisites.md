# Prerequisites

<!-- TOC -->
- [Prerequisites](#prerequisites)
  - [Skills requirements](#skills-requirements)
  - [Hardware And Software requirements](#hardware-and-software-requirements)
    - [Hardware requirements](#hardware-requirements)
      - [Experimental environment](#experimental-environment)
      - [Production-like environment](#production-like-environment)
    - [Platform Requirements](#platform-requirements)
  - [Tools requirements](#tools-requirements)
    - [Recommended installation order](#recommended-installation-order)
  - [Tools administration](#tools-administration)
    - [External DNS](#external-dns)
      - [Purpose of External DNS](#purpose-of-external-dns)
      - [Installation of External DNS](#installation-of-external-dns)
    - [NFS Server for provisioning RWX PVs](#nfs-server-for-provisioning-rwx-pvs)
      - [Purpose of NFS Server](#purpose-of-nfs-server)
      - [Installation of NFS Server](#installation-of-nfs-server)
      - [Usage](#usage)
    - [Certificates](#certificates)
      - [Introduction](#introduction)
      - [Cluster Issuer](#cluster-issuer)
      - [Let's Encrypt](#lets-encrypt)
      - [NGINX](#nginx)
      - [Cert-Manager](#cert-manager)
      - [Integration in Kubernetes Cluster](#integration-in-kubernetes-cluster)
      - [Deployment](#deployment)
      - [Let's encrypt http and dns-01](#lets-encrypt-http-and-dns-01)
      - [Conclusion](#conclusion)
<!-- /TOC -->

## Skills requirements

- **Basic Knowledge of Kubernetes and ArgoCD**

  Familiarity with Kubernetes concepts, including pods, services, deployments, namespaces, and cluster administration.
  Understanding of ArgoCD basics, including application synchronization and GitOps workflow management.
  
  Deployment patterns used in this project:

  - *Sync waves* and the *app of apps* pattern (ArgoCD)
  - *Operator-based deployments* for ELK, Kafka, and PostgreSQL

- **Previous Administration Experience**

  Hands-on experience with administering and troubleshooting Kubernetes clusters and managing ArgoCD configurations is highly recommended.

- **Understanding of TLS (Transport Layer Security)**

  - Deploying a **participant**: Basic Knowledge of TLS principles, including certificate generation, management, and usage for secure communications.
  - Deploying a **governance authority**: *Advanced TLS knowledge is required*, including:

    - Certificate generation, management, and usage for secure communications
    - Securely setting up a certificate authority (CA) within *EJBCA*
    - Significant expertise in PKI concepts (CA hierarchy, certificate profiles, key protection)

- **Familiarity with ELK Stack for Monitoring**
  Basic understanding of Elasticsearch, Logstash, and Kibana (ELK) for monitoring and analyzing application logs and metrics, including:

  - Logging and metrics collection, analysis, and monitoring
  - Operator-based deployments (e.g. ECK, Elastic Cloud on Kubernetes)
  - Interaction with Kafka (ingestion pipelines and data flows)
  - Platform performance tuning in the scope of logging and metrics

- **Understanding of Kafka**

  Basic understanding of Kafka, including what is a broker, an event, a producer, a consumer, a topic and a partition.

## Hardware And Software requirements

Supported OS - any of the officially supported versions of Windows, macOS or Linux

### Hardware requirements

Below are presented the hardware requirements for two different usage scenario:

- If you want to experiment with Simpl-Open in a minimalistic environment, please refer to section [Experimental environment](#experimental-environment)
- If you want to test and deploy Simpl-Open at scale, please refer to section [Production-like environment](#production-like-environment)

#### Experimental environment

The requirements presented in this section only consider idle resources without any load on them. This should be sufficient for a single person doing manual experiments.

**Note:** an experimental environment is not a development environment. It is meant for evaluating and exploring the platform, not for continuous development. It does not account for concurrent users, CI/CD pipelines, automated test runs, or sustained workloads. Teams planning to develop on the platform should size their environment well beyond these figures.

All components should be deployed as single instance (without replicas, HA, performance).
In all the following steps with will required value file for the deployment the variable "resourcePreset" will have to be set to **low**.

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
  - Worker nodes: 1-3
  - Persistent volumes:
    - ReadWriteOnce: 50 GB
- Worker nodes sizing (by node):
  - CPU: 4
  - RAM: 16 GB

Data Provider minimum requirements:

- Kubernetes Cluster sizing:
  - Worker nodes: 1-3
  - Persistent volumes:
    - ReadWriteOnce: 35 GB
    - ReadWriteMany: 2 GB
- Worker nodes sizing (by node):
  - CPU: 8
  - RAM: 16 GB

Consumer minimum requirements:

- Kubernetes Cluster sizing:
  - Worker nodes: 1-3
  - Persistent volumes:
    - ReadWriteOnce: 20 GB
    - ReadWriteMany: 2 GB
- Worker nodes sizing (by node):
  - CPU: 4
  - RAM: 16 GB

Setting key *resourcePreset* in values of every agent:

- "default": preset, request CPU and RAM for every application
- "low": set the requests to 0 for every application and allow low usage of resources

### Platform Requirements

- "Vanilla" Kubernetes
- If the cluster "Vanilla" Kubernetes is self-hosted, you need to install and configure a load balancer services
  - one external IP is required by ingress
  - two extra IP is required by agents (one for each TLS gateway)
- **Publicly routable domain**: A publicly routable domain is required for the deployment. This domain is used to:
  - create DNS records managed by [External DNS](#external-dns) (e.g. `*.{namespaceTag}.{domainSuffix}`)
  - issue TLS certificates via [cert-manager](#certificates) using publicly trusted CAs (e.g. Let's Encrypt)
  - define the `host` rules of all nginx-ingress ingresses resources.
    The domain must be publicly resolvable so that external clients can reach the deployed services.

### Cluster constraints that are easy to miss

- **Default StorageClass must support ReadWriteMany**, or the RWX claim `init-bao-<namespace>-pvc` created by `openbao-init` has to be recreated on an RWX class (it sets no `storageClassName`). Otherwise OpenBao never initialises.
- **ingress-nginx must run with `--enable-ssl-passthrough`** (Helm: `controller.extraArgs.enable-ssl-passthrough=true`). The Kafka external listeners are published as passthrough ingresses.
- **Container images are amd64 only.** ARM nodes (Graviton, Ampere, Apple Silicon) run them only through emulation.
- **Agent namespaces must not contain `-`**, and all of them must be listed in Common Components' `agentList` before Common is deployed.
- **`secrets.role` must be `<secrets.secretEngine>-role`.** `openbao-config` creates exactly that Kubernetes auth role; any other name ends in `invalid role name` and no component can read its secrets.
- **Behind a TLS-inspecting proxy** (SASE, Zscaler, …) the proxy's root CA must be trusted by the nodes (image pulls) and by Argo CD's repo-server (chart downloads).

## Tools requirements

### Recommended installation order

Install the prerequisite tools in the following order:

1. Git
2. Helm
3. Kubernetes Cluster
4. Load Balancer
5. nginx-ingress
6. cert-manager
7. nfs-provisioner
8. Argo CD

Argo CD must be installed after the other prerequisite tools, because part of its configuration depends on parameters and resources created by them.

Provisioning of load balancer depends on who owns the network infrastructure around the Kubernetes cluster. Kubernetes itself doesn't include a load balancer, it relies on the environment or an add-on. Here's a breakdown by environment:

|        Environment        |               Typical Load Balancer                 |                Notes               |
|---------------------------|:---------------------------------------------------:|-----------------------------------:|
|     Cloud provider        | Managed cloud load balancer                         | Easiest, automatically provisioned |
|     Bare metal            | MetalLB, hardware LB, or external proxy             | No built-in cloud integration      |
|     On-premises           | MetalLB, F5, Citrix ADC, HAProxy, NGINX, VMware NSX | Depends on existing infrastructure |
|     Local cluster         | MetalLB, NodePort, port forwarding, tunnel          | Mainly for development             |

Additional configuration details for some components are described later in this document:

- [External DNS](#external-dns)
- [NFS Server for provisioning RWX PVs](#nfs-server-for-provisioning-rwx-pvs)
- [Certificates](#certificates)

| Tool | Version | Type | Description | Official page |
| --- | :---: | :---: | --- | --- |
| kubectl | 1.33.x or newer | Mandatory | Command-line client for all checks and post-deployment steps in this guide | [Official kubectl documentation](https://kubernetes.io/docs/tasks/tools/) |
| Git | 2.50.x or higher | Optional | Version control system for tracking and managing changes to agents | [Official Git documentation](https://git-scm.com) |
| Helm | 3.14.x or higher (Helm 4 works) | Mandatory | Package Manager for Kubernetes, used to install the prerequisites below | [Official Helm documentation](https://helm.sh) |
| Kubernetes Cluster | 1.33.x or newer | Mandatory | Kubernetes cluster provided via OVH. Other versions may work; tested with 1.33.x. | [Official kubernetes documentation](https://kubernetes.io/docs/concepts/overview) |
| Load Balancer | Provider dependent | Mandatory | K8S Component that distributes incoming requests. | [Official kubernetes documentation](https://kubernetes.io/docs/tasks/access-application-cluster/create-external-load-balancer) |
| Argo CD | 3.6.x or newer | Mandatory | GitOps continuous delivery (App-of-Apps pattern). Image: `quay.io/argoproj/argocd:v3.6.1` | [Official ArgoCD documentation](https://argo-cd.readthedocs.io/en/stable) |
| nginx-ingress | 1.15.x or newer | Mandatory | ingress-nginx is used to control how external traffic gets into cluster and reaches applications and it integrates with OVH load balancers. Recommend setting up custom error page. Image: `registry.k8s.io/ingress-nginx/controller:v1.15.1` | [Official nginx documentation](https://kubernetes.github.io/ingress-nginx/deploy/#quick-start) |
| cert-manager | 1.21.x or newer | Mandatory | Tool that automates HTTPS certificates inside Kubernetes cluster. It keeps certificates renewed and it integrates directly with ingress-nginx. Image: `quay.io/jetstack/cert-manager-controller:v1.21.1` | [Official cert-manager documentation](https://cert-manager.io/docs) |
| nfs-provisioner | 4.0.x or newer | Mandatory | Backend for *Read/Write many* volumes. Other version *might* work but tests were performed using 4.0.x version. Image used: `registry.k8s.io/sig-storage/nfs-provisioner:v4.0.8` | [Official nfs-provisioner documentation](https://github.com/kubernetes-sigs/nfs-ganesha-server-and-external-provisioner/tree/HEAD/charts/nfs-server-provisioner#nfs-server-provisioner) |
| metrics-server | 0.7.x or newer | Mandatory | The IAA charts create HorizontalPodAutoscalers; without metrics-server they can't read metrics and Argo CD reports the agents as *Degraded*. On kind/self-signed kubelets add `--kubelet-insecure-tls`. | [Official metrics-server documentation](https://github.com/kubernetes-sigs/metrics-server) |
| external-dns | 0.22.0 or newer | Optional | Used for automated DNS entry/subdomain creation and deletion via OVH API. This domain will be used to address all services and ingresses of the agent. Example pattern: `*.{namespaceTag}.{domainSuffix}`. Image: `registry.k8s.io/external-dns/external-dns:0.22.0` | [Official external-dns documentation](https://kubernetes-sigs.github.io/external-dns/latest) |

## Tools administration

[//]: # (  - Vault)

[//]: # (  - PostgreSQL DB)

[//]: # (  - Kafka)

[//]: # (  - Redis)

### External DNS

#### Purpose of External DNS

External DNS makes Kubernetes resources discoverable via public DNS server. it retrieves a list of resources (Services, Ingresses, etc.) from the Kubernetes API to determine a desired list of DNS records, and configures the DNS providers accordingly.

In a broader sense, External DNS allows you to control DNS records dynamically via Kubernetes resources in a DNS provider-agnostic way.

While we recommend strongly to use external-dns to manage your DNS entries using automation, one could achieve a manual DNS setup.

#### Installation of External DNS

**Current version is 0.22.0.**

1. Generate "consumer key", "application key" and "application secret" as described in [OVH Documentation](https://help.ovhcloud.com/csm/en-gb-api-getting-started-ovhcloud-api?id=kb_article_view&sysparm_article=KB0042784#advanced-usage-pair-ovhcloud-apis-with-an-application_2)

2. Create the "external-dns" namespace in the K8s cluster: `kubectl create namespace external-dns`

3. Create a secret in that namespace populated with the three OVH keys

```shell
kubectl -n external-dns create secret generic external-dns-ovh-keys --from-literal=ovh_consumer_key=<OVH_CONSUMER_KEY> --from-literal=ovh_application_key=<OVH_APPLICATION_KEY> --from-literal=ovh_application_secret=<OVH_APPLICATION_SECRET>
```

Install external-dns via Helm

```shell
helm -n external-dns install external-dns oci://registry-1.docker.io/bitnamicharts/external-dns --set provider=ovh --set ovh.secretName=external-dns-ovh-keys  --set txtOwnerId=<K8S CLUSTER NAME>
```

After the installation (if using the default values) the tool discovers all the ingresses and the services that are to be exposed,

Services of type LoadBalancer must be annotated with `external-dns.alpha.kubernetes.io/hostname: <HOSTNAME>`

The parameter **txtOwnerId** sets the ownership of the DNS records, so that more external-dns instance acting on the same DNS zone do not collide as each instance knows what its record are and tries to manage only those.

Two types of synchronization are supported:

1. **sync**: full sync
2. **upsert-only**: create and update records as needed, never remove records without replacement **(default)**

The tools are configured with the default (upsert-only) but can be easily modified via an Helm upgrade specifying (`--set policy=sync`) or directly editing the deployment.

### NFS Server for provisioning RWX PVs

#### Purpose of NFS Server

By default, the K8s clusters offer the possibility to provision block storage (RWO) Persistent Volumes using the pre-defined storage classes based on CSI Cynder provisioner (the driver used by OpenStack on which OVH cloud is based).
The cloud provider offers a file sharing (NFS) service but is too expensive and probably overkill for the present needs.
To let developers create a RWX-capable PVC, we opted of another solution.
We installed an NFS server directly into the cluster, using  **nfs-ganesha-server-and-external-provisioner**.

#### Installation of NFS Server

First check your StorageClass on k8s server and pick one which is going to be used:

```shell
kubectl get storageclass
```

Add and update repository:

```shell
helm repo add nfs-ganesha-server-and-external-provisioner https://kubernetes-sigs.github.io/nfs-ganesha-server-and-external-provisioner/
helm repo update
```

Install helm chart and replace `<your-storage-class>` with value you picked in the first step:

```shell
helm -n nfs-server install nfs-server nfs-ganesha-server-and-external-provisioner/nfs-server-provisioner --create-namespace --set persistence.enabled=true --set persistence.storageClass=<your-storage-class> --set persistence.size=10Gi
```

Where:

`--set persistence.enabled=true` → To create a PV for storing config data and the NFS-exported disk space.

`--set persistence.storageClass=csi-cinder-high-speed` → The storageClass to use for the PV

`--set persistence.size=10Gi` → The amount of this space to reserve for this PV that is shared for all NFS PVCs that are obtained from the NFS Provisioner

By default, the chart creates a StorageClass named "nfs" that can be used by developers to provision RWX PVCs.
Both storage classes "csi-cinder-high-speed" and "nfs" supports online resizing.

#### Usage

Create a PersistentVolumeClaim object using this template:

RWX PVC template:

```yaml
apiVersion: v1
kind: PersistentVolumeClaim
metadata:
  name: <name>
  namespace: <namespacename>
spec:
  accessModes:
  - ReadWriteMany
  resources:
    requests:
      storage: XXXGi
  storageClassName: nfs
```

And then mount this PVC as a volume in the workload manifest. More in [Configure a Pod to Use a PersistentVolume for Storage](https://kubernetes.io/docs/tasks/configure-pod-container/configure-persistent-volume-storage/)

```yaml
spec:
  containers:
    - name: <container_name>
      image: <image>
      volumeMounts:
        - mountPath: /path
          name: <volume_name>
  volumes:
    - name: <volume_name>
      persistentVolumeClaim:
        claimName: <name_of_rwx_claim>
```

### Certificates

#### Introduction

The below section explores the integration of three essential components in a Kubernetes (k8s) cluster: Let's Encrypt, NGINX, and Cert-Manager. These tools contribute significantly to the security and functionality of your applications by providing secure, automated, and scalable TLS/SSL certificates.

Supporting Self-signed CA is not supported by Simpl-Open because:

- Some are using global container CA bundle in /etc/ssl/pki but we have multiple images that behave differently in this regard
- Some are using CACERT from within the JDK/JRE used, they have to be identified and managed to inject and trust the custom CA

#### Cluster Issuer

Issuers, and ClusterIssuers, are Kubernetes resources that represent certificate authorities (CAs) that are able to generate signed certificates by honoring certificate signing requests. All cert-manager certificates require a referenced issuer that is in a ready condition to attempt to honor the request. In relation with cert-manger it's a configuration that tells cert-manager which CA to use and how to prove domain ownership.

#### Let's Encrypt

Let's Encrypt is a free, automated, and open Certificate Authority (CA) that aims to create a more secure and privacy-respecting web by encouraging the adoption of HTTPS. Let's Encrypt provides X.509 certificates for TLS encryption via an automated domain validation process.

Benefits:

1. Free certificates for all domains.
2. Automated domain validation process, requiring minimal manual intervention.
3. Support for the secure protocols TLS 1.2 and TLS 1.3.
4. Encourages a more secure web by promoting the use of HTTPS.

#### NGINX

NGINX is a popular open-source web server and reverse proxy that can also function as a load balancer, HTTP cache, and media server. In this context, it serves as an ingress controller for our k8s cluster, handling incoming traffic to our applications.

Benefits:

1. High performance, scalable, and efficient.
2. Load-balancing capabilities help distribute traffic evenly among application instances.
3. Can act as a reverse proxy, enabling additional functionality like SSL termination and caching.
4. Flexible configuration options to meet various use cases.

#### Cert-Manager

Cert-Manager is an open-source project that automates the management of TLS certificates for Kubernetes applications, here with Let's Encrypt as the Certificate Authority. It works seamlessly with Ingress resources, ensuring your applications are always protected by valid and up-to-date certificates.

Benefits:

1. Automated certificate issuance, renewal, and revocation.
2. Integrates with Kubernetes Ingress resources for easy deployment.
3. Supports the ACME validation modes HTTP-01 and DNS-01.
4. Provides a custom ResourceDefinition (CRD) for CertificateRequest objects.
5. Extensible via its CustomResourceDefinition and webhook interface.

#### Integration in Kubernetes Cluster

To take advantage of these tools together, follow these high-level steps:

1. Install and configure Cert-Manager in your k8s cluster (either through Helm or manually).
2. Create a ClusterIssuer (see below).
3. Annotate each Ingress with `cert-manager.io/cluster-issuer: <issuer name>`; cert-manager then creates the Certificate and its secret automatically.
4. Ensure that your ingress controller (e.g., NGINX) is configured to handle TLS traffic and trust Let's Encrypt issued certificates.
5. Observe as Cert-Manager automatically handles the issuance, renewal, and revocation of your TLS certificates based on the configured policies.

#### Deployment

Deployment of mentioned tools as [NGINX](https://artifacthub.io/packages/helm/ingress-nginx/ingress-nginx) and [cert-manager](https://artifacthub.io/packages/helm/cert-manager/cert-manager) can be configured via helm chart.

After deployment of ingress-nginx server check if external ip via load balancer is provided:

```shell
kubectl get svc ingress-nginx-controller -n ingress-nginx -o jsonpath='{.status.loadBalancer.ingress[0].ip}'
```

If there is no external ip provided than double check the helm ingress-nginx configuration and load balancer provisioning.

#### Let's encrypt http and dns-01

By default, let's encrypt is set up with http solver:

```yaml
apiVersion: cert-manager.io/v1
kind: ClusterIssuer
metadata:
  name: example-http # Add you custom name
spec:
  acme:
    email: example@example.eu # Add your custom email address
    privateKeySecretRef:
      name: letsencrypt-prod-http01-account-key   # ACME account key, one per issuer
    server: https://acme-v02.api.letsencrypt.org/directory
    solvers:
    - http01:
        ingress:
          class: nginx
---
apiVersion: cert-manager.io/v1
kind: ClusterIssuer
metadata:
  name: example-staging-http # Add you custom name
spec:
  acme:
    email: example@example.eu # Add your custom email address
    privateKeySecretRef:
      name: letsencrypt-staging-http01-account-key  # must differ from the production issuer
    server: https://acme-staging-v02.api.letsencrypt.org/directory
    solvers:
    - http01:
        ingress:
          class: nginx
```

The majority of Let’s Encrypt certificates are issued using HTTP validation, which allows for the easy installation of certificates on a single server. However, HTTP validation is not always suitable for issuing certificates for use on load-balanced websites, nor can it be used to issue wildcard certificates. In that case a DNS solver has to be deployed.

For dns solver we have to deploy additional cert-manager validation hook provided by OVH. In order to deploy it please see [this](https://artifacthub.io/packages/helm/cert-manager/cert-manager) documentation.

In order to deploy dns-01 solver we need to set up let's encrypt with proper solver configuration:

```yaml
apiVersion: cert-manager.io/v1
kind: ClusterIssuer
metadata:
  name: example-prod-dns # Add you custom name
spec:
  acme:
    email: example@example.eu # Add your custom email address
    privateKeySecretRef:
      name: letsencrypt-prod-dns01-account-key  # ACME account key (NOT the OVH credentials)
    server: https://acme-v02.api.letsencrypt.org/directory
    solvers:
    - dns01:
        webhook:
          config:
            authenticationMethod: application
            applicationKeyRef:
              key: applicationKey
              name: ovh-credentials
            applicationSecretRef:
              key: applicationSecret
              name: ovh-credentials
            applicationConsumerKeyRef:
              key: consumerKey
              name: ovh-credentials
            endpoint: ovh-eu
          groupName: example
          solverName: ovh
---
apiVersion: cert-manager.io/v1
kind: ClusterIssuer
metadata:
  name: example-staging-dns # Add custom name
spec:
  acme:
    email: example@example.eu # Add your custom email address
    privateKeySecretRef:
      name: letsencrypt-staging-dns01-account-key  # ACME account key (NOT the OVH credentials)
    server: https://acme-staging-v02.api.letsencrypt.org/directory 
    solvers:
    - dns01:
        webhook:
          config:
            authenticationMethod: application
            applicationKeyRef:
              key: applicationKey
              name: ovh-credentials
            applicationSecretRef:
              key: applicationSecret
              name: ovh-credentials
            applicationConsumerKeyRef:
              key: consumerKey
              name: ovh-credentials
            endpoint: ovh-eu
          groupName: example
          solverName: ovh
---
# Permissions for webhook in k8s cluster to access secret
apiVersion: rbac.authorization.k8s.io/v1
kind: ClusterRole
metadata:
  name: cert-manager-webhook-ovh
rules:
  - apiGroups: [""]
    resources: ["secrets"]
    resourceNames: ["ovh-credentials"] # must match the secret referenced in the issuers above
    verbs: ["get", "watch"]
---
apiVersion: rbac.authorization.k8s.io/v1
kind: ClusterRoleBinding
metadata:
  name: cert-manager-webhook-ovh
roleRef:
  apiGroup: rbac.authorization.k8s.io
  kind: ClusterRole
  name: cert-manager-webhook-ovh
subjects:
  - kind: ServiceAccount
    name: cert-manager-ovh-webhook-cert-manager-webhook-ovh
    namespace: cert-manager
```

Application secret is stored as an Secret resource and referenced in ClusterIssuer config.

In order to use http or dns-01 solver we need to include them in annotations of Ingress resource per application:

```yaml
apiVersion: networking.k8s.io/v1
kind: Ingress
metadata:
  annotations:
    cert-manager.io/cluster-issuer: example-prod-dns #Name of the cluster issuer
...
```

#### Conclusion

The integration of Let's Encrypt, NGINX, and Cert-Manager in a Kubernetes cluster provides a powerful and secure solution for managing TLS certificates at scale.
By automating the certificate lifecycle, you can ensure that your applications are always protected by valid and up-to-date certificates while minimizing manual intervention and costs.
