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
      - [Installation](#installation)
    - [NFS Server for provisioning RWX PVs](#nfs-server-for-provisioning-rwx-pvs)
      - [Purpose](#purpose)
      - [Installation](#installation-of-nfs-server)
      - [Usage](#usage)
    - [Certificates](#certificates)
      - [Introduction](#introduction)
      - [Integration in Kubernetes Cluster](#integration-in-kubernetes-cluster)
      - [Deployment](#deployment)
<!-- /TOC -->

## Skills requirements

- **Advanced Knowledge of Kubernetes and ArgoCD**

  *Advanced Kubernetes expertise is required*, including pods, services, deployments, namespaces, and cluster administration.
  Solid understanding of ArgoCD, including application synchronization and GitOps workflow management.
  Familiarity with advanced deployment patterns used in this project:
  - *Sync waves* and the *app of apps* pattern (ArgoCD)
  - *Operator-based deployments* for ELK, Kafka, and PostgreSQL

- **Previous Administration Experience**

  Hands-on experience with administering and troubleshooting Kubernetes clusters and managing ArgoCD configurations is highly recommended.

- **Advanced Understanding of TLS (Transport Layer Security)**

  *Advanced TLS knowledge is required*, including:
  - Certificate generation, management, and usage for secure communications
  - Securely setting up a certificate authority (CA) within *EJBCA*
  - Significant expertise in PKI concepts (CA hierarchy, certificate profiles, key protection)

- **Understanding of ELK Stack for Monitoring**

  *Advanced understanding of the ELK stack* (Elasticsearch, Logstash, Kibana) is required, including:

  - Logging and metrics collection, analysis, and monitoring
  - Operator-based deployments (e.g. ECK, Elastic Cloud on Kubernetes)
  - Interaction with Kafka (ingestion pipelines and data flows)
  - Platform performance tuning in the scope of logging and metrics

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
  - any public certificate issuer compatible with cert-manager.
- **Publicly routable domain**: A publicly routable domain is required for the deployment. This domain is used to:
  - create DNS records managed by [External DNS](#external-dns) (e.g. `*.{namespaceTag}.{domainSuffix}`)
  - issue TLS certificates via [cert-manager](#certificates) using publicly trusted CAs (e.g. Let's Encrypt)
  - define the `host` rules of all [nginx-ingress](#verify-ingress-nginx-installation) resources
  The domain must be publicly resolvable so that external clients can reach the deployed services.

## Tools requirements

### Recommended installation order

Install the prerequisite tools in the following order:

1. Git
2. Helm
3. Kubernetes Cluster
4. Load Balancer
5. Cluster Issuer
6. nginx-ingress
7. cert-manager
8. nfs-provisioner
9. Argo CD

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

| Tool               |     Version      |   Type    | Description                                                                                                                                                                                                                                                          | Official page                                                                                                                                                                            |
|--------------------|:----------------:|:---------:|----------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------|------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------|
| Git                | 2.47.x or higher | Optional  | Version control system for tracking and managing changes to agents                                                                                                                                                                                                   | [Official Git documentation](https://git-scm.com)                                                                                                                                        |
| Helm               | 3.14.x or higher | Optional  | Package Manager for Kubernetes                                                                                                                                                                                                                                       | [Official Helm documentation](https://helm.sh)                                                                                                                                           |
| Kubernetes Cluster | 1.33.x or newer  | Mandatory | Kubernetes cluster provided via OVH. Other versions may work; tested with 1.33.x.                                                                                                                                                                                    | [Official kubernetes documentation](https://kubernetes.io/docs/concepts/overview)                                                                                                        |
| Load Balancer      |Provider dependent| Mandatory | K8S Component that distributes incoming requests.                                                                                                                                                                                                                    | [Official kubernetes documentation](https://kubernetes.io/docs/tasks/access-application-cluster/create-external-load-balancer)                                                           |
| Argo CD            |  3.2.x or newer  | Mandatory | GitOps continuous delivery (App-of-Apps pattern). Image: `quay.io/argoproj/argocd:v3.2.1`                                                                                                                                                                            | [Official ArgoCD documentation](https://argo-cd.readthedocs.io/en/stable)                                                                                                                |
| nginx-ingress      | 1.13.x or newer  | Mandatory | ingress-nginx is used to control how external traffic gets into cluster and reaches applications and it integrates with OVH load balancers. Recommend setting up custom error page. Image: `registry.k8s.io/ingress-nginx/controller:v1.13.7`                        | [Official nginx documentation](https://kubernetes.github.io/ingress-nginx/deploy/#quick-start)                                                                                           |
| cert-manager       | 1.19.x or newer  | Mandatory | Tool that automates HTTPS certificates inside Kubernetes cluster. It keeps certificates renewed and it integrates directly with ingress-nginx. Image: `quay.io/jetstack/cert-manager-controller:v1.19.1`                                                             | [Official cert-manager documentation](https://cert-manager.io/docs)                                                                                                                      |
| nfs-provisioner    |  4.0.x or newer  | Mandatory | Backend for *Read/Write many* volumes. Other version *might* work but tests were performed using 4.0.x version. Image used: `registry.k8s.io/sig-storage/nfs-provisioner:v4.0.8`                                                                                     | [Official nfs-provisioner documentation](https://github.com/kubernetes-sigs/nfs-ganesha-server-and-external-provisioner/tree/HEAD/charts/nfs-server-provisioner#nfs-server-provisioner)  |
| external-dns       | 0.19.1 or newer  | Optional  | Used for automated DNS entry/subdomain creation and deletion via OVH API. This domain will be used to address all services and ingresses of the agent. Example pattern: `*.{namespaceTag}.{domainSuffix}`. Image: `registry.k8s.io/external-dns/external-dns:0.19.1` | [Official external-dns documentation](https://kubernetes-sigs.github.io/external-dns/latest)                                                                                             |

## Tools administration

[//]: # (  - Vault)

[//]: # (  - PostgreSQL DB)

[//]: # (  - Kafka)

[//]: # (  - Redis)

### External DNS

External DNS makes Kubernetes resources discoverable via public DNS server. it retrieves a list of resources (Services, Ingresses, etc.) from the Kubernetes API to determine a desired list of DNS records, and configures the DNS providers accordingly.

In a broader sense, External DNS allows you to control DNS records dynamically via Kubernetes resources in a DNS provider-agnostic way.

While we recommend strongly to use external-dns to manage your DNS entries using automation, one could achieve a manual DNS setup.

#### Installation

The official external-dns installation guide for OVH can be found at [upstream documentation](https://github.com/kubernetes-sigs/external-dns/blob/master/docs/tutorials/ovh.md).

1. Generate `consumer key`, `application key` and `application secret` as described in [OVH Documentation](https://help.ovhcloud.com/csm/en-gb-api-getting-started-ovhcloud-api?id=kb_article_view&sysparm_article=KB0042784#advanced-usage-pair-ovhcloud-apis-with-an-application_2)
   A new "OVH Application" has beel created with the name **"external-dns-new"**
   The keys for this application are stored in the DevOps Vault but can be also retrieved by an API call as described on the previous link

2. Create "external-dns" namespace in the K8s cluster

3. Create a secret in that namespace populated with the three OVH keys

```shell
kubectl -n external-dns create secret generic external-dns-ovh-keys --from-literal=ovh_consumer_key=<OVH_CONSUMER_KEY> --from-literal=ovh_application_key=<OVH_APPLICATION_KEY> --from-literal=ovh_application_secret=<OVH_APPLICATION_SECRET>
```

Install external-dns via Helm

```shell
helm repo add external-dns https://kubernetes-sigs.github.io/external-dns/

helm -n external-dns install external-dns external-dns/external-dns --version 1.22.0 --set provider=ovh --set ovh.secretName=external-dns-ovh-keys  --set txtOwnerId=<K8S CLUSTER NAME>
```

You can limit external-dns instance to maintain only certain domain or subdomain:

For domain:

```yaml
domainFilters:
  - <DOMAIN>
```

For subdomain:

```yaml
extraArgs:
  - --zone-name-filter=<SUBDOMAIN>
```

After the installation (if using the default values) the tool discovers all the ingresses and the services that are to be exposed,

Services of type LoadBalancer must be annotated with `external-dns.kubernetes.io/hostname: <HOSTNAME>`

The parameter **txtOwnerId** sets the ownership of the DNS records, so that more external-dns instance acting on the same DNS zone do not collide as each instance knows what its record are and tries to manage only those.

Two types of synchronization are supported:

1. **sync**: full sync
2. **upsert-only**: create and update records as needed, never remove records without replacement **(default)**

The tools are configured with the default (upsert-only) but can be easily modified via an Helm upgrade specifying (–set policy=sync) or directly editing the deployment.

#### Verify External-DNS Installation

Tested on helm chart version 1.23.0

##### Verify that the Secret exists without printing its contents

```bash
kubectl get secret ovh-credentials -n external-dns
```

Expected:

```text
NAME              TYPE     DATA   AGE
ovh-credentials   Opaque   3      ...
```

##### Verify ExternalDNS Helm release

```bash
helm list -n external-dns
```

Expected:

```text
NAME           NAMESPACE      REVISION   STATUS     CHART
external-dns   external-dns   1          deployed   external-dns-1.23.0
```

##### Verify ExternalDNS Pod

```bash
kubectl get pods -n external-dns
```

Expected:

```text
NAME                            READY   STATUS    RESTARTS   AGE
external-dns-xxxxxxxxxx-xxxxx   1/1     Running   0          ...
```

Hard check:

```bash
kubectl wait \
  -n external-dns \
  --for=condition=ready pod \
  --all \
  --timeout=180s
```

##### Verify ExternalDNS configuration

Inspect the running arguments:

```bash
kubectl get deployment external-dns \
  -n external-dns \
  -o jsonpath='{.spec.template.spec.containers[0].args}'
```

##### Verify that the expected configuration is present

```text
--provider=ovh
--source=ingress
--source=service
--domain-filter=example.com
--registry=txt
--txt-owner-id=...
```

The exact arguments depend on your values file.

##### Verify ExternalDNS logs

```bash
kubectl logs \
  -n external-dns \
  -l app.kubernetes.io/name=external-dns \
  --tail=200
```

Look for successful synchronization activity.

For more detailed troubleshooting, temporarily use:

```bash
kubectl logs \
  -n external-dns \
  -l app.kubernetes.io/name=external-dns \
  --tail=300
```

Successful logs should show that ExternalDNS can:

```text
connect to Kubernetes
discover Ingress/Service resources
discover the configured OVH DNS zone
read existing records
calculate changes
apply changes
```

The exact wording varies by ExternalDNS version.

##### ExternalDNS functional test

This is the important ExternalDNS verification.

Create an Ingress with an ExternalDNS hostname annotation.

Example:

```yaml
apiVersion: networking.k8s.io/v1
kind: Ingress
metadata:
  name: verification
  namespace: verification
  annotations:
    external-dns.alpha.kubernetes.io/hostname: app.example.com
spec:
  ingressClassName: nginx
  rules:
    - host: app.example.com
      http:
        paths:
          - path: /
            pathType: Prefix
            backend:
              service:
                name: hello
                port:
                  number: 80
```

Apply:

```bash
kubectl apply -f verification-ingress.yaml
```

Verify:

```bash
kubectl get ingress verification -n verification
```

Expected:

```text
NAME           CLASS   HOSTS             ADDRESS        PORTS
verification   nginx   app.example.com   <LB-IP/FQDN>  80
```

##### Verify ExternalDNS created the DNS record

Check the OVH DNS zone using your preferred DNS tool.

```bash
dig +short app.example.com
```

Expected:

```text
<INGRESS_EXTERNAL_IP>
```

For example:

```text
203.0.113.25
```

You can also use:

```bash
nslookup app.example.com
```

Expected:

```text
Name:    app.example.com
Address: 203.0.113.25
```

ExternalDNS's own documentation recommends checking that the provider record points to the LoadBalancer IP and then resolving the hostname with `dig`.

##### Verify ExternalDNS TXT ownership record

If the default TXT registry is being used:

```bash
dig TXT app.example.com
```

or inspect the DNS zone.

You should find a TXT record associated with ExternalDNS ownership.

The TXT registry is used by ExternalDNS to track ownership/metadata for managed records.

This is a useful additional check because it proves ExternalDNS is not merely running—it is actually managing the DNS zone.

##### Verify ExternalDNS from logs

After creating the Ingress:

```bash
kubectl logs \
  -n external-dns \
  -l app.kubernetes.io/name=external-dns \
  --since=5m
```

Look for activity mentioning:

```text
app.example.com
```

The ideal sequence is conceptually:

```text
source discovered app.example.com
    ↓
desired DNS endpoint calculated
    ↓
OVH provider change submitted
    ↓
record synchronized
```

The exact log messages depend on the ExternalDNS version and log level.

### NFS Server for provisioning RWX PVs

#### Purpose

By default, the K8s clusters offer the possibility to provision block storage (RWO) Persistent Volumes using the pre-defined storage classes based on CSI Cynder provisioner (the driver used by OpenStack on which OVH cloud is based).
The cloud provider offers a file sharing (NFS) service but is too expensive and probably overkill for the present needs.
To let developers create a RWX-capable PVC, we opted of another solution.
We installed an NFS server directly into the cluster, using  **nfs-ganesha-server-and-external-provisioner**.

#### Installation of nfs-server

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

#### Verify NFS-provisioner installation

Tested on helm chart version 4.0.18

##### Verify Helm

```bash
helm list -n nfs-server
```

Expected:

```text
NAME         NAMESPACE    STATUS     CHART
nfs-server   nfs-server   deployed   nfs-server-provisioner-...
```

##### Verify StatefulSet

```bash
kubectl get statefulset -n nfs-server
```

Expected:

```text
NAME         READY   AGE
nfs-server   1/1     ...
```

##### Verify Pod

```bash
kubectl get pods -n nfs-server -o wide
```

Expected:

```text
NAME           READY   STATUS    RESTARTS   AGE
nfs-server-0   1/1     Running   0          ...
```

Hard check:

```bash
kubectl wait \
  -n nfs-server \
  --for=condition=ready pod/nfs-server-0 \
  --timeout=180s
```

Expected:

```text
pod/nfs-server-0 condition met
```

##### Verify NFS Service

```bash
kubectl get svc -n nfs-server
```

Expected to contain a Service exposing NFS.

For example:

```text
NAME         TYPE        CLUSTER-IP     PORT(S)
nfs-server   ClusterIP   10.x.x.x       2049/TCP,...
```

The chart exposes NFS on port `2049` by default.

##### Check NFS logs

```bash
kubectl logs -n nfs-server nfs-server-0 --tail=200
```

Successful logs should show the NFS server/provisioner starting without fatal errors.

Check for errors:

```bash
kubectl logs -n nfs-server nfs-server-0 --tail=300 \
  | grep -Ei 'error|fatal|panic'
```

The absence of recurring fatal errors is more reliable than looking for one exact startup string because log messages vary between image versions.

##### Verify NFS dynamic provisioning

This is the **important NFS test**.

A Running NFS Pod does not prove that dynamic provisioning works.

First identify the StorageClass:

```bash
kubectl get storageclass
```

Expected to contain your NFS StorageClass.

For example:

```text
NAME        PROVISIONER                  RECLAIMPOLICY   VOLUMEBINDINGMODE
nfs-client  example.com/nfs              Delete          Immediate
```

Use your actual StorageClass name below.

Set a shell variable:

```bash
export NFS_STORAGE_CLASS=<your-nfs-storage-class>
```

##### Create a test PVC

```bash
kubectl apply -f - <<EOF
apiVersion: v1
kind: PersistentVolumeClaim
metadata:
  name: nfs-verification
  namespace: verification
spec:
  accessModes:
    - ReadWriteMany
  storageClassName: ${NFS_STORAGE_CLASS}
  resources:
    requests:
      storage: 100Mi
EOF
```

Verify:

```bash
kubectl get pvc nfs-verification -n verification
```

Expected:

```text
NAME                STATUS   VOLUME                                     CAPACITY   ACCESS MODES
nfs-verification    Bound    pvc-xxxxxxxx-xxxx-xxxx-xxxx-xxxxxxxxxxxx   100Mi      RWX
```

The critical value is:

```text
STATUS = Bound
```

If it remains:

```text
Pending
```

do not continue.

##### Verify PV

```bash
kubectl get pv
```

Expected:

```text
NAME                                       CAPACITY   ACCESS MODES   RECLAIM POLICY   STATUS   CLAIM
pvc-xxxxxxxx-xxxx-xxxx-xxxx-xxxxxxxxxxxx   100Mi      RWX            Delete           Bound    verification/nfs-verification
```

##### Verify the NFS provisioner reacted

```bash
kubectl logs \
  -n nfs-server \
  nfs-server-0 \
  --tail=200
```

You should see activity corresponding to the provisioning request.

Again, do not depend on one exact log line. The strongest proof is:

```text
PVC = Bound
PV  = Bound
Pod can mount PVC
Pod can write data
```

##### Verify NFS read/write functionality

Create a Pod that mounts the PVC:

```bash
kubectl apply -f - <<'EOF'
apiVersion: v1
kind: Pod
metadata:
  name: nfs-verification
  namespace: verification
spec:
  containers:
    - name: test
      image: busybox:1.36
      command:
        - sh
        - -c
        - |
          echo "NFS verification $(date)" > /mnt/test.txt
          cat /mnt/test.txt
          sleep 3600
      volumeMounts:
        - name: nfs
          mountPath: /mnt
  volumes:
    - name: nfs
      persistentVolumeClaim:
        claimName: nfs-verification
EOF
```

Verify:

```bash
kubectl get pod nfs-verification -n verification
```

Expected:

```text
NAME                READY   STATUS    RESTARTS   AGE
nfs-verification    1/1     Running   0          ...
```

Read the file:

```bash
kubectl exec -n verification nfs-verification -- cat /mnt/test.txt
```

Expected:

```text
NFS verification Thu Oct ...
```

This proves:

```text
PVC
 ↓
PV
 ↓
NFS provisioner
 ↓
NFS server
 ↓
Pod
 ↓
read/write
```

The upstream NFS project itself recommends testing the provisioner through a PVC/Pod and verifying that storage is actually provisioned.

### Certificates

#### Introduction

The below section explores the integration of three essential components in a Kubernetes (k8s) cluster: Let's Encrypt, NGINX, and Cert-Manager. These tools contribute significantly to the security and functionality of your exposed applications by providing secure, automated, and scalable TLS/SSL certificates.

Self-signed CAs are currently supported by the monitoring service only for communication between applications within the cluster, for the following reasons:

- Some are using global container CA bundle in /etc/ssl/pki but we have multiple images that behave differently in this regard
- Some are using CACERT from within the JDK/JRE used, they have to be identified and managed to inject and trust the custom CA

#### Onboarding trust chain

The **onboarding** trust chain is two levels:

```text
leaf (issued per agent)  →  OnBoardingCA (intermediate)  →  SimplCA (root)
```

Which CAs belong where:

- **SimplCA** is the trust anchor (root). It must be present in the **trust store** of every relying party that validates issued certificates.
- **OnBoardingCA** is the intermediate that signs the onboarding leaf certificates and is distributed to clients (via the chain / the AIA URL).
- The **deployment issues** the leaf certificates (and manages OnBoardingCA) — operators do not issue these by hand.

This onboarding PKI is **distinct** from the **ingress / application TLS** handled by Let's Encrypt + cert-manager described below, which is a separate, publicly-trusted certificate system.

> **Prerequisite:** the **init containers of gateway/proxy components block until their certificate is issued**. Certificate readiness is therefore a hard prerequisite for those pods to start. A gateway/proxy pod stuck in an initContainer is usually a missing/unready certificate (see the agent deployment / troubleshooting guidance).

#### Cluster Issuer

Issuers, and ClusterIssuers, are Kubernetes resources that represent certificate authorities (CAs) that are able to generate signed certificates by honoring certificate signing requests. All cert-manager certificates require a referenced issuer that is in a ready condition to attempt to honor the request. In relation with cert-manger it's a configuration that tells cert-manager which CA to use and how to prove domain ownership. Cluster issuer should be installed as the first prerequisite before Let's Encrypt, Nginx and Cert-manager is deployed.

#### Let's Encrypt

Let's Encrypt is a free, automated, and open Certificate Authority (CA) that aims to create a more secure and privacy-respecting web by encouraging the adoption of HTTPS. Let's Encrypt provides X.509 certificates for TLS encryption via an automated domain validation process.

**Benefits:**

1. Free certificates for all domains.
2. Automated domain validation process, requiring minimal manual intervention.
3. Support for the secure protocols TLS 1.2 and TLS 1.3.
4. Encourages a more secure web by promoting the use of HTTPS.

##### NGINX

NGINX is a popular open-source web server and reverse proxy that can also function as a load balancer, HTTP cache, and media server. In this context, it serves as an ingress controller for our k8s cluster, handling incoming traffic to our applications.

**Benefits:**

1. High performance, scalable, and efficient.
2. Load-balancing capabilities help distribute traffic evenly among application instances.
3. Can act as a reverse proxy, enabling additional functionality like SSL termination and caching.
4. Flexible configuration options to meet various use cases.

#### Cert-Manager

Cert-Manager is an open-source project that automates the management of TLS certificates for Kubernetes applications using Let's Encrypt as its Certificate Authority. It works seamlessly with Ingress resources, ensuring your applications are always protected by valid and up-to-date certificates.

**Benefits:**

1. Automated certificate issuance, renewal, and revocation.
2. Integrates with Kubernetes Ingress resources for easy deployment.
3. Supports various certificate validation modes (e.g., DNS-01, TLS-SNI-01).
4. Provides a custom ResourceDefinition (CRD) for CertificateRequest objects.
5. Extensible via its CustomResourceDefinition and webhook interface.

#### Integration in Kubernetes Cluster

To take advantage of these tools together, follow these high-level steps:

1. Install Cluster issuer in k8s cluster
2. Install and configure Cert-Manager in your k8s cluster (either through Helm or manually).
3. Create a CertificateRequest object in the k8s cluster to request a certificate for your Ingress resource.
4. Configure your Ingress resources to use annotations provided by Cert-Manager to reference the appropriate CertificateRequest.
5. Ensure that your ingress controller (e.g., NGINX) is configured to handle TLS traffic and trust Let's Encrypt issued certificates.
6. Observe as Cert-Manager automatically handles the issuance, renewal, and revocation of your TLS certificates based on the configured policies.

#### Deployment

Deployment of mentioned tools as [NGINX](https://artifacthub.io/packages/helm/ingress-nginx/ingress-nginx) and [cert-manager](https://artifacthub.io/packages/helm/cert-manager/cert-manager) can be configured via helm chart.

After deplyoment of ingress-nginx server check if external ip via load balancer is provided:

```shell
kubectl get svc ingress-nginx-controller -n ingress-nginx -o jsonpath='{.status.loadBalancer.ingress[0].ip}'
```

If there is no external ip provided than double check the helm ingress-nginx configuration and load balancer provisioning.

##### Let's encrypt http and dns-01 solver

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
      name: acme-production-issuer-http01-account-key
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
      name: acme-production-issuer-http01-account-key
    server: https://acme-staging-v02.api.letsencrypt.org/directory
    solvers:
    - http01:
        ingress:
          class: nginx
```

The majority of Let’s Encrypt certificates are issued using HTTP validation, which allows for the easy installation of certificates on a single server. However, HTTP validation is not always suitable for issuing certificates for use on load-balanced websites, nor can it be used to issue wildcard certificates. In that casde dns solver has to be deployed.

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
      name: example-prod-dns # Your secret with OVH keys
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
      name: example-prod-dns # Your secret with OVH keys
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
    resourceNames: ["example-ovh-credentials"] # Name of the secret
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

##### Currently deployed cluster issuers in SIMPL OVH clusters

These issuers are currently available to use:

| ClusterIssuer | Recommended use | Explanation |
|---|---|---|
| `dev-actalis-http` | **Primary issuer for Ingresses and services (Actalis)** | Recommended as the default ClusterIssuer for issuing certificates for standard hostnames across Ingresses and services. Uses HTTP-01 validation, which requires the relevant hostname to be publicly reachable for challenge validation. |
| `dev-prod-dns` | **Production wildcard certificates (Let's Encrypt)** | Use DNS-01 validation to issue wildcard certificates (e.g., `*.example.com`) for production. DNS-01 supports wildcard certificates and does not require the application endpoint to be publicly reachable for HTTP-01 validation. |
| `dev-staging-dns` | **Testing with DNS-01 (Let's Encrypt)** | Use for testing certificate issuance and DNS validation in non-production environments. Certificates from a staging CA are generally not trusted by browsers and should not be used for public HTTPS. |
| `dev-staging-http` | **Testing with HTTP-01 (Let's Encrypt)** | Use for testing certificate issuance and HTTP-01 challenge configuration in non-production environments. Certificates from a staging CA are generally not trusted by browsers and should not be used for public HTTPS. |

#### Verify Ingress-nginx installation

Tested on helm chart version 4.15.1

##### Verify Helm release

```bash
helm list -n ingress-nginx
```

Expected:

```text
NAME            NAMESPACE       REVISION   STATUS     CHART
ingress-nginx   ingress-nginx   1          deployed   ingress-nginx-4.15.1
```

##### Verify Pods

```bash
kubectl get pods -n ingress-nginx -o wide
```

Expected:

```text
NAME                                        READY   STATUS    RESTARTS   AGE
ingress-nginx-controller-xxxxxxxxxx-xxxxx   1/1     Running   0          1m
```

The important fields are:

```text
READY    1/1
STATUS   Running
```

A convenient hard check is:

```bash
kubectl wait \
  --namespace ingress-nginx \
  --for=condition=ready pod \
  --selector=app.kubernetes.io/component=controller \
  --timeout=180s
```

Successful output:

```text
pod/ingress-nginx-controller-xxxxxxxxxx-xxxxx condition met
```

The official ingress-nginx documentation uses this readiness check.

##### Verify the Service

```bash
kubectl get svc -n ingress-nginx
```

Expected:

```text
NAME                       TYPE           CLUSTER-IP     EXTERNAL-IP       PORT(S)
ingress-nginx-controller   LoadBalancer   10.x.x.x      <PUBLIC-IP/FQDN>  80:xxxxx/TCP,443:xxxxx/TCP
```

The important field is:

```text
EXTERNAL-IP
```

It must eventually contain the OVH Load Balancer IP address or hostname.

If it says:

```text
<pending>
```

the OVH LoadBalancer has not been provisioned yet.

The ingress-nginx documentation explicitly recommends checking this field; on a real LoadBalancer-capable cluster, the EXTERNAL-IP should eventually be populated.

On OVHcloud MKS, a Kubernetes `Service` with `type: LoadBalancer` causes the corresponding OVHcloud load balancer infrastructure to be created.

Wait for it with:

```bash
kubectl get svc ingress-nginx-controller \
  -n ingress-nginx \
  -w
```

Press `Ctrl+C` after the external address appears.

##### Verify NGINX controller logs

```bash
kubectl logs \
  -n ingress-nginx \
  -l app.kubernetes.io/component=controller \
  --tail=100
```

Successful startup logs should contain messages indicating that NGINX has started and the controller is processing configuration.

The exact log lines can change between controller releases, so the verification criterion should be:

```text
No CrashLoopBackOff
No fatal startup error
No repeated configuration/reload failures
Controller remains Running
```

Check for obvious failures:

```bash
kubectl logs \
  -n ingress-nginx \
  -l app.kubernetes.io/component=controller \
  --tail=200 | grep -Ei 'error|fatal|panic'
```

An empty result is preferable.

##### Verify NGINX version

```bash
POD_NAME=$(kubectl get pods \
  -n ingress-nginx \
  -l app.kubernetes.io/name=ingress-nginx \
  -l app.kubernetes.io/component=controller \
  -o jsonpath='{.items[0].metadata.name}')

kubectl exec "$POD_NAME" \
  -n ingress-nginx \
  -- /nginx-ingress-controller --version
```

Expected:

```text
NGINX Ingress controller
...
Version: v1.15.1
```

The official documentation provides the same type of version check.

##### NGINX functional test

Before involving ExternalDNS or cert-manager, prove that NGINX can route traffic.

Create a temporary application:

```bash
kubectl create namespace verification
kubectl create deployment hello \
  --image=nginx \
  -n verification

kubectl expose deployment hello \
  --port=80 \
  --target-port=80 \
  -n verification
```

Verify:

```bash
kubectl get pods -n verification
kubectl get svc -n verification
```

Expected:

```text
hello-xxxxxxxxxx-xxxxx   1/1   Running
```

Create an Ingress:

```bash
kubectl create ingress hello \
  --class=nginx \
  --rule="hello.example.com/*=hello:80" \
  -n verification
```

Verify:

```bash
kubectl get ingress -n verification
```

Expected:

```text
NAME     CLASS   HOSTS               ADDRESS        PORTS
hello    nginx   hello.example.com   <LB ADDRESS>  80
```

At this point DNS may not resolve yet.

For a local functional test, port-forward the ingress controller:

```bash
kubectl port-forward \
  -n ingress-nginx \
  svc/ingress-nginx-controller \
  8080:80
```

In another terminal:

```bash
curl -H 'Host: hello.example.com' http://127.0.0.1:8080
```

Expected:

```text
<!DOCTYPE html>
<html>
...
```

The ingress-nginx documentation uses a similar `curl`-based verification to demonstrate that traffic reaches the controller.

##### NGINX success criteria

At this point:

```text
Pod                Running
Service            LoadBalancer
EXTERNAL-IP        assigned
Ingress            created
HTTP request       reaches nginx application
```

Only then continue to ExternalDNS/cert-manager integration.

#### Verify cert-manager installation

Tested on helm chart version 1.21.2

##### Verify cert-manager CRDs

```bash
kubectl get crd | grep cert-manager.io
```

Expected resources include:

```text
certificaterequests.cert-manager.io
certificates.cert-manager.io
challenges.acme.cert-manager.io
clusterissuers.cert-manager.io
issuers.cert-manager.io
orders.acme.cert-manager.io
```

Exact CRD names can vary with future releases, but the important resources should exist.

##### Verify cert-manager Pods

```bash
kubectl get pods -n cert-manager
```

Expected:

```text
NAME                                       READY   STATUS    RESTARTS   AGE
cert-manager-xxxxxxxxxx-xxxxx              1/1     Running   0          ...
cert-manager-cainjector-xxxxxxxxxx-xxxxx   1/1     Running   0          ...
cert-manager-webhook-xxxxxxxxxx-xxxxx      1/1     Running   0          ...
```

Hard check:

```bash
kubectl wait \
  -n cert-manager \
  --for=condition=ready pod \
  --all \
  --timeout=180s
```

Expected:

```text
pod/cert-manager-... condition met
pod/cert-manager-cainjector-... condition met
pod/cert-manager-webhook-... condition met
```

##### Verify cert-manager logs

Controller:

```bash
kubectl logs \
  -n cert-manager \
  -l app.kubernetes.io/component=controller \
  --tail=100
```

Webhook:

```bash
kubectl logs \
  -n cert-manager \
  -l app.kubernetes.io/component=webhook \
  --tail=100
```

CA injector:

```bash
kubectl logs \
  -n cert-manager \
  -l app.kubernetes.io/component=cainjector \
  --tail=100
```

Look for:

```text
ERROR
FATAL
panic
connection refused
```

There should not be continuous errors.

##### Verify cert-manager API/webhook functionality

If `cmctl` is installed:

```bash
cmctl check api
```

Successful output should indicate that the cert-manager API is ready.

If `cmctl` is not installed, Kubernetes-level verification can still be performed:

```bash
kubectl get pods -n cert-manager
kubectl get validatingwebhookconfiguration | grep cert-manager
kubectl get mutatingwebhookconfiguration | grep cert-manager
```

The cert-manager webhook must be Running and reachable before Certificate/Issuer processing can work.

##### Let's Encrypt ClusterIssuer

A `ClusterIssuer` is cluster-scoped and can be referenced by Ingress resources in different namespaces. cert-manager requires the referenced issuer to be in a Ready condition before it can issue certificates. Be aware that for Let's encrypt publicly routable domain is required.

For HTTP-01, NGINX must already be working and the hostname must resolve to the ingress controller's external address.

##### Recommended: use Let's Encrypt staging first

During installation/testing, use the Let's Encrypt staging endpoint first.

This prevents accidental production rate-limit consumption.

Example:

```yaml
apiVersion: cert-manager.io/v1
kind: ClusterIssuer
metadata:
  name: letsencrypt-staging
spec:
  acme:
    email: <YOUR_EMAIL>
    server: https://acme-staging-v02.api.letsencrypt.org/directory
    privateKeySecretRef:
      name: letsencrypt-staging-account-key
    solvers:
      - http01:
          ingress:
            ingressClassName: nginx
```

Apply:

```bash
kubectl apply -f clusterissuer-staging.yaml
```

##### Verify ClusterIssuer

```bash
kubectl get clusterissuer
```

Expected:

```text
NAME                  READY   AGE
letsencrypt-staging   True    ...
```

This is the important check:

```text
READY = True
```

Detailed verification:

```bash
kubectl describe clusterissuer letsencrypt-staging
```

Look for:

```text
Status:
  Acme:
    Last Registered Email: ...
  Conditions:
    Status: True
    Type: Ready
```

A failed issuer will normally show a reason/message explaining the problem.

##### Verify ClusterIssuer events

```bash
kubectl get events \
  --all-namespaces \
  --sort-by='.lastTimestamp' \
  | grep -i letsencrypt
```

or:

```bash
kubectl describe clusterissuer letsencrypt-staging
```

Look for errors such as:

```text
Failed
Error
ACME
connection refused
DNS
HTTP-01
```

##### Let's Encrypt production ClusterIssuer

Once staging works, create the production issuer:

```yaml
apiVersion: cert-manager.io/v1
kind: ClusterIssuer
metadata:
  name: letsencrypt-prod
spec:
  acme:
    email: <YOUR_EMAIL>
    server: https://acme-v02.api.letsencrypt.org/directory
    privateKeySecretRef:
      name: letsencrypt-prod-account-key
    solvers:
      - http01:
          ingress:
            ingressClassName: nginx
```

Apply:

```bash
kubectl apply -f clusterissuer-prod.yaml
```

Verify:

```bash
kubectl get clusterissuer letsencrypt-prod
```

Expected:

```text
NAME             READY   AGE
letsencrypt-prod True    ...
```

#### Cert-manager End-to-end test

Modify the Ingress to request a certificate:

```yaml
apiVersion: networking.k8s.io/v1
kind: Ingress
metadata:
  name: verification
  namespace: verification
  annotations:
    external-dns.alpha.kubernetes.io/hostname: app.example.com
    cert-manager.io/cluster-issuer: letsencrypt-staging
spec:
  ingressClassName: nginx
  tls:
    - hosts:
        - app.example.com
      secretName: verification-tls
  rules:
    - host: app.example.com
      http:
        paths:
          - path: /
            pathType: Prefix
            backend:
              service:
                name: hello
                port:
                  number: 80
```

cert-manager supports the `cert-manager.io/cluster-issuer` annotation for a `ClusterIssuer`, and the TLS secret is populated with the resulting certificate.

Apply:

```bash
kubectl apply -f verification-ingress.yaml
```

##### Verify Certificate resource

```bash
kubectl get certificate -n verification
```

Expected:

```text
NAME              READY   SECRET             AGE
verification-tls  True    verification-tls   ...
```

The most important field:

```text
READY = True
```

##### Verify Certificate details

```bash
kubectl describe certificate verification-tls -n verification
```

Look for:

```text
Status:
  Conditions:
    Type:    Ready
    Status:  True
```

Also check:

```bash
kubectl get certificate verification-tls \
  -n verification \
  -o jsonpath='{.status.notAfter}'
```

This should return a certificate expiry timestamp.

##### Verify ACME Order

During issuance:

```bash
kubectl get orders -n verification
```

Expected after successful processing:

```text
NAME                       STATE     AGE
verification-tls-xxxxx     valid     ...
```

The exact name is generated by cert-manager.

If the order is stuck, inspect:

```bash
kubectl describe order <ORDER_NAME> -n verification
```

##### Verify ACME Challenge

```bash
kubectl get challenges -n verification
```

A successful challenge should eventually show:

```text
STATE = valid
```

Inspect it:

```bash
kubectl describe challenge <CHALLENGE_NAME> -n verification
```

For HTTP-01, verify that the temporary challenge Ingress/Pod can be reached externally.

##### Verify cert-manager logs during issuance

```bash
kubectl logs \
  -n cert-manager \
  -l app.kubernetes.io/component=controller \
  --since=10m
```

Search for the hostname:

```bash
kubectl logs \
  -n cert-manager \
  -l app.kubernetes.io/component=controller \
  --since=10m \
  | grep app.example.com
```

Successful processing should not contain a persistent failure for the Certificate/Order/Challenge.

##### Verify the TLS Secret

```bash
kubectl get secret verification-tls -n verification
```

Expected:

```text
NAME              TYPE                DATA   AGE
verification-tls  kubernetes.io/tls   2      ...
```

Verify the expected keys without displaying their contents:

```bash
kubectl get secret verification-tls \
  -n verification \
  -o jsonpath='{.type}{"\n"}'
```

Expected:

```text
kubernetes.io/tls
```

Verify that the keys exist:

```bash
kubectl get secret verification-tls \
  -n verification \
  -o jsonpath='{.data.tls\.crt}' | wc -c
```

and:

```bash
kubectl get secret verification-tls \
  -n verification \
  -o jsonpath='{.data.tls\.key}' | wc -c
```

Both should return a non-zero number.

##### Final HTTPS verification

Now test the complete stack:

```bash
curl -v https://app.example.com/
```

Successful output should include something similar to:

```text
* Connected to app.example.com
* SSL connection using TLSv1.3
* Server certificate:
*  subject: ...
*  issuer: ...
< HTTP/2 200
```

The response body should contain the NGINX welcome page or your application's response.

You can inspect only the certificate:

```bash
openssl s_client \
  -connect app.example.com:443 \
  -servername app.example.com \
  </dev/null 2>/dev/null \
  | openssl x509 -noout -issuer -subject -dates
```

Expected:

```text
issuer=...
subject=CN = app.example.com
notBefore=...
notAfter=...
```

#### Recommended verification matrix

| Component        | Installation check             | Functional check                 | Strongest proof                    |
| ---------------- | ------------------------------ | -------------------------------- | ---------------------------------- |
| NGINX Ingress    | Pod `Running`                  | `curl` through Ingress           | HTTP request reaches application   |
| OVH LoadBalancer | Service `EXTERNAL-IP` assigned | Connect to IP/hostname           | HTTP traffic reaches NGINX         |
| NFS              | Pod `Running`                  | PVC becomes `Bound`              | Pod can read/write mounted PVC     |
| cert-manager     | Pods `Running`                 | Certificate becomes `Ready=True` | Valid TLS certificate in Secret    |
| ClusterIssuer    | `READY=True`                   | ACME Order/Challenge succeeds    | Let's Encrypt certificate issued   |
| ExternalDNS      | Pod `Running`                  | DNS record appears               | `dig` returns LoadBalancer IP      |
| Complete stack   | All Pods healthy               | HTTPS request                    | DNS → LB → NGINX → app + valid TLS |

#### Conclusion

The integration of Let's Encrypt, NGINX, and Cert-Manager in a Kubernetes cluster provides a powerful and secure solution for managing TLS certificates at scale.
By automating the certificate lifecycle, you can ensure that your applications are always protected by valid and up-to-date certificates while minimizing manual intervention and costs.
