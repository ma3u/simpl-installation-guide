# Which Simpl-Open version runs in the lab? (checked 1 Dec 2026)

**Update 1 Dec 2026, 07:00:** the 4.1 patch tags are now **installed** (IAA 1.9.27 / 1.9.28, Authority Gaia-X/EDC 1.2.8) via `targetRevision` + `valuesBranch` overrides in `docs/local-lab/20-authority.yaml`, `30-provider.yaml`, `40-consumer.yaml`. Verified afterwards: all pods ready, onboarding intact, tier-2 echo CONNECTED, Provider→Consumer ping 200, all endpoints OK. See section 4 for what the upgrade ran into.

**Short answer (before the patch upgrade):** the lab ran the newest *published* release, **Hamburg 4.1**. Every agent deployer chart is at its newest tag, and `main` and `develop` of all four deployer repos pin exactly the sub-chart versions we run. Two kinds of newer code exist, and neither is in a deployer release yet:

1. **4.1 patch tags from 27 Nov** (IAA charts 1.9.27/1.9.28, Authority connector 1.2.8). They're safe to take by overriding `targetRevision`.
2. **The next release line** (IAA 1.12.x, connector 1.4.x, contract-billing 1.4.0, resource-handling 1.12.x). This is probably Innsbruck 5.0 work in progress: tagged on sub-chart `main`/release branches, but no deployer branch uses it.

## 1. Deployer charts (what you install)

| Agent | Installed | Newest tag | `main` = `develop` pins | Other branches |
|---|---|---|---|---|
| Common | 4.1.1 | 4.1.1 | same as installed | `release` (4.0-era), `feature/R4.1`, `feature/S37` (older sub-charts) |
| Governance Authority | 4.1.3 | 4.1.3 | `authority_iaa=1.9.25`, `gaia_x_edc=1.2.7` | `release-4.0.x`, `release-3.1.x`, `feature/S37` (IAA 1.10.6) |
| Data Provider | 4.1.4 | 4.1.4 | `iaa=1.9.25`, `gaia_x_edc=1.2.8`, `data1=1.9.7`, `contract_billing=1.0.4` | `release-4.1.x` (older: IAA 1.9.23), `release-4.0.x`, `feature/S37` |
| Consumer | 4.1.4 | 4.1.4 | `iaa=1.9.26`, `gaia_x_edc=1.2.6`, `data1=1.9.12`, `contract_billing=1.0.4` | `release-4.0.x`, `release-3.1.x`, `feature/S37` |

No deployer branch (49 in total) references a sub-chart newer than what we run, except `feature/S37` from October, which uses IAA 1.10.x, data1 1.10.1 and contract-billing 1.1.1. That branch is older than our 4.1 hotfixes.

## 2. Newer 4.1 patch tags (not yet in any deployer)

| Sub-chart | Installed | Newest 4.1 patch | What changed |
|---|---|---|---|
| authority-iaa | 1.9.25 | **1.9.27** (27 Nov) | SIMPL-34141: Keycloak SPI extensions no longer downloaded at every pod start (our finding L26, worked around by `18-keycloak-optimized.yaml`); SIMPL-33273: SMTP credentials / mail-catcher host no longer hard-coded |
| provider-iaa | 1.9.25 | **1.9.27** | same two fixes |
| consumer-iaa | 1.9.26 | **1.9.28** | same two fixes |
| authority-cc (Gaia-X/EDC) | 1.2.7 | **1.2.8** (18 Nov) | federated catalogue `xsfc_catalogue` 1.1.1 → 1.1.2 (SIMPL-34680) |
| others (Common, connectors, contract-billing, resource-handling) | — | installed = newest in their line | — |

Taking them means setting e.g. `authority_iaa.targetRevision: v1.9.27` in the deployer values (`docs/local-lab/20-authority.yaml` etc.) and syncing. Check first whether SIMPL-34141 makes our `simpl-keycloak-optimized` policy redundant or conflicting.

## 3. Next release line (likely Innsbruck 5.0; not released)

| Sub-chart | Installed | Newest tag | Notable changes vs installed |
|---|---|---|---|
| authority-iaa / provider-iaa / consumer-iaa | 1.9.x | 1.12.11 / 1.12.7 / 1.12.7 (27 Nov, `main`) | IAA services 3.0.x → 3.1.x (onboarding 3.2.2, tier-2 proxy 1.8.0), keycloak-authenticator 3.0.0, OID4VP extension 0.1.0 (SSI), Redis 7.4 |
| connector charts (cc) | 1.2.x | 1.4.1 (16 Nov, `release-1.4.1`) | simpl-edc 1.1.3 → 1.3.0, new **policy-manager** 1.0.0, sd-ui 2.0.0, catalogue client 3.0.0 |
| contract-billing | 1.0.4 | 1.4.0 (16 Nov, `main`) | contract 3.7.1 → **4.0.0**, new contract UI back end + front end, signing/wallet/VC issuer newer |
| resource-handling (data1) | 1.9.x | 1.12.1 (16 Nov) | sdtooling-api 1.34.0, advsearch 1.30.0, EDC adapter 1.21.0 |

These match Innsbruck items on the [roadmap](https://simpl-programme.ec.europa.eu/development/development-status/simpl-open-roadmap-items-innsbruck-5.0): contract establishment/management, policies, SSI. No deployer release bundles them, and there are no release notes, so mixing them into 4.1 is unsupported.

## 4. Patch upgrade: what happened

| Step | Result |
|---|---|
| SIMPL-34141 | **Not** a fix for slow Keycloak starts (finding L26): the init container still downloads the SPI JARs on every start, it now only checks their SHA-256. Our pre-built image (`18-keycloak-optimized.yaml`) keeps working; its baked JARs match the pinned hashes exactly (authenticator `6f3f3a30…`, eIDAS `d316b99f…`). |
| SIMPL-33273 | The mail URL now takes `SMTP_USERNAME/PASSWORD` from OpenBao `simpl/common-apprise-notifications` (present) but dropped `mode=insecure`. Mailpit has no TLS on 587, so the manifests set `apprise.extraQueryParameters: "&mode=insecure"`. |
| Consumer stuck on 1.9.26 | Pre-existing chart bug: the post-sync hook `initialization-secrets-openbao` had looped for 7 h on "pods is forbidden" because the ClusterRole is created as `consumer-kubectl-job-role""` but bound as `kubectl-job-role` (FINDINGS L36). Fixed with `docs/local-lab/24-fix-kubectl-job-role.yaml`; the hook then finished and the upgrade went through. |
| Authority hook `import-ttl-job` | Waits for the federated catalogue (`xsfc-service` → schema manager, Neo4j), which was paused. Started them temporarily until the hook passed (the import answered "Schema redefines existing terms" = already imported), then paused them again. |
| Provider deployer sync | Created the **orchestration platform** (Dagster, Superset, Gitea), part of 4.1.4 but never rolled out before. Paused with the other data services (`22-pause-data-services.sh` now covers it); its Gitea runner-registration job is suspended. |

## How this was checked

GitLab API on code.europa.eu (public): tags, Helm packages and all branches of the 4 deployer and 14 sub-chart repos; `charts/Chart.yaml` and `charts/values.yaml` read on every deployer branch; `values*.yaml` diffed between installed and newest tags; commit titles between patch tags. Scripts: scratchpad `versions/` (`check.sh`, `branches.sh`, `subcharts.sh`, `patch.sh`).
