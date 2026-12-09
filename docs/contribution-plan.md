# Contribution plan: our results as a Simpl community contribution

What we have and how it reaches the Simpl-Open project through the official community process:
[Community Contribution Processes](https://code.europa.eu/simpl/simpl-contributions/simpl-open-community-fork/gitlab-profile/-/blob/main/README.md) (v1.2, 7 Oct 2026). Simpl reviews all community contributions and aims to respond within 3 working days ([How to contribute](https://simpl-programme.ec.europa.eu/dashboard/how-contribute)).

Two sources:

- **Hackathon prep:** Simpl-Open 4.1, installed end to end on a MacBook and on STACKIT.
- **Simpl Hackathon, Brussels, 9 Dec 2026:** Simpl-Open 4.0, installed by Team 1 on OVHcloud with the Ansible runbook ([findings page](https://github.com/ma3u/simpl-installation-guide/blob/main/docs/hackathon/ovh-r4.0-findings.md)).

## Status (9 Dec 2026, 16:30 CET)

**Issues are submitted. Merge requests are not: the account can't fork yet.**

- **Account:** the code.europa.eu account works again (EU Login). It is an external account: it can open issues and comment, but it can't fork, open merge requests or set labels. Access to the community-fork group is still needed for every merge request below.
- **Submitted on code.europa.eu:** 18 issues from the hackathon installation (4 of them confidential security issues), and 8 follow-up comments with corrections and the four fixes as diffs. List with links: [GitLab issues and fixes](https://github.com/ma3u/simpl-installation-guide/blob/main/docs/hackathon/ovh-r4.0-findings.md#7-gitlab-issues-and-fixes).
- **Prepared, not submitted:** the two merge requests from the prep (contributions 1 and 2), the four hackathon fixes as merge requests (contribution 6), the issues for the 4.1 findings (contribution 3).
- **Not prepared yet:** the files of the dashboards, alert rules, the 4.0 Bruno collection and the load runner are described on the findings page but are not in the mirror, and no issue proposes them upstream (contributions 7 and 8).

## What we contribute

| # | Contribution | Kind in the process | Where it goes | Progress |
|---|---|---|---|---|
| 1 | **Single-path guide, local evaluation profile and installation fixes** (4.1): error fixes in the existing guide, an ordered 12-step guide, tuning measurements, tested versions | Code contribution (documentation repository), merge request | `installation-guide`, via the community fork | Prepared. Waits for community-fork access. |
| 2 | **Vulnerability scanning for all release images**: image list, Trivy scan, CI job, report (700 critical findings in 81 images, 69 % with a fix) | Code contribution, merge request | `installation-guide`, via the community fork | Prepared. Waits for community-fork access. |
| 3 | **Findings of the 4.1 installation** (80 desk-review findings, 52 from the installation) | Issues | Documentation issue tracker | Open. The account can file issues now. |
| 4 | **Data-exchange fixes and the end-to-end test collection** (publish, find, contract, transfer): to be agreed first | Strategic cooperation | Contact the Simpl team | Open. 4.0 has the same gap as 4.1: the VC issuer only has a placeholder signing identity (confirmed on OVHcloud on 9 Dec; with a test identity the offering is signed, published and contracted). The transfer still fails there, because the Provider's S3 key has no rights on the Consumer's bucket. |
| 5 | **Findings of the 4.0 installation on OVHcloud** (37 findings, state 9 Dec, 16:10 CET) | Issues | Trackers of the affected charts, services and the installation guide | **Done:** 18 issues filed on 9 Dec, 15:14–15:25 CET, plus 8 comments with corrections after checking the current upstream code. Findings made after 16:10 are not filed yet. |
| 6 | **Four fixes for 4.0**: Heartbeat targets of the Data Provider (`eck-monitoring-chart`), duplicate `crossplane:` key (`data-provider-agent-chart`), Ansible runbook robustness and guide gaps (`installation-guide`, branch `release-4.0.x`) | Code contribution, merge requests | The three repositories, via the community fork | Patches published in the [mirror](https://github.com/ma3u/simpl-installation-guide/blob/main/docs/hackathon/fixes/README.md) and posted as diffs on the issues. Merge requests wait for community-fork access; the two chart repositories may need a fork request first. |
| 7 | **Kibana dashboards and alert rules for data sharing and audit**: 4 dashboards (data access audit and breach detection, data sharing overview, identity and access, onboarding) and 6 alert rules | To be agreed (feature proposal) | Probably `eck-monitoring-chart`; to clarify | Running on the OVHcloud cluster and described on the [findings page](https://github.com/ma3u/simpl-installation-guide/blob/main/docs/hackathon/ovh-r4.0-findings.md#5-kibana-dashboards-and-alerts-for-data-sharing-and-audit-r2). The generator scripts and the export file are not in the mirror yet. No issue yet. |
| 8 | **Bruno collection for 4.0 and load tests inside the cluster**: the 4.1 test folders adapted to 4.0, two load folders, a runner that starts the Bruno CLI as Kubernetes Jobs, a stress run with a report | To be agreed, together with contribution 4 | Probably `simpl-test-automation`; to clarify | Used on the OVHcloud cluster and described on the [findings page](https://github.com/ma3u/simpl-installation-guide/blob/main/docs/hackathon/ovh-r4.0-findings.md#6-bruno-tests-and-load-tests-for-40-r3). The collection and the runner are not in the mirror yet. No issue yet. |
| 9 | **Post-quantum key exchange between participants (JDK 25)** and the migration plan: base images of `tier-2-gateway` and `authentication-provider-be` from JDK 21 to 25, which turns on hybrid X25519MLKEM768 for the tier-2 mTLS (measured: 0 of 34 → 48 of 53 hybrid handshakes, all tests green) | Issue with plan, then code contribution (two one-line merge requests) | `tier-2-gateway` (issue), both repositories (merge requests), via the community fork | Issue [#85](https://github.com/ma3u/simpl-installation-guide/issues/85) on the mirror; patches in [`local-lab/security/pqc-upstream/`](local-lab/security/pqc-upstream/README.md). Upstream issue [tier-2-gateway#2](https://code.europa.eu/simpl/simpl-open/security/access-control-and-trust/supporting-security-services/gateway/tier-2-gateway/-/issues/2), filed 9 Dec 2026. Merge requests wait for community-fork access. |

Details of 1 and 2: [single-path guide](https://github.com/ma3u/simpl-installation-guide/blob/main/docs/single-path-guide.md), [security scanning](https://github.com/ma3u/simpl-installation-guide/blob/main/docs/security-scanning.md), [installation findings](https://github.com/ma3u/simpl-installation-guide/blob/main/docs/installation-findings.md), [testing](https://github.com/ma3u/simpl-installation-guide/blob/main/docs/testing.md).

## Steps

| # | Step | Progress on 9 Dec |
|---|---|---|
| 1 | Onboard | Partly done: signed in, issues work. Community-fork access is open. |
| 2 | Log the findings as issues | Done for 4.0 (18 issues). Open for 4.1 and for the 4.0 findings after 16:10 CET. |
| 3 | Clone the community fork and branch | Open, needs step 1 |
| 4 | Rebase the prepared work | Open. The four 4.0 fixes already sit on the right base branches. |
| 5 | Push and open the merge requests | Open, needs step 1 |
| 6 | Follow the review | Started: watch the 18 issues for answers |
| 7 | Strategic cooperation | Open: raise contributions 4, 7 and 8 with the Simpl team |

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

Status: planned, starts after the hackathon on 9 Dec 2026.

## Not decided

- Whether the Simpl team wants the local evaluation profile (kind, local CA) inside the installation guide or next to it.
- Whether the Bruno collection fits in `simpl-test-automation`; to clarify before any merge request.
- Where the dashboards and alert rules belong (inside `eck-monitoring-chart` or as an optional add-on), and whether Simpl wants them at all.
- Which branch the 4.0 guide fixes should target: `release-4.0.x`, where the runbook lives, or `develop`, as the process says.
