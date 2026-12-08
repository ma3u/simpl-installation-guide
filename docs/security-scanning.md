# Image vulnerability scanning

Every Simpl-Open release consists of about 80 container images: Simpl's own services plus third-party components (Keycloak, Kafka, PostgreSQL, Neo4j, EJBCA, …). This adds a repeatable scan of all of them, and a CI gate.

| | |
|---|---|
| Image list | [`security/images-4.1.txt`](../security/images-4.1.txt): all images of Common Components 4.1.1, Governance Authority 4.1.3 and Data Provider 4.1.4 as deployed, plus the orchestration platform's images from its charts (they were paused when the list was taken). Refresh it with [`security/list-images.sh`](../security/list-images.sh) after a deployment. |
| Scanner | [`security/scan-images.sh`](../security/scan-images.sh): Trivy, `linux/amd64`, OS packages and Java/Node/Python/Go libraries, HIGH and CRITICAL; optional CycloneDX SBOM per image |
| CI | [`security/trivy-images.gitlab-ci.yml`](../security/trivy-images.gitlab-ci.yml): runs nightly (schedule) and on merge requests that change `security/`; **fails on CRITICAL findings that have a fix**; keeps JSON, SBOMs and summary for 30 days |
| Results | [`security/vulnerability-report.md`](security/vulnerability-report.md): 700 CRITICAL / 13,147 HIGH in 81 images (one scan, 7 Dec 2026) (43 Simpl, 38 third-party), 69 % fixable, plus how far each component is behind its current release. The orchestration platform (Gitea, Dagster, Superset, Semaphore) is included. |

## Run it locally

```bash
security/scan-images.sh -i security/images-4.1.txt -o scan-results --sbom
```

Results: `scan-results/summary.tsv` (image, critical, high, fixable), `scan-results/json/`, `scan-results/sbom/`.

## Enable the CI gate

Add to `.gitlab-ci.yml`:

```yaml
include:
  - local: security/trivy-images.gitlab-ci.yml
```

Then create a pipeline schedule (CI/CD → Schedules, e.g. daily). Until the baseline is fixed, start with `allow_failure: true` on the job, or drop `--fail-on-critical`, so it reports without blocking.

## What the baseline shows (30 Nov 2026)

1. **Shared Java libraries** cause most criticals in Simpl's own back ends: BouncyCastle 1.84 → 1.85 (12 services), Spring Framework → 7.0.9 (13), embedded Tomcat in three different lines (11). One coordinated bump of the shared Spring Boot starter/BOM clears most of them.
2. **Fat base images:** `python:3.14.4` (85 critical) and the 681 MB `catalogue-client-fe` (41 critical) mostly carry OS packages they don't need. Slim/alpine runtimes remove most of these.
3. **Outdated third-party components:** Neo4j 5.14 and EJBCA 8.2 (both Dec 2023), busybox 1.28 (2018), Alpine 3.18 (EOL), unpinned `curlimages/curl` and `alpine/kubectl`.

Details and CVE IDs are in the [report](security/vulnerability-report.md).

## Cryptography (CBOM) and post-quantum readiness

The vulnerability scan answers "which known bugs"; the cryptography bill of materials answers "which algorithms, keys and protocols, and are they safe against a quantum computer".

| | |
|---|---|
| Report | [local-lab/security/CBOM.md](local-lab/security/CBOM.md): what Simpl-Open 4.1 uses (RSA-2048, ECDSA P-256, Ed25519, X25519), readiness scorecard, deadlines (EU, BSI, NIST, NSA) |
| CBOM | [local-lab/security/cbom.cdx.json](local-lab/security/cbom.cdx.json) (CycloneDX 1.6, schema-valid), built by [cbom.py](local-lab/security/cbom.py); evidence per component in [cbom-app-inventory.md](local-lab/security/cbom-app-inventory.md) |
| Experiment | [local-lab/security/PQC-TIER2-JDK25.md](local-lab/security/PQC-TIER2-JDK25.md): the same Simpl jars on JDK 25.0.5 make the mTLS between participants use hybrid X25519MLKEM768 |
| Roadmap | [local-lab/security/PQC-ROADMAP.md](local-lab/security/PQC-ROADMAP.md): CBOM automation and quick fixes first, then crypto agility (2027), post-quantum signatures (by 2030) |
