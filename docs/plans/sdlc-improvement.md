# Plan: a fully automated SDLC for the Simpl-Open deployments

| | |
|---|---|
| **Goal** | Every change to the Simpl-Open deployment on the **MacBook, STACKIT and OVHcloud** goes through Git, a pull request, automated checks, an AI review and one human approval. It arrives tested on all three platforms, and every pull request and issue gets a human answer **within 3 days**. |
| **Scope** | Our layer in this repository: agent values, admission policies, scripts, tests, docs, the presentation. Simpl's own code and charts stay upstream on code.europa.eu; we contribute there ([contribution plan](../contribution-plan.md)). |
| **Status** | Plan, 15 Dec 2026. Nothing below is done yet unless marked ✅. |
| **Related** | [Slide "What comes next"](https://ma3u.github.io/simpl-installation-guide/#s8), card 4 ([picture](../images/slides/s8.jpg)) · [vulnerabilities](vulnerability-remediation.md) · [EDC 1.0 + CFM](edc-1.0-cfm-migration.md) · [4.1 issues](../simpl-4.1-issues.md) |

## 1. Where we are (checked 15 Dec 2026)

| Area | Today | Problem it caused in December |
|---|---|---|
| Review | **100 pull requests merged since November, 0 with an approval**; `main` has no protection rule | Errors are found after the merge (the slide that ran over its sources line, stale links) |
| CI | Two workflows: [CBOM gate](../../.github/workflows/cbom-gate.yml) ✅ and the Pages deployment ✅. No lint, link or schema check | Broken links and anchors are checked by hand |
| Secrets | GitHub secret scanning and push protection ✅; `sync-to-github.sh` stops on known password values ✅ | — |
| Dependencies | Dependabot security updates **off**; no Renovate on our pins | Versions drift without notice ([versions](../versions.md) is checked by hand) |
| Tests | 335 Bruno tests, run by hand on the MacBook and STACKIT; OVH (4.0) only at the hackathon | Results land as committed reports; nothing blocks a change that breaks a platform |
| Issues | 29 open; label `simpl-4.1` ✅; no templates, no owner, no answer time | The overview of all issues had to be built by hand ([4.1 issues](../simpl-4.1-issues.md)) |
| Source of truth | Two copies: the workspace and this mirror, joined by `sync-to-github.sh` | Edits can be overwritten by the next sync |
| Branches | `delete_branch_on_merge` off | Stale branches pile up |

## 2. Target picture

```mermaid
flowchart LR
    dev[Change on a branch] --> hooks[pre-commit hooks<br/>lint, secrets, links]
    hooks --> pr[Pull request]
    pr --> gates{CI gates}
    gates --> g1[G1 lint + schema]
    gates --> g2[G2 docs + links]
    gates --> g3[G3 secrets]
    gates --> g4[G4 images: Trivy + CBOM]
    gates --> g5[G5 smoke test<br/>kind in CI]
    gates --> ai[AI review<br/>advisory]
    g1 & g2 & g3 & g4 & g5 --> approve{green + 1 approval}
    ai -.-> approve
    approve -->|merge| main[(main)]
    main -->|Argo CD| mac[MacBook lab]
    main -->|Argo CD, nightly| stackit[STACKIT: create, deploy,<br/>335 tests, tear down]
    main -->|Argo CD, manual sync| ovh[OVHcloud]
    stackit --> report[Report + badge + issue on failure]
```

## 3. The improvements

### 3.1 One source of truth

Work directly in this repository and retire `sync-to-github.sh` for everything except the upstream installation guide. Files that only exist in the workspace (for example the SDLC and STACKIT plans) move here; secrets stay out (gitleaks, push protection).

### 3.2 Protect `main`

A GitHub ruleset on `main`:

- pull request required, **1 approval** (a backup reviewer in `CODEOWNERS` for absences);
- required checks G1–G3 from day 1, G4–G5 once they are stable;
- no force push, linear history (squash merge), `delete_branch_on_merge` on.

Until a second person can approve, the rule is "all checks green + AI review + admin merge", and every admin merge is listed in the weekly report.

### 3.3 Pre-commit hooks

One `.pre-commit-config.yaml`, run locally and in CI, so `--no-verify` doesn't get past the pull request:

| Hook | Catches |
|---|---|
| gitleaks, `detect-private-key` + the password patterns of `sync-to-github.sh` | keys, tokens, lab passwords |
| shellcheck, shfmt | the 34 numbered scripts |
| yamllint, kubeconform | manifests and admission policies |
| markdownlint, lychee (internal links blocking) | broken links and anchors |
| actionlint | workflows |
| commit-msg | the house rule on commit messages |

### 3.4 CI gates

| Gate | What | Blocking from |
|---|---|---|
| G1 lint + schema | the pre-commit hooks; `helm template` of the deployer charts with our values; kubeconform with CRD schemas | day 1 |
| G2 docs | markdownlint, lychee link and anchor check, image references exist | day 1 |
| G3 secrets | gitleaks with our patterns | day 1 ✅ partly (push protection) |
| G4 images | Trivy on images a PR adds or changes; nightly full scan of all 81; SBOM; the existing CBOM gate ✅ | after the [vulnerability baseline](vulnerability-remediation.md) is reached |
| G5 smoke test | kind in CI with the admission policies; Authority only (fits a 16 GB runner); Bruno folders 00–02 | week 4 |
| G6 presentation | headless render of every slide, fails when a slide overflows the 16:9 stage | week 2 |

What CI can't do per PR is run the whole data space: it needs about 28 GiB and 40–50 minutes. That runs nightly on STACKIT (3.5).

### 3.5 Tested on three platforms

| Platform | When | How | Result |
|---|---|---|---|
| MacBook | every change to the lab, by the author | `local-lab/` scripts + 335 Bruno tests; self-hosted runner only on a dedicated machine, never on a personal laptop | report in the PR |
| STACKIT | **nightly** and before every release tag | Terraform creates SKE → Argo CD deploys → onboarding → 335 tests → teardown (about €50 a month) | badge, report, issue on failure |
| OVHcloud | before every release tag | the same overlay, manual sync until we have an account of our own | report |

A release tag only after a green STACKIT run.

### 3.6 Issues answered within 3 days

| Step | How |
|---|---|
| Issue templates | bug (platform, version, finding, evidence), finding from a platform run, upstream report |
| Labels | `simpl-4.1`, `platform:macbook`, `platform:stackit`, `platform:ovh`, `security`, `upstream` ✅ partly |
| Triage | a daily job labels new issues and pings the owner; after 2 days a reminder, after 3 an escalation to the backup |
| Overview generated, not hand-written | a weekly job rebuilds the tables of [4.1 issues](../simpl-4.1-issues.md) from the labels and issue states |
| Upstream route | once agreed with the Commission, an issue labelled `upstream` is copied to code.europa.eu with a link back |

### 3.7 Dependencies

Dependabot security updates **on** for the workflows; **Renovate** for chart tags, image tags in values and admission policies, and GitHub Actions; grouped weekly PRs; each one goes through G1–G5 and the nightly STACKIT run.

### 3.8 AI review, humans decide

An AI review on every pull request, advisory only, bound to written guidelines (`CONTRIBUTING.md`, `REVIEW.md` and short ADRs for decisions already taken: admission policies instead of chart changes, GitHub first for 4.1 issues, no static cloud keys). It comments; it never approves.

### 3.9 Identities, not keys

CI and Argo CD use short-lived tokens: GitHub OIDC federation to STACKIT, SKE workload identity, the Argo CD GitHub App. Static OVH API keys stay a documented exception until OVH offers federation.

### 3.10 Measure it

A weekly report as an issue comment: pull-request lead time, time to first answer (target ≤ 3 days), admin merges, nightly pass rate per platform, open fixable CRITICALs, oldest open issue.

## 4. Rollout

| Phase | When | Work | Effort |
|---|---|---|---|
| 0 Foundation | week of 4 Jan 2027 | ruleset on `main`, `CODEOWNERS` with backup, delete-branch-on-merge, Dependabot on, templates and labels | ½ day |
| 1 Local checks | week of 4 Jan | `.pre-commit-config.yaml`, fix what it finds in existing files | 1 day |
| 2 CI gates | week of 11 Jan | G1–G3 required, G6 slide check | 1–2 days |
| 3 Guidelines + AI review | week of 18 Jan | `CONTRIBUTING.md`, `REVIEW.md`, ADRs; AI review; 3-day reminders | 1 day + tuning |
| 4 Security gates | with [W0](vulnerability-remediation.md#w0-stop-the-inflow-our-layer-week-of-15-dec-2026) | G4 report-only, nightly scan, Renovate | 1–2 days |
| 5 Single source + GitOps overlays | February | retire the sync; `base` + overlays `local`, `stackit`, `ovh`; Argo CD pulls | 3–5 days |
| 6 Nightly STACKIT + release rule | February–March | Terraform, nightly run, release tags only after green | 2–3 days |
| 7 OVH in the loop | when an OVH account is available | overlay `ovh`, release check | 1–2 days |

Phases 0–4 need no cloud budget and can start right away.

## 5. Decisions needed

1. **Second approver and backup reviewer** for `CODEOWNERS`.
2. **Budget** for the nightly STACKIT run (about €50 a month).
3. **AI review tool** and who pays for it.
4. **OVH access:** an account of our own, or only the organisers' cluster.
5. **Upstream route** for issues and merge requests on code.europa.eu.
