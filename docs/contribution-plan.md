# Open-source contribution plan: Sopra Steria SE (Germany) to Simpl-Open

> **Open-source contribution by Sopra Steria SE, Germany.** Everything listed below is offered to the Simpl-Open project of the European Commission as a voluntary open-source contribution, through the project's own community process. It is not a deliverable of a contract, and it comes **without any warranty, support or liability**.

| | |
|---|---|
| **Contributor** | Sopra Steria SE, Germany |
| **Recipient** | Simpl-Open (European Commission), [community contribution process](https://code.europa.eu/simpl/simpl-contributions/simpl-open-community-fork/gitlab-profile/-/blob/main/README.md) |
| **Licence** | The licence of the receiving project: **EUPL 1.2** for the Simpl-Open repositories (as in this repository's [`LICENSE`](https://github.com/ma3u/simpl-installation-guide/blob/main/LICENSE)) |
| **Warranty and liability** | None. The contributions are provided **"as is"**, as in articles 7 (disclaimer of warranty) and 8 (disclaimer of liability) of the EUPL 1.2. Sopra Steria gives no guarantee that they are complete, correct or fit for a purpose, and takes on no obligation to maintain, support or update them. |
| **Approach** | As suggested by Sopra Steria's Open Source Program Office (OSPO): contribute in the company's name, under the project's licence, without a guarantee. |
| **Internal approval** | **Pending.** Initial green light given; the formal approval by the CTO of Sopra Steria SE Germany follows after a short alignment call. Until then nothing is submitted as a merge request in the company's name. |
| **What is contributed** | Issues, documentation, test collections, scripts, patches and plans; no confidential data, no customer data, no credentials |

## How we contribute

What we have and how it reaches the Simpl-Open project through the official community process:
[Community Contribution Processes](https://code.europa.eu/simpl/simpl-contributions/simpl-open-community-fork/gitlab-profile/-/blob/main/README.md) (v1.2, 7 Oct 2026). Simpl reviews all community contributions and aims to respond within 3 working days ([How to contribute](https://simpl-programme.ec.europa.eu/dashboard/how-contribute)).

Two sources:

- **Hackathon prep:** Simpl-Open 4.1, installed end to end on a MacBook and on STACKIT.
- **Simpl Hackathon, Brussels, 9 Dec 2026:** Simpl-Open 4.0, installed by Team 1 on OVHcloud with the Ansible runbook ([findings page](https://github.com/ma3u/simpl-installation-guide/blob/main/docs/hackathon/ovh-r4.0-findings.md)).
- **After the hackathon (10–15 Dec 2026):** the 4.1 findings filed as issues, one [overview of all 4.1 issues and changes](https://github.com/ma3u/simpl-installation-guide/blob/main/docs/simpl-4.1-issues.md), and [plans for what comes next](https://github.com/ma3u/simpl-installation-guide/blob/main/docs/plans/README.md): EDC 1.0 + CFM, vulnerabilities, post-quantum, SDLC.

## Status (15 Dec 2026)

**All findings are filed as issues: 4.0 on code.europa.eu, 4.1 on GitHub first. Merge requests are not open yet: the account can't fork.**

| | Simpl-Open 4.0 (OVHcloud, hackathon) | Simpl-Open 4.1 (MacBook, STACKIT) |
|---|---|---|
| Where | code.europa.eu, in the repository that holds the code | this repository, label [`simpl-4.1`](https://github.com/ma3u/simpl-installation-guide/issues?q=label%3Asimpl-4.1), until the route to the Commission's GitLab is agreed |
| Issues | **24**, filed 9 Dec 2026 (4 confidential security issues), plus 8 comments with corrections and diffs | **23 new** ([#94–#113, #119–#121](https://github.com/ma3u/simpl-installation-guide/issues?q=label%3Asimpl-4.1)) and **5 additions** to existing upstream issues (#114–#118), filed 10 Dec 2026; plus [#135](https://github.com/ma3u/simpl-installation-guide/issues/135) for STACKIT finding S10, filed 15 Dec, and [#138](https://github.com/ma3u/simpl-installation-guide/issues/138) for the credential formats, filed 21 Dec; 4 are security issues |
| Still true in the other version | — | 3 of the 4.0 issues: `authority-iaa-chart#8`, `onboarding-be#4`, `data-provider-agent-chart#18` |
| Fixes | 4 patches in [fixes/](https://github.com/ma3u/simpl-installation-guide/blob/main/docs/hackathon/fixes/README.md), posted as diffs on the issues | workaround for every issue in the [lab scripts](https://github.com/ma3u/simpl-installation-guide/blob/main/docs/simpl-4.1-issues.md#1-issues-filed-for-41) |
| Overview | [OVH findings §7](https://github.com/ma3u/simpl-installation-guide/blob/main/docs/hackathon/ovh-r4.0-findings.md#7-gitlab-issues-and-fixes) | [Simpl-Open 4.1: all issues and changes](https://github.com/ma3u/simpl-installation-guide/blob/main/docs/simpl-4.1-issues.md) |

- **Account:** the code.europa.eu account (EU Login) is external: it can open issues and comment, but it can't fork, open merge requests or set labels. Access to the community-fork group is still needed for every merge request below (no change known since 9 Dec).
- **Prepared, not submitted:** the two merge requests from the prep (contributions 1 and 2), the four 4.0 fixes (contribution 6), the two JDK 25 merge requests (contribution 9).
- **New since 9 Dec:** three plans that need the Simpl team (contributions 10–12).
- **Not prepared yet:** the files of the dashboards, alert rules, the 4.0 Bruno collection and the load runner are described on the findings page but are not in the mirror, and no issue proposes them upstream (contributions 7 and 8).

## What we contribute

| # | Contribution | Kind in the process | Where it goes | Progress |
|---|---|---|---|---|
| 1 | **Single-path guide, local evaluation profile and installation fixes** (4.1): error fixes in the existing guide, an ordered 12-step guide, tuning measurements, tested versions | Code contribution (documentation repository), merge request | `installation-guide`, via the community fork | Prepared. Waits for community-fork access. |
| 2 | **Vulnerability scanning for all release images**: image list, Trivy scan, CI job, report (700 critical findings in 81 images, 69 % with a fix) | Code contribution, merge request | `installation-guide`, via the community fork | Prepared. Waits for community-fork access. |
| 3 | **Findings of the 4.1 installation** (58 findings on the MacBook, 10 on STACKIT) | Issues | First this repository (label `simpl-4.1`), then the trackers of the affected charts and services | **Filed on GitHub:** 23 issues and 5 additions on 10 Dec, [#135](https://github.com/ma3u/simpl-installation-guide/issues/135) (S10, security) on 15 Dec, [#138](https://github.com/ma3u/simpl-installation-guide/issues/138) (credential formats) on 21 Dec ([overview](https://github.com/ma3u/simpl-installation-guide/blob/main/docs/simpl-4.1-issues.md)). Open: copying them to code.europa.eu once the route is agreed. |
| 4 | **Data-exchange fixes and the end-to-end test collection** (publish, find, contract, transfer): to be agreed first | Strategic cooperation | Contact the Simpl team | Open. 4.0 has the same gap as 4.1: the VC issuer only has a placeholder signing identity (confirmed on OVHcloud on 9 Dec; with a test identity the offering is signed, published and contracted). The transfer still fails there, because the Provider's S3 key has no rights on the Consumer's bucket. |
| 5 | **Findings of the 4.0 installation on OVHcloud** (37 findings, state 9 Dec, 16:10 CET) | Issues | Trackers of the affected charts, services and the installation guide | **Done:** 24 issues filed on 9 Dec (18 at 15:14–15:25, 5 at 17:14–17:16, 1 at 17:23 CET), plus 8 comments with corrections ([list](https://github.com/ma3u/simpl-installation-guide/blob/main/docs/hackathon/ovh-r4.0-findings.md#7-gitlab-issues-and-fixes)). 3 of them are still true for 4.1. |
| 6 | **Four fixes for 4.0**: Heartbeat targets of the Data Provider (`eck-monitoring-chart`), duplicate `crossplane:` key (`data-provider-agent-chart`), Ansible runbook robustness and guide gaps (`installation-guide`, branch `release-4.0.x`) | Code contribution, merge requests | The three repositories, via the community fork | Patches published in the [mirror](https://github.com/ma3u/simpl-installation-guide/blob/main/docs/hackathon/fixes/README.md) and posted as diffs on the issues. Merge requests wait for community-fork access; the two chart repositories may need a fork request first. |
| 7 | **Kibana dashboards and alert rules for data sharing and audit**: 4 dashboards (data access audit and breach detection, data sharing overview, identity and access, onboarding) and 6 alert rules | To be agreed (feature proposal) | Probably `eck-monitoring-chart`; to clarify | Running on the OVHcloud cluster and described on the [findings page](https://github.com/ma3u/simpl-installation-guide/blob/main/docs/hackathon/ovh-r4.0-findings.md#5-kibana-dashboards-and-alerts-for-data-sharing-and-audit-r2). The generator scripts and the export file are not in the mirror yet. No issue yet. |
| 8 | **Bruno collection for 4.0 and load tests inside the cluster**: the 4.1 test folders adapted to 4.0, two load folders, a runner that starts the Bruno CLI as Kubernetes Jobs, a stress run with a report | To be agreed, together with contribution 4 | Probably `simpl-test-automation`; to clarify | Used on the OVHcloud cluster and described on the [findings page](https://github.com/ma3u/simpl-installation-guide/blob/main/docs/hackathon/ovh-r4.0-findings.md#6-bruno-tests-and-load-tests-for-40-r3). The collection and the runner are not in the mirror yet. No issue yet. |
| 9 | **Post-quantum key exchange between participants (JDK 25)** and the migration plan: base images of `tier-2-gateway` and `authentication-provider-be` from JDK 21 to 25, which turns on hybrid X25519MLKEM768 for the tier-2 mTLS (measured: 0 of 34 → 48 of 53 hybrid handshakes, all tests green) | Issue with plan, then code contribution (two one-line merge requests) | `tier-2-gateway` (issue), both repositories (merge requests), via the community fork | Issue [#85](https://github.com/ma3u/simpl-installation-guide/issues/85) on the mirror; patches in [`local-lab/security/pqc-upstream/`](local-lab/security/pqc-upstream/README.md). Upstream issue [tier-2-gateway#2](https://code.europa.eu/simpl/simpl-open/security/access-control-and-trust/supporting-security-services/gateway/tier-2-gateway/-/issues/2), filed 9 Dec 2026. Merge requests wait for community-fork access. |
| 10 | **Plan: EDC 1.0 + Connector Fabric Manager.** simpl-edc 1.1.3 is on EDC 0.10.1; EDC 1.0 final is expected at the end of 2026. Three breaking jumps (DSP 2025-1 only, Management API v4/v5, external DPS data plane), no upstream database migration; CFM as a second step | Strategic cooperation | Simpl architects (connector and IAA teams) | [Plan](https://github.com/ma3u/simpl-installation-guide/blob/main/docs/plans/edc-1.0-cfm-migration.md) ready, 15 Dec. Next: the lab spike on 1.0.0-RC9 and decisions D1–D4 with the Simpl team in January 2027. |
| 11 | **Plan: fix the vulnerabilities.** 700 critical findings in six groups, one fix per group: shared Java bump, small front-end and Python images, third-party upgrades | Issues (one per work package), then merge requests | The Simpl starter/BOM, the front-end and Dagster repositories, the agent charts | [Plan](https://github.com/ma3u/simpl-installation-guide/blob/main/docs/plans/vulnerability-remediation.md) ready, 15 Dec. Next: issues for W1–W3 with scan evidence; W0 (pinning, nightly scan) in our layer. |
| 12 | **Plan: a fully automated SDLC.** Pre-commit hooks, CI gates, a nightly run on STACKIT, answers within 3 days | Our own process first; offer the gates and the Bruno collection to Simpl afterwards | This repository; later `simpl-test-automation` | [Plan](https://github.com/ma3u/simpl-installation-guide/blob/main/docs/plans/sdlc-improvement.md) ready, 15 Dec. Rollout from 4 Jan 2027. |

Details of 1 and 2: [single-path guide](https://github.com/ma3u/simpl-installation-guide/blob/main/docs/single-path-guide.md), [security scanning](https://github.com/ma3u/simpl-installation-guide/blob/main/docs/security-scanning.md), [installation findings](https://github.com/ma3u/simpl-installation-guide/blob/main/docs/installation-findings.md), [testing](https://github.com/ma3u/simpl-installation-guide/blob/main/docs/testing.md).

## Steps

| # | Step | Progress on 15 Dec |
|---|---|---|
| 0 | Internal approval (OSPO, CTO Sopra Steria SE Germany) | Initial green light; alignment call and formal approval open |
| 1 | Onboard | Partly done: signed in, issues work. Community-fork access is open. |
| 2 | Log the findings as issues | Done for 4.0 (24 issues on code.europa.eu) and for 4.1 (25 issues and 5 additions on GitHub). Open: the 4.1 issues on code.europa.eu. |
| 3 | Clone the community fork and branch | Open, needs step 1 |
| 4 | Rebase the prepared work | Open. The four 4.0 fixes already sit on the right base branches. |
| 5 | Push and open the merge requests | Open, needs step 1 |
| 6 | Follow the review | Started: watch the 24 issues on code.europa.eu for answers |
| 7 | Strategic cooperation | Open: raise contributions 4, 7, 8 and 10 with the Simpl team |

0. **Internal approval** (once). Sopra Steria's OSPO reviews the contributions and the terms above; the CTO of Sopra Steria SE Germany gives the formal approval after a short alignment call. Merge requests in the company's name wait for this approval; issues that report defects in the public code continue as before.
1. **Onboard** (once). Sign in to code.europa.eu with an EU Login account, request access to the Simpl-Open community fork group (step 4 of the [onboarding guide](https://code.europa.eu/simpl/simpl-contributions/simpl-open-community-fork#onboarding-as-contributor-to-simpl-on-codeeuropaeu)), and wait for approval. Set up GPG commit signing and your git identity. The Simpl team's short version of the whole process: request access to the community-fork group, clone the community-fork repository, branch from `develop`, push the branch to the community fork, then open a merge request against upstream `develop` ([how to contribute to the code](https://code.europa.eu/simpl/simpl-contributions/simpl-open-community-fork#how-to-contribute-to-the-code)).
2. **Log the findings as issues** (contributions 3 and 5). Search the [documentation issue tracker](https://code.europa.eu/groups/simpl/simpl-open/cross-cutting/documentation/-/work_items) first, comment where an issue exists, otherwise open a new one with the issue template, screenshots and the extract from the guide. Group them: one issue per error in the guide, with the line and the fix. What we learned on 9 Dec: file an issue in the repository that holds the code, check the newest upstream version before filing (four of our 4.0 issues were already fixed in chart versions that 4.0 doesn't use), and mark security issues as confidential.
3. **Clone the community fork and branch** (contributions 1, 2 and 6). The fork of the guide already exists: [simpl-open-community-fork/cross-cutting/documentation/installation-guide](https://code.europa.eu/simpl/simpl-contributions/simpl-open-community-fork/cross-cutting/documentation/installation-guide) (upstream path with `simpl-open` replaced by `simpl-contributions/simpl-open-community-fork`). For a repository without a fork, log a "Fork request" ticket in the [community-fork profile project](https://code.europa.eu/simpl/simpl-contributions/simpl-open-community-fork/gitlab-profile/-/work_items/new?description_template=Fork+request). Create the working branch from `develop`.
4. **Rebase the prepared work onto `develop`.** The two prepared merge requests of the prep were cut from `main` (base `eb5cf96`); the upstream process asks for `develop`. Re-apply the patches (`git am`), resolve conflicts, rerun the checks. The four 4.0 fixes are cut from `develop` (the two charts) and from `release-4.0.x` (the guide, because the Ansible runbook for 4.0 lives there).
5. **Push the branch to the community fork, then open the merge requests against upstream `develop`**, not against the fork. GitLab offers the upstream target when you create the merge request. One per contribution, with the prepared descriptions (`merge-requests/*/DESCRIPTION.md` for the prep; titles, target branches and issue links for the 4.0 fixes are in the [fixes overview](https://github.com/ma3u/simpl-installation-guide/blob/main/docs/hackathon/fixes/README.md)). Link each merge request to its issue.
6. **Follow the review.** Simpl acknowledges, evaluates, approves, declines or postpones, and answers in the merge request or issue. Reply to review comments there.
7. **Strategic cooperation** (contributions 4, 7 and 8): raise it at the hackathon on 9 Dec in Brussels, or open the request through the process.

## Next: a fully automated SDLC

Simpl aims to answer a contribution within 3 working days. That works when every change arrives already checked, so the reviewers only judge design and risk:

- **Pre-commit hooks** run the same checks locally as CI: lint, shellcheck, secret scan, schema checks.
- **CI/CD pipelines** deploy every change to the three target environments (MacBook lab, STACKIT, OVH) and run the Bruno collection (335 tests) and the image scan before a merge.
- **A pull request gets a human answer within 3 days**, with the mechanical checks and an AI review done before.

Status: worked out in the [SDLC plan](https://github.com/ma3u/simpl-installation-guide/blob/main/docs/plans/sdlc-improvement.md) (15 Dec 2026); phases 0–4 start in the week of 4 Jan 2027. Today `main` has no protection and none of the more than 100 pull requests merged since November had an approval, so phase 0 (ruleset, `CODEOWNERS`, templates) comes first.

## Not decided

- **Formal approval** by the CTO of Sopra Steria SE Germany, after the alignment call; and whether the commits carry a company account or personal accounts with the company named in the merge requests.
- Whether the Simpl team wants the local evaluation profile (kind, local CA) inside the installation guide or next to it.
- Whether the Bruno collection fits in `simpl-test-automation`; to clarify before any merge request.
- Where the dashboards and alert rules belong (inside `eck-monitoring-chart` or as an optional add-on), and whether Simpl wants them at all.
- Which branch the 4.0 guide fixes should target: `release-4.0.x`, where the runbook lives, or `develop`, as the process says.
- **The route for the 4.1 issues** from this repository to code.europa.eu: copy them, or file them anew once the account may do so.
- **The EDC 1.0 decisions** D1–D4 ([plan](https://github.com/ma3u/simpl-installation-guide/blob/main/docs/plans/edc-1.0-cfm-migration.md#5-decisions-needed)): one cutover date or a compatibility period, keeping Simpl's identity or moving to DCP, CFM next to Simpl's onboarding, upstream image or Simpl's own.
- Who joins `CODEOWNERS` as a second approver, and the budget for the nightly STACKIT run (about €50 a month).
