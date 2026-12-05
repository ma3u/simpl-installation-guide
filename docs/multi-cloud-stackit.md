# Multi-cloud: Simpl-Open on STACKIT (German sovereign cloud)

> **Status: executed on 5 Dec 2026, see [stackit/README.md](stackit/README.md)** (53 minutes from an empty project to onboarded participants, all tests green). The plan below was written before.
>
> **Original plan.** The same agent manifests already run unchanged on a local kind cluster ([single-path guide](single-path-guide.md)) and on OVH (official guide). This plan maps every prerequisite to a STACKIT managed service, to show that Simpl-Open is portable to a second, sovereign European cloud.

| | |
|---|---|
| **Goal** | Run a complete Simpl-Open data space (Common Components, Governance Authority, Data Provider, Consumer) on STACKIT for 1–2 days, in parallel with the organisers' OVH environment. |
| **Account** | Any STACKIT project in region **EU01 (Germany South)**. |
| **Cost** | About **€1.55/h**: roughly **€37 for 24 h** or **€75 for 48 h** (details in section 5). |
| **Why it's worth it** | It tests the guide's claim to be "vanilla Kubernetes" on a second, sovereign cloud (findings M9–M12 of the review), and gives you a fallback environment if the OVH one is crowded. |
| **Sources** | STACKIT docs and price list v1.0.45 (Nov 2026), researched 30 Nov 2026. Items marked ⚠️ couldn't be verified and need checking in the portal. |

---

## 1. Target architecture

Everything runs on one **SKE** cluster with **amd64** nodes. That matters because the Simpl images are amd64-only, so ARM machines won't work. Public traffic comes in through the STACKIT Network Load Balancers that SKE creates automatically. Names live in a free `*.runs.onstackit.cloud` zone and are managed by the **SKE DNS extension**. Certificates come from **Let's Encrypt**, so unlike the local install, no custom CA workarounds are needed.

```
Internet ──► STACKIT NLB (public IP) ──► ingress-nginx ──► Simpl UIs / APIs   (*.<ns>.simplhack.runs.onstackit.cloud)
         ├─► STACKIT NLB ──► tier2-gateway (authority)   tls.authority.authority.<zone>
         ├─► STACKIT NLB ──► tier2-gateway (provider)    tls.participant.provider.<zone>
         └─► STACKIT NLB ──► tier2-gateway (consumer)    tls.participant.consumer.<zone>

SKE cluster "simpl" (K8s 1.35, 3 × g2i.8 Flatcar)
  argocd · cert-manager · ingress-nginx · nfs-provisioner · kube-state-metrics
  common (OpenBao, Kafka/Strimzi, Postgres/Zalando, Mailpit, [ELK])
  authority · provider · consumer
        │                                   │
        └── STACKIT Object Storage (S3) ◄───┘   buckets for EDC + Dagster
SKE DNS extension (managed external-dns) ──► STACKIT DNS zone simplhack.runs.onstackit.cloud
```

## 2. Simpl components mapped to STACKIT managed services

| Simpl needs | STACKIT managed service | Decision for the hackathon | Why |
|---|---|---|---|
| Kubernetes ≥ 1.33 | **SKE**: versions 1.35 / 1.36 / 1.37 | ✅ **Use SKE 1.35** | Closest to the version Simpl was tested on (1.33). Supported until 10 Feb 2027. |
| Worker nodes, ~24 vCPU / 96 GB | SKE node pool **g2i.8** (8 vCPU / 32 GB, Intel) × 3, Flatcar | ✅ Use | amd64, matching the Simpl images. Flatcar avoids the forced Ubuntu 22.04 migration **on 9 Dec**. |
| LoadBalancer IPs (ingress + 3 tier2 gateways) | **Network Load Balancer**, created automatically for each `type: LoadBalancer` Service | ✅ Use | Nothing to configure. ⚠️ Check the project quota for 4 LBs and IPs. |
| Ingress controller `nginx` | No managed ingress. The ALB Ingress is a private preview. | 🔧 **Install ingress-nginx** | The Simpl charts hard-code `ingressClassName: nginx`. |
| external-dns | **SKE DNS extension**, managed external-dns that reads Ingress and Service hosts | ✅ Use | Replaces the OVH-specific external-dns setup in the guide. |
| Public domain | **STACKIT DNS** with a free subdomain, e.g. `simplhack.runs.onstackit.cloud` | ✅ Use | No domain purchase needed. ⚠️ Check Let's Encrypt rate limits (section 6, risk R3). |
| TLS certificates (publicly trusted) | No managed cert-manager | 🔧 **cert-manager + Let's Encrypt HTTP-01** (fallback: DNS-01 with `stackit-cert-manager-webhook`) | Real certificates, so none of the local-CA workarounds needed. |
| RWO volumes (~60 GB) | SKE default StorageClass `premium-perf1-stackit` (Cinder CSI) | ✅ Use | Limit of 24 volumes per node, fine with 3 nodes. |
| RWX volumes (2 GB, class `nfs`) | **STACKIT File Storage (SFS)** + `csi-driver-nfs` | 🔧 For the hackathon: **in-cluster nfs-server-provisioner**, as in the guide. SFS for production. | SFS needs SNA routing, a resource pool and an export policy. That's too much setup for one day. |
| S3 storage (EDC, Dagster) | **STACKIT Object Storage**, `https://object.storage.eu01.onstackit.cloud` | ✅ **Use managed** | Cheap, no in-cluster MinIO needed. Create the buckets plus one access key. |
| Secrets (OpenBao + vault-secrets-webhook) | **Secrets Manager**: Vault KV2 API, but only userpass/AppRole auth, **no Kubernetes auth** | ❌ Keep **OpenBao in-cluster** | The webhook needs the Kubernetes auth method. |
| Kafka | **No managed Kafka** ("Intake" only feeds Dremio) | ❌ Keep **Strimzi in-cluster** | — |
| PostgreSQL | **PostgreSQL Flex** (PG ≥ 16) | ❌ Keep **Zalando in-cluster** (Flex is optional later) | The charts create their databases through the operator. Switching needs chart changes. |
| Redis (IAA) | **Key Value Store** (Valkey, Redis-compatible) | ❌ Keep in-cluster for now | Comes from the IAA chart (Bitnami). A candidate for later, to drop the Bitnami dependency. |
| Logging / monitoring (ECK: Elasticsearch, Kibana, Logstash, Beats) | **OpenSearch**, **LogMe**, **Observability** (Grafana, Prometheus, Loki) | ❌ Keep **ECK** in-cluster, or disable it (`monitoring.enabled: false`) | Not ECK-compatible. Observability is a good production option for metrics and logs. |
| SMTP (notifications) | **MailOut** (beta, outbound SMTP, needs a verified domain) | 🔧 **Mailpit** (built into Simpl) for the hackathon | MailOut needs SPF/DKIM on a real domain. |
| Git server (Provider infrastructure) | **STACKIT Git** (Forgejo) | ❌ Keep **Gitea in-cluster** | Not documented as compatible with the Gitea API. |
| Container images | **Container Registry** (beta, free) | ⏳ Optional | A mirror for Simpl and Bitnami-legacy images. ⚠️ Whether it supports proxy-cache isn't verified. |
| Argo CD | — | 🔧 Install with Helm | — |
| ICMS (`OVH_PROJECT_ID`) | — | ⚠️ Set a dummy value or disable `infrastructure_consumption_monitoring_service` | This service is OVH-specific (review D51). |
| Infrastructure provisioning (Crossplane, `dataprovider_infrastructure`) | — | ⏸️ Leave disabled (the default) | It targets OVH. |

**Result:** 8 Simpl needs are met by STACKIT managed services: SKE, NLB, DNS plus the DNS extension, the free subdomain, block storage, Object Storage, and optionally File Storage and the registry. 6 stay in the cluster because STACKIT has no compatible managed offering: OpenBao, Kafka, Postgres operator, ECK, Gitea, and Redis/Keycloak. These are good inputs for the "sovereign portability" discussion.

## 3. Preparation (by 8 Dec, about 2 hours)

1. **Get a STACKIT project** with a budget of about €40–75 for the event.
2. **Install the STACKIT CLI** and log in:
   ```bash
   brew tap stackitcloud/tap && brew install --cask stackitcloud/tap/stackit
   ```
   ```bash
   stackit auth login
   ```
3. **Check quotas** in the portal (Project → Quotas): 4 Network LBs, 4 public IPs, 3 × g2i.8, about 15 volumes.
4. **Create the DNS zone** with a free subdomain: Portal → DNS → Create zone → "Use free STACKIT subdomain" → `simplhack` + `runs.onstackit.cloud`.
5. **Create Object Storage:** buckets `simpl-provider-edc`, `simpl-consumer-edc` and `dagster-workflow-bucket`, plus one credentials group with an access key and secret.
6. **Create the SKE cluster.** The quickest route is Terraform, kept in `stackit/main.tf`:
   ```hcl
   resource "stackit_ske_cluster" "simpl" {
     project_id             = var.project_id
     name                   = "simpl"
     kubernetes_version_min = "1.35"
     node_pools = [{
       name = "np1", machine_type = "g2i.8", os_name = "flatcar",
       minimum = 3, maximum = 3, availability_zones = ["eu01-3"],   # ⚠️ check zone names
       volume_type = "storage_premium_perf1", volume_size = 50
     }]
     extensions  = { dns = { enabled = true, zones = ["simplhack.runs.onstackit.cloud"] } }
     maintenance = {
       enable_kubernetes_version_updates    = false
       enable_machine_image_version_updates = false
       start = "01:00:00Z", end = "02:00:00Z"       # never during the event
     }
   }
   ```
   Alternatively, use the CLI: `stackit ske enable`, then `stackit ske cluster generate-payload`, then `stackit ske cluster create simpl --payload @payload.json`.
7. **Get the kubeconfig:**
   ```bash
   stackit ske kubeconfig create simpl --project-id <PROJECT_ID> --login
   ```
8. **Install the prerequisites.** These are the same steps as the local install, minus the local-CA workarounds:
   - ingress-nginx (service `type: LoadBalancer`; SKE creates the NLB, and external-dns publishes the hosts)
   - cert-manager + ClusterIssuer `letsencrypt` (HTTP-01, `ingressClassName: nginx`), plus a self-signed ClusterIssuer `selfsigned` for Simpl's `internalIssuer`
   - nfs-server-provisioner on `premium-perf1-stackit` (StorageClass `nfs`)
   - kube-state-metrics, Argo CD
9. **Smoke-test DNS and TLS:** deploy one test Ingress at `hello.test.simplhack.runs.onstackit.cloud` and wait until `curl -I https://…` shows a valid Let's Encrypt certificate.
10. **Hibernate the cluster overnight** (Portal → SKE → Hibernate) to save the node cost. Only the control plane (€0.10/h) keeps billing.

## 4. On the day (9 Dec)

| Time | Step | Done when |
|---|---|---|
| 08:30 | Wake the cluster up. Check nodes, ingress and certificates. | `kubectl get nodes` shows 3 Ready nodes |
| 10:15 | **Common Components**, using the Argo CD manifest from the single-path guide with `domainSuffix: simplhack.runs.onstackit.cloud`, `issuer: letsencrypt`, `internalIssuer: selfsigned`, `kafka.ha/pg_cluster.ha/openbao.ha: false`, and `monitoring.enabled: false` or `true` | All `common-*` apps are Healthy and OpenBao is reachable at `https://secrets.common.<zone>` |
| 11:00 | **Governance Authority** + initialisation (automatic init if allowed) | `tier2-gateway` has a public IP and the echo page works |
| 13:30 | **Data Provider** + **Consumer**, with S3 values from STACKIT Object Storage | Pods Running |
| 14:30 | **Onboarding** of Provider and Consumer | Echo page shows the right participant |
| 16:00 | Note the differences from OVH for the GitLab feedback | Findings list |
| 18:00 | **Tear down** (section 7) | No running resources left |

## 5. Cost estimate (price list v1.0.45, net)

| Item | Quantity | €/h |
|---|---|---|
| SKE cluster management | 1 | 0.100 |
| g2i.8 node (8 vCPU / 32 GB) | 3 | 1.228 |
| Node disks, 50 GB perf1 | 3 | 0.044 |
| PVC volumes, ~10 × perf1, 60 GB total | 10 | 0.107 |
| Network LB (p10) + public IP | 4 | 0.069 |
| DNS zone | 1 | 0.003 |
| Object Storage, ~5 GB | — | ~0 |
| **Total** | | **≈ €1.55/h, so ~€37 for 24 h and ~€75 for 48 h** |

Hibernating overnight cuts that to about €0.25/h. Traffic and egress prices weren't found and are probably negligible.

## 6. Risks

| # | Risk | Mitigation |
|---|---|---|
| R1 | **Simpl images are amd64-only.** | Use g2i/g2a (x86) node types. No ARM. |
| R2 | **Ubuntu 22.04 node images expire on 9 Dec 2026**, with forced updates that day. | Use Flatcar, disable auto-updates, and keep the maintenance window at night. |
| R3 | **Let's Encrypt rate limits.** Simpl creates about 30–40 certificates. If `runs.onstackit.cloud` isn't on the Public Suffix List, all STACKIT customers share the 50-certificates-per-week limit. ⚠️ | Check the PSL beforehand. Fallbacks: a delegated domain of your own, or DNS-01 with fewer certificates. Use Let's Encrypt staging for dry runs. |
| R4 | LB or IP quota too low for 4 LBs. | Check the quota beforehand and request an increase. |
| R5 | ingress-nginx is retired upstream. | Fine for one day; note it as a finding. |
| R6 | Bitnami legacy images (Keycloak `bitnamilegacy/keycloak`) disappear or get rate-limited. | Mirror them into the STACKIT Container Registry beforehand (optional). |
| R7 | DNS-extension wildcard labels become `x-stackit-dns-wildcard`, making long names. | Simpl uses explicit hostnames, so this shouldn't matter. |
| R8 | Cost runs on after the event. | Tear down by script (section 7) and set a budget alert in Cost & Billing. |

## 7. Tear-down

1. Delete the Argo CD apps for the agents and then Common. Wait until their PVCs and LBs are gone.
2. `terraform destroy`, or Portal → SKE → Delete cluster. This also removes the LBs, IPs and node disks.
3. Delete the Object Storage buckets and the DNS zone.
4. Check Cost & Billing the next day.

## 8. What this adds to the hackathon feedback

- Evidence for review findings M9–M12: which OVH assumptions break on another EU cloud, and which settings had to change (`OVH_PROJECT_ID`, external-dns, the cert-manager webhook, storage class names).
- A concrete mapping of Simpl's needs to a German sovereign cloud's managed services, including the gaps (no managed Kafka, Secrets Manager without Kubernetes auth). That's useful input for the Simpl team's portability roadmap.
