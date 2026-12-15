# Plans: what comes next after Simpl-Open 4.1

The suggestions of the slide "What comes next", worked out as plans (15 Dec 2026). The picture opens the slide in the [online presentation](https://ma3u.github.io/simpl-installation-guide/#s8).

[![Slide "What comes next": 1 update to EDC 1.0 + CFM, 2 fix the vulnerabilities, 3 go post-quantum now, 4 fully automated SDLC, 5 real data: EHDS first](../images/slides/s8.jpg)](https://ma3u.github.io/simpl-installation-guide/#s8)

| # | Plan | In one line |
|---|---|---|
| 1 | [EDC 1.0 + Connector Fabric Manager](edc-1.0-cfm-migration.md) | From EDC 0.10.1 to 1.0 (expected end of 2026): DSP 2025-1, Management API v4/v5, a DPS data plane, no database migration upstream; CFM as a second step |
| 2 | [Fix the vulnerabilities](vulnerability-remediation.md) | 700 criticals in six groups, one fix per group, target ≤ 50 by end of March 2027 |
| 3 | [Post-quantum roadmap](../local-lab/security/PQC-ROADMAP.md) | Hybrid ML-KEM with JDK 25, P-384 CAs, ML-DSA by 2030 |
| 4 | [A fully automated SDLC](sdlc-improvement.md) | Protected `main`, pre-commit hooks, CI gates, nightly STACKIT run, answers within 3 days |
