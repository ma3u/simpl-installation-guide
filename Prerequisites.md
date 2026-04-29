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
  - [Tools administration](#tools-administration)
    - [External DNS](#external-dns)
      - [Installation](#installation)
    - [NFS Server for provisioning RWX PVs](#nfs-server-for-provisioning-rwx-pvs)
      - [Purpose](#purpose)
      - [Installation](#installation-1)
      - [Usage](#usage)
    - [Certificates](#certificates)
      - [Introduction](#introduction)
      - [Integration in Kubernetes Cluster](#integration-in-kubernetes-cluster)
      - [Deployment](#deployment)
    - [Vault Administration](#vault-administration)
      - [Introduction](#introduction-1)
      - [Installation](#installation)
      - [Initializing and Unsealing Vault](#initializing-and-unsealing-vault)
      - [Managing Vault](#managing-vault)
      - [High Availability Configuration (HA)](#high-availability-configuration-ha)
    - [Kafka Administration](#kafka-administration)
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

| Tool                |        Version        | Description                                                                                                                                                                                                                    | Official page                                                        |
|---------------------|:---------------------:|--------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------|----------------------------------------------------------------------|
| Git                 |   2.47.x or higher    | Version control system for tracking and managing changes to agents                                                                                                                                                             | <https://git-scm.com>                                                |
| Helm                |   3.14.x or higher    | Package Manager for Kubernetes                                                                                                                                                                                                 | <https://helm.sh>                                                    |
| Kubernetes Cluster  |    1.29.x or newer    | Other version _might_ work but tests were performed using 1.29.x version                                                                                                                                                       | <https://kubernetes.io>                                              |
| Argo CD             |    2.11.x or newer    | Used as GitOps tool . App of apps concept. <br/> Other version _might_ work but tests were performed using 2.11.x version. <br/> Image used: `quay.io/argoproj/argocd:v2.11.3`                                                 | <https://argo-cd.readthedocs.io/en/stable>                           |
| DNS sub-domain name |          N/A          | This domain will be used to address all services of the agent. <br/> example: `*.authority1.int.simpl-europe.eu`                                                                                                               |                                                                      |
| nginx-ingress       |    1.10.x or newer    | Used as ingress controller. <br/> Other version _might_ work but tests were performed using 1.10.x version. <br/> Recommend setting up custom error page. <br/> Image used: `registry.k8s.io/ingress-nginx/controller:v1.10.0` | <https://kubernetes.github.io/ingress-nginx>                         |
| cert-manager        |    1.15.x or newer    | Used for automatic cert management. <br/> Other version _might_ work but tests were performed using 1.15.x version. <br/> Image used: `quay.io/jetstack/cert-manager-controller::v1.15.3`                                      | <https://cert-manager.io>                                            |
| nfs-provisioner     |    4.0.x or newer     | Backend for _Read/Write many_ volumes. <br/> Other version _might_ work but tests were performed using 4.0.x version. <br/> Image used: `registry.k8s.io/sig-storage/nfs-provisioner:v4.0.8`                                   | <https://github.com/kubernetes-sigs/nfs-subdir-external-provisioner> |

## Tools administration


[//]: # (  - Vault)

[//]: # (  - PostgreSQL DB)

[//]: # (  - Kafka)

[//]: # (  - Redis)

### External DNS

External DNS makes Kubernetes resources discoverable via public DNS server. it retrieves a list of resources (Services, Ingresses, etc.) from the Kubernetes API to determine a desired list of DNS records, and configures the DNS providers accordingly.

In a broader sense, External DNS allows you to control DNS records dynamically via Kubernetes resources in a DNS provider-agnostic way.


#### Installation

**Current version is 0.15.0.**

1. Generate "consumer key", "application key" and "application secret" as described in [OVH Documentation](https://help.ovhcloud.com/csm/en-gb-api-getting-started-ovhcloud-api?id=kb_article_view&sysparm_article=KB0042784#advanced-usage-pair-ovhcloud-apis-with-an-application_2)
   A new "OVH Application" has beel created with the name **"external-dns-new"**
   The keys for this application are stored in the DevOps Vault but can be also retrieved by an API call as described on the previous link

2. Create "external-dns" namespace in the K8s cluster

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

The tools are configured with the default (upsert-only) but can be easily modified via an Helm upgrade specifying (–set policy=sync) or directly editing the deployment.

### NFS Server for provisioning RWX PVs

#### Purpose
By default, the K8s clusters offer the possibility to provision block storage (RWO) Persistent Volumes using the pre-defined storage classes based on CSI Cynder provisioner (the driver used by OpenStack on which OVH cloud is based).
The cloud provider offers a file sharing (NFS) service but is too expensive and probably overkill for the present needs.
To let developers create a RWX-capable PVC, we opted of another solution.
We installed an NFS server directly into the cluster, using  **nfs-ganesha-server-and-external-provisioner**.

#### Installation

```shell
helm -n nfs-server install nfs-server nfs-ganesha-server-and-external-provisioner/nfs-server-provisioner --set persistence.enabled=true --set persistence.storageClass=csi-cinder-high-speed --set persistence.size=10Gi
```

Where:

`--set persistence.enabled=true` → To create a PV for storing config data and the NFS-exported disk space.

`--set persistence.storageClass=csi-cinder-high-speed` → The storageClass to use for the PV

`--set persistence.size=10Gi` → The amount of this space to reserve for this PV that is shared for all NFS PVCs that are obtained from the NFS Provisioner

By default, the chart creates a StorageClass named "nfs" that can be used by developers to provision RWX PVCs.
Both storage classes "csi-cinder-high-speed" and "nfs" supports online resizing.


#### Usage


Create a PersistentVolumeClaim object using this template:

RWX PVC template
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

**Let's Encrypt**

Let's Encrypt is a free, automated, and open Certificate Authority (CA) that aims to create a more secure and privacy-respecting web by encouraging the adoption of HTTPS. Let's Encrypt provides X.509 certificates for TLS encryption via an automated domain validation process.

**Benefits:**

1. Free certificates for all domains.
2. Automated domain validation process, requiring minimal manual intervention.
3. Support for the secure protocols TLS 1.2 and TLS 1.3.
4. Encourages a more secure web by promoting the use of HTTPS.

**NGINX**

NGINX is a popular open-source web server and reverse proxy that can also function as a load balancer, HTTP cache, and media server. In this context, it serves as an ingress controller for our k8s cluster, handling incoming traffic to our applications.

**Benefits:**

1. High performance, scalable, and efficient.
2. Load-balancing capabilities help distribute traffic evenly among application instances.
3. Can act as a reverse proxy, enabling additional functionality like SSL termination and caching.
4. Flexible configuration options to meet various use cases.

**Cert-Manager**

Cert-Manager is an open-source project that automates the management of TLS certificates for Kubernetes applications using Let's Encrypt as its Certificate Authority. It works seamlessly with Ingress resources, ensuring your applications are always protected by valid and up-to-date certificates.

**Benefits:**

1. Automated certificate issuance, renewal, and revocation.
2. Integrates with Kubernetes Ingress resources for easy deployment.
3. Supports various certificate validation modes (e.g., DNS-01, TLS-SNI-01).
4. Provides a custom ResourceDefinition (CRD) for CertificateRequest objects.
5. Extensible via its CustomResourceDefinition and webhook interface.

#### Integration in Kubernetes Cluster

To take advantage of these tools together, follow these high-level steps:

1. Install and configure Cert-Manager in your k8s cluster (either through Helm or manually).
2. Create a CertificateRequest object in the k8s cluster to request a certificate for your Ingress resource.
3. Configure your Ingress resources to use annotations provided by Cert-Manager to reference the appropriate CertificateRequest.
4. Ensure that your ingress controller (e.g., NGINX) is configured to handle TLS traffic and trust Let's Encrypt issued certificates.
5. Observe as Cert-Manager automatically handles the issuance, renewal, and revocation of your TLS certificates based on the configured policies.

#### Deployment
Deployment of mentioned tools are already automated via terraform. All what needs to be done is execution of 'terragrunt apply' for each instance of cluster in helm folder. Nginx and cert-manager helm charts need to be updated with fleet config after deployment.


**Let's encrypt http and dns-01 solver**

By default, let's encrypt is set up with http solver. In case there are issues with it we can deploy let's encrypt with dns-01 solver.

![lets-encrypt1](images/Prerequisites/lets-encrypt1.png)

In order to deploy dns-01 solver we need to set up let's encrypt with proper solver configuration:

![lets-encrypt2](images/Prerequisites/lets-encrypt2.png)

After that we have to deploy additional cert-manager validation hook provided by OVH. In order to deploy it please see this documentation.

Credentials for dns-01 are already generated and present in our admin (vault)[https://vault.tools.simpl-europe.eu/ui/vault/secrets/admin/kv/admin-tools/details?version=4]. There is no need to create new one. Application secret is stored as an Secret resource and referenced in ClusterIssuer config.

In order to use http or dns-01 solver we need to include them in annotations of Ingress resource per application:

![nginx1](images/Prerequisites/nginx1.png)

**Conclusion**

The integration of Let's Encrypt, NGINX, and Cert-Manager in a Kubernetes cluster provides a powerful and secure solution for managing TLS certificates at scale.
By automating the certificate lifecycle, you can ensure that your applications are always protected by valid and up-to-date certificates while minimizing manual intervention and costs.

### Vault Administration

#### Introduction

This documentation provides guidance for administering HashiCorp Vault, including installation on Kubernetes using Helm, unsealing, and general maintenance tasks.

#### Installation

**Prerequisites**

Before installing Vault, ensure you have the following:

- Kubernetes cluster (Minikube, EKS, AKS, GKE, etc.)
- Helm installed (helm version)
- kubectl installed (kubectl version)

**Steps**

1. Add the HashiCorp Helm Repository
    ```shell
    helm repo add hashicorp https://helm.releases.hashicorp.com
    helm repo update
    ```
2. Install Vault Using Helm
   ```shell
    helm install vault hashicorp/vault --set "server.dev.enabled=true"
   ```
   For a production setup, use:
   ```shell
   helm install vault hashicorp/vault --values values.yaml
   ```

3. Verify Installation
   ```shell
   kubectl get pods -l app.kubernetes.io/name=vault
   ```
   Ensure all Vault pods are running before proceeding.

4. Port Forward to Access Vault UI
   ```shell
   kubectl port-forward svc/vault 8200:8200
   ```
   Now, Vault UI is accessible at http://localhost:8200.

#### Initializing and Unsealing Vault

1. Initialize Vault
   Run the following command to initialize Vault:
   ```shell
   kubectl exec -it vault-0 -- vault operator init
   ```
   > **📘️** *NOTE: This command returns Unseal Keys and a Root Token. Store these securely!*

2. Step 2: Unseal Vault (CLI)
   Vault is sealed by default. To unseal, use:
   ```shell
   kubectl exec -it vault-0 -- vault operator unseal <UNSEAL_KEY_1>
   kubectl exec -it vault-0 -- vault operator unseal <UNSEAL_KEY_2>
   kubectl exec -it vault-0 -- vault operator unseal <UNSEAL_KEY_3>
   ```
   Vault requires multiple unseal keys (default: 3 of 5).

3. Unseal Vault (Vault UI)
  1. Open the Vault UI (http://localhost:8200).
  2. Login with the root token.
  3. If Vault is sealed, you will see a notification to Unseal Vault.
  4. Click Unseal.
  5. Enter an Unseal Key and click Submit.
  6. Repeat this process with additional unseal keys until Vault is fully unsealed.

4. Authenticate
   Login using the root token:
   ```shell
   kubectl exec -it vault-0 -- vault login <ROOT_TOKEN>
   ```

#### Managing Vault

**Enable Secrets Engine**

Example: Enable KV Secrets Engine

```shell
vault secrets enable -path=secret kv
```

**Storing a Secret (CLI)**

```shell
vault kv put secret/mysecret key1=value1 key2=value2
```

**Retrieving a Secret (CLI)**
```shell
vault kv get secret/mysecret
```

**Storing a Secret (Vault UI)**
1. Open the Vault UI (http://localhost:8200).
2. Navigate to **Secrets** > **Enable new engine**.
3. Select **KV** and enable it under the path _secret/_.
4. Click **Create Secret**.
5. Enter a name, e.g., _mysecret_.
6. Add key-value pairs (e.g., _key1: value1, key2: value2_)
7. Click **Save**.

**Creating a Policy (Vault UI)**

1. Open the Vault UI (http://localhost:8200).
2. Navigate to **Access > Policies**.
3. Click **Create ACL Policy**.
4. Enter a policy name, e.g., _my-policy_.
5. Add the following policy rules:
    ```yaml
    path "secret/*" {
    capabilities = ["read", "list"]
    }
    ```
6. Click **Save Policy**.

**Creating a User Role (CLI)**

```shell
vault write auth/userpass/users/user1 password=securepassword policies=my-policy
```

**Creating a User Role (Vault UI)**

1. Open the Vault UI (http://localhost:8200).
2. Navigate to **Access > Auth Methods**.
3. Enable the **Userpass** authentication method.
4. Click **Create User**.
5. Enter a username (_user1_) and password (_securepassword_).
6. Assign the _my-policy_ policy.
7. Click **Save**.

**Logging in as the New User (CLI)**
```shell
vault login -method=userpass username=user1 password=securepassword
```

**Logging in as the New User (Vault UI)**

1. Open the Vault UI (http://localhost:8200).
2. Click **Sign Out** and navigate back to the login page.
3. Choose **Userpass** as the authentication method.
4. Enter **Username**: user1 and **Password**: securepassword.
5. Click **Login**.
6. The user will now have access based on the assigned policy.

##### High Availability Configuration (HA)

For HA setup, modify the values.yaml file:

```yaml
server:
  ha:
    enabled: true
    replicas: 3
```

Apply changes

```shell
helm upgrade vault hashicorp/vault --values values.yaml
```

### Kafka Administration

[Kafka Administration](https://code.europa.eu/simpl/simpl-open/development/agents/common_components/-/blob/main/documents/user-manual/KAFKA_ADMINISTRATION.md?ref_type=heads)
