# Fixes for Team 1's hackathon issues (9 Dec 2026)

Patches for the GitLab issues that Team 1 filed during the Simpl Hackathon, installing Simpl-Open 4.0 on OVHcloud. The findings behind them: [../ovh-r4.0-findings.md](../ovh-r4.0-findings.md).

The account that filed the issues is external on code.europa.eu and can't fork or open merge requests, so the fixes are published here as patch files. Each file holds the commit message and the diff. The author's email address was removed, so apply the diff with `git apply` on the base branch named below and commit it with the patch's message.

| Patch | Repository, base branch | Issue | Tested |
|---|---|---|---|
| [Heartbeat targets](eck-monitoring-chart__heartbeat-dataprovider-targets.patch) | `eck-monitoring-chart`, `develop` | [eck-monitoring-chart#9](https://code.europa.eu/simpl/simpl-open/administration/observability/logging/eck-monitoring/eck-monitoring-chart/-/issues/9) (related) | `helm template`: 32 monitors, no duplicate IDs. Three of the six wrong targets are already fixed upstream in `v1.5.0`; the patch covers the other three. |
| [Duplicate `crossplane:` key](data-provider-agent-chart__infrastructure-extravalues-duplicate-key.patch) | `data-provider-agent-chart`, `develop` (applies to `release-4.0.x` too) | [provider-infrastructure-chart#3](https://code.europa.eu/simpl/simpl-open/infrastructure/provisioning/infrastructure-provisioning/infrastructure-provisioning/provider-infrastructure-chart/-/issues/3) (closes) | `helm template` before and after in four cases: bug reproduced before, credentials kept after, all other keys identical. Not deployed. |
| [Ansible runbook robustness](installation-guide__ansible-runbook-robustness.patch) | `installation-guide`, `release-4.0.x` | [installation-guide#5](https://code.europa.eu/simpl/simpl-open/cross-cutting/documentation/installation-guide/-/issues/5) (closes) | Syntax check with ansible-core 2.19. The Stage 13 check was run against the hackathon cluster: sync drift fails by default, passes with `allow_sync_drift`, a wrong version fails. The retries and a full stage run were not exercised. |
| [Ansible guide gaps](installation-guide__ansible-guide-gaps.patch) | `installation-guide`, `release-4.0.x` | [installation-guide#6](https://code.europa.eu/simpl/simpl-open/cross-cutting/documentation/installation-guide/-/issues/6) (related) | Text only. Covers 5 of the 10 gaps: Stage 4 OpenBao 403, Stage 8 Garage, Stage 9.2, Stage 12 Mailpit and STOP GATE. |

The other five guide gaps need the maintainers: test users and passwords, the required alert rules, the EDC bucket names, the OpenBao role table of Stage 10 and the registry overrides.

## Already fixed upstream, but not in 4.0

Simpl-Open 4.0 pins old monitoring charts (Common Components 4.0.16 uses `eck-monitoring` 0.9.7; the agents use 1.0.0 through `provider-monitoring` / `consumer-monitoring` 1.2.0). Newer versions already contain these fixes, so what stays open for 4.0 is a release decision: bump the pin on the 4.0.x line, or backport.

| Issue | Upstream state |
|---|---|
| [eck-monitoring-chart#8](https://code.europa.eu/simpl/simpl-open/administration/observability/logging/eck-monitoring/eck-monitoring-chart/-/issues/8) rollover loop | Fixed since `v1.2.0`: Metricbeat sets `setup.ilm.policy_name: metricbeat-ilm`. |
| [eck-monitoring-chart#10](https://code.europa.eu/simpl/simpl-open/administration/observability/logging/eck-monitoring/eck-monitoring-chart/-/issues/10) alert rules disabled | Fixed since `v1.0.0`: `load_dashboards.sh` enables the rules after the import. |
| [eck-monitoring-chart#11](https://code.europa.eu/simpl/simpl-open/administration/observability/logging/eck-monitoring/eck-monitoring-chart/-/issues/11) PDF export crash loop | The PDF export was removed in `v1.2.0`. |
| [data-provider-agent-chart#16](https://code.europa.eu/simpl/simpl-open/cross-cutting/agents/data-provider-agent-chart/-/issues/16) Filebeat CPU request | Set in the monitoring charts, not the agent chart: 100m in `v1.2.0`, 50m since `v1.3.0`. `resourcePreset: low` in the deployer manifest sets it to 0 in every version. |
