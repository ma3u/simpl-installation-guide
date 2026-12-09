# Contribution plan: our results as a Simpl community contribution

What we have from the hackathon prep (Simpl-Open 4.1, installed end to end on a MacBook and on STACKIT) and how it reaches the Simpl-Open project through the official community process:
[Community Contribution Processes](https://code.europa.eu/simpl/simpl-contributions/simpl-open-community-fork/gitlab-profile/-/blob/main/README.md) (v1.2, 7 Oct 2026). Simpl reviews all community contributions and aims to respond within 3 working days ([How to contribute](https://simpl-programme.ec.europa.eu/dashboard/how-contribute)).

**Status:** prepared, **not submitted yet**. Nothing has been pushed to code.europa.eu; the public mirror [ma3u/simpl-installation-guide](https://github.com/ma3u/simpl-installation-guide) holds the same changes as pull requests 1 and 2.

**Blocked until the code.europa.eu account is re-activated.** None of the steps below works before that. The Simpl team's short version of the process: request access to the community-fork group, clone the community-fork repository, branch from `develop`, push the branch to the community fork, then open a merge request against upstream `develop` ([how to contribute to the code](https://code.europa.eu/simpl/simpl-contributions/simpl-open-community-fork#how-to-contribute-to-the-code)).

## What we contribute

| # | Contribution | Kind in the process | Where it goes |
|---|---|---|---|
| 1 | **Single-path guide, local evaluation profile and installation fixes**: error fixes in the existing guide, an ordered 12-step guide, tuning measurements, tested versions | Code contribution (documentation repository), merge request | `installation-guide`, via the community fork |
| 2 | **Vulnerability scanning for all release images**: image list, Trivy scan, CI job, report (700 critical findings in 81 images, 69 % with a fix) | Code contribution, merge request | `installation-guide`, via the community fork |
| 3 | **Findings of the real installation** (80 desk-review findings, 52 from the installation) | Issues | Documentation issue tracker |
| 4 | **Data-exchange fixes and the end-to-end test collection** (publish, find, contract, transfer): to be agreed first | Strategic cooperation | Contact the Simpl team |

Details of 1 and 2: [single-path guide](https://github.com/ma3u/simpl-installation-guide/blob/main/docs/single-path-guide.md), [security scanning](https://github.com/ma3u/simpl-installation-guide/blob/main/docs/security-scanning.md), [installation findings](https://github.com/ma3u/simpl-installation-guide/blob/main/docs/installation-findings.md), [testing](https://github.com/ma3u/simpl-installation-guide/blob/main/docs/testing.md).

## Steps

1. **Onboard** (once, after the account is re-activated). Sign in to code.europa.eu with an EU Login account, request access to the Simpl-Open community fork group (step 4 of the [onboarding guide](https://code.europa.eu/simpl/simpl-contributions/simpl-open-community-fork#onboarding-as-contributor-to-simpl-on-codeeuropaeu)), and wait for approval. Set up GPG commit signing and your git identity.
2. **Log the findings as issues** (contribution 3). Search the [documentation issue tracker](https://code.europa.eu/groups/simpl/simpl-open/cross-cutting/documentation/-/work_items) first, comment where an issue exists, otherwise open a new one with the issue template, screenshots and the extract from the guide. Group them: one issue per error in the guide, with the line and the fix.
3. **Clone the community fork and branch** (contributions 1 and 2). The fork of the guide already exists: [simpl-open-community-fork/cross-cutting/documentation/installation-guide](https://code.europa.eu/simpl/simpl-contributions/simpl-open-community-fork/cross-cutting/documentation/installation-guide) (upstream path with `simpl-open` replaced by `simpl-contributions/simpl-open-community-fork`). For a repository without a fork, log a "Fork request" ticket in the [community-fork profile project](https://code.europa.eu/simpl/simpl-contributions/simpl-open-community-fork/gitlab-profile/-/work_items/new?description_template=Fork+request). Create the working branch from `develop`.
4. **Rebase the prepared work onto `develop`.** The two prepared merge requests were cut from `main` (base `eb5cf96`); the upstream process asks for `develop`. Re-apply the patches (`git am`), resolve conflicts, rerun the checks.
5. **Push the branch to the community fork, then open the merge requests against upstream `develop`**, not against the fork. GitLab offers the upstream target when you create the merge request. One per contribution, with the prepared descriptions (`merge-requests/*/DESCRIPTION.md`).
6. **Follow the review.** Simpl acknowledges, evaluates, approves, declines or postpones, and answers in the merge request or issue. Reply to review comments there.
7. **Strategic cooperation** (contribution 4): hand over at the hackathon on 9 Dec in Brussels, or open the request through the process.

## Next: a fully automated SDLC

Simpl aims to answer a contribution within 3 working days. That works when every change arrives already checked, so the reviewers only judge design and risk:

- **Pre-commit hooks** run the same checks locally as CI: lint, shellcheck, secret scan, schema checks.
- **CI/CD pipelines** deploy every change to the three target environments (MacBook lab, STACKIT, OVH) and run the Bruno collection (335 tests) and the image scan before a merge.
- **A pull request gets a human answer within 3 days**, with the mechanical checks and an AI review done before.

Status: planned, starts after the hackathon on 9 Dec 2026.

## Not decided

- Whether the Simpl team wants the local evaluation profile (kind, local CA) inside the installation guide or next to it.
- Whether the Bruno collection fits in `simpl-test-automation`; to clarify before any merge request.
