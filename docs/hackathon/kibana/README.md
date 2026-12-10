# Kibana dashboards and alert rules (Group 1, OVH dev01)

Four Kibana dashboards and six breach-detection alert rules that Group 1 built at the Simpl Hackathon (9 Dec 2026) on top of the ELK stack that Simpl-Open R4.0 installs. Background, rule thresholds and limits: [findings page, section 5](../ovh-r4.0-findings.md#5-kibana-dashboards-and-alerts-for-data-sharing-and-audit-r2).

## Files

| File | What it is |
|---|---|
| `build_dashboards.py` | Writes `simpl-dashboards.ndjson`. |
| `simpl-dashboards.ndjson` | 21 saved objects: 4 dashboards, 7 saved searches, 2 data views, 8 tags. Import with *Stack Management → Saved objects → Import*. Stable IDs, so a re-import overwrites instead of duplicating. |
| `build_alert_rules.py` | Writes `install-alert-rules.sh`. |
| `install-alert-rules.sh` | Creates the six alert rules and their index connector through the Kibana API. Needs `ELASTIC_PASSWORD`. |

## Screenshots

Times are CET, 9 Dec 2026. The screenshots of the two load tests are with the [load test reports](../load/).

### The dashboards

| Screenshot | What it shows |
|---|---|
| ![Dashboard list with tags](img/kibana-07-dashboards-tags.jpg) | The four Group 1 dashboards next to the dashboards Simpl ships, tagged by use case (data sharing, data access audit, breach detection, identity audit, onboarding audit). |
| ![Data sharing overview, first version](img/kibana-02-data-sharing-overview.jpg) | **Data sharing overview** (12:37), right after the import: business events of the tier-1/tier-2 gateways, contract services and identity provider. Only one event yet, because no participant was onboarded. |
| ![Data access audit, first version](img/kibana-01-data-access-audit.jpg) | **Data access audit and breach detection** (12:37), empty until participants exchange data: who accesses which data, how much, from which IP, and how many requests are denied. |
| ![Identity and access, first version](img/kibana-03-audit-identity.jpg) | **Audit – identity and access** (12:37): Keycloak sign-ins of the Authority and the participants; at that point only the admin sign-ins in the `master` realm. |
| ![Onboarding and participant lifecycle, first version](img/kibana-04-audit-onboarding.jpg) | **Audit – onboarding and participant lifecycle** (12:37): API calls, errors and warnings of the IAA services; at that point only the Authority. |

### Breach-detection alert rules

| Screenshot | What it shows |
|---|---|
| ![The six alert rules](img/kibana-05-breach-alert-rules.jpg) | The six rules, enabled and running (13:51): bulk download, failed sign-ins, off-hours access, probing (401/403), request spike, scraping. |
| ![Pipeline test alerts on the dashboard](img/kibana-06-breach-alerts-panel-pipeline-test.jpg) | Two test alerts written to the alert index show up in the "Breach alerts" panel of the audit dashboard (13:51): the path from rule to dashboard works. |
| ![Failed sign-ins rule active](img/kibana-09-brute-force-rule-active.jpg) | The failed sign-ins rule fired for real at 15:06, right after it was changed to extract the participants' Keycloak fields with ES\|QL `GROK`: an earlier load attempt with a wrong password had caused 208 failed sign-ins without an alert (see [O36](../ovh-r4.0-findings.md#o36)). |
| ![Brute-force alert on the audit dashboard](img/kibana-08-brute-force-alert-dashboard.jpg) | The same alerts on the audit dashboard, per participant and source IP, with the first test users after onboarding. |

### Traffic lights

Each dashboard got a colour key at the top: red = look here first, amber = worth a look, green = fine.

| Screenshot | What it shows |
|---|---|
| ![Data access audit with traffic lights](img/kibana-10-breach-dashboard-traffic-lights.jpg) | **Data access audit** (15:11): red for the two alerts that fired, green for no denied requests. |
| ![Data sharing overview with traffic lights](img/kibana-11-data-sharing-traffic-lights.jpg) | **Data sharing overview** (15:19): 39 business events, 18 exchanges, 0 failed; data flows between participants and the latency per operation. |
| ![Identity and access with traffic lights](img/kibana-12-identity-traffic-lights.jpg) | **Identity and access** (15:19): red for 254 failed sign-ins in the last 7 days, listed by user and source IP. |
| ![Onboarding with traffic lights](img/kibana-13-onboarding-traffic-lights.jpg) | **Onboarding and participant lifecycle** (15:19): 24,708 API calls in all three agents; red for errors, most of them expected refusals that Simpl logs as ERROR. |

### Stage 11 of the installation: logging and monitoring

| Screenshot | What it shows |
|---|---|
| ![Kibana sign-in page](img/stage11-01-kibana-login.jpg) | Kibana's sign-in page (12:25), the entry point for Stage 11. |
| ![Kibana alert rules enabled](img/stage11-01-kibana-rules-enabled.jpg) | The alert rules after we enabled them (14:37): 19 rules, the 13 that Simpl installs (disabled after the install, see [O25](../ovh-r4.0-findings.md#o25)) plus our six breach rules; all run without failures. |
| ![Kibana dashboard list](img/stage11-02-kibana-dashboards.jpg) | The dashboard list (14:40): the four Group 1 dashboards with their tags, then the dashboards Simpl ships (Healthchecks, Agents Usage Monitoring, User Activity, ELK infrastructure syslog, Technical and Business Monitoring, HPA). Kibana's home page doesn't link them ([O35](../ovh-r4.0-findings.md#o35)). |
| ![Discover with business logs](img/stage11-03-kibana-discover-business-logs.jpg) | *Discover* on the business logs (data view `bussines-logs`, as Simpl spells it), 14:25–14:40: the first tier-2 echo and ping requests and a credential install between the onboarded participants, each with its `businessOperation`, `correlationId`, origin and destination. |
