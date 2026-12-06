# Native arm64 images for the local lab (Apple Silicon)

Simpl publishes its images for amd64 only (finding L1), so on an Apple Silicon Mac they run under Rosetta. The images here are the **same official Simpl jars and web assets** on the arm64 build of the same base image (`eclipse-temurin`, and for EJBCA, eleven front ends and Dagster their own AlmaLinux, nginx, Node or Python base). They use about 27 % less memory per service and start about twice as fast ([OPTIMIZATIONS.md](../../performance-tuning.md#native-arm64-images-instead-of-rosetta-6-dec-2026)).

You can **pull them ready-made from GitHub's container registry** or build them yourself. Either way the admission policy in [native-images.yaml](native-images.yaml) switches the lab's pods to them.

**For the local kind lab on Apple Silicon only.** STACKIT, OVH and any amd64 machine use the official images from code.europa.eu.

## Images on ghcr.io

Published 6 Dec 2026 as public packages under [github.com/ma3u?tab=packages](https://github.com/ma3u?tab=packages), linked to [ma3u/simpl-installation-guide](https://github.com/ma3u/simpl-installation-guide). The tag is the official Simpl version plus `-arm64`.

| Image | Built from (code.europa.eu:4567/simpl/simpl-open/…) |
|---|---|
| `ghcr.io/ma3u/simpl-local/authentication-provider-be:3.0.7-arm64` | `…/authentication-provider-be:3.0.7` |
| `ghcr.io/ma3u/simpl-local/catalogue-be:1.1.2-arm64` | `…/federated-catalogue/catalogue-be:1.1.2` ([catalogue.Dockerfile](catalogue.Dockerfile)) |
| `ghcr.io/ma3u/simpl-local/consent-management-be:3.0.2-arm64` | `…/consent-management-be:3.0.2` |
| `ghcr.io/ma3u/simpl-local/identity-provider-be:3.0.5-arm64` | `…/identity-provider-be:3.0.5` |
| `ghcr.io/ma3u/simpl-local/onboarding-be:3.0.4-arm64` | `…/onboarding-be:3.0.4` |
| `ghcr.io/ma3u/simpl-local/security-attributes-provider-be:3.0.5-arm64` | `…/security-attributes-provider-be:3.0.5` |
| `ghcr.io/ma3u/simpl-local/tier-1-gateway:3.0.5-arm64` | `…/gateway/tier-1-gateway:3.0.5` |
| `ghcr.io/ma3u/simpl-local/tier-2-gateway:3.0.7-arm64` | `…/gateway/tier-2-gateway:3.0.7` |
| `ghcr.io/ma3u/simpl-local/tier-2-proxy:1.7.2-arm64` | `…/gateway/tier-2-proxy:1.7.2` |
| `ghcr.io/ma3u/simpl-local/users-roles-be:3.0.4-arm64` | `…/users-roles-be:3.0.4` |
| `ghcr.io/ma3u/simpl-local/keycloak:26.4-optimized` | `quay.io/keycloak/keycloak:26.4` with the two Simpl providers baked in ([../keycloak-optimized/](../keycloak-optimized/Dockerfile), policy [18-keycloak-optimized.yaml](../18-keycloak-optimized.yaml)) |
| **Data services** (6 Dec 2026, rebuilt with [rebase.py](rebase.py)) | |
| `ghcr.io/ma3u/simpl-local/catalogue-client-be:1.27.0-arm64` | `…/catalogue-search/catalogue-client-be:1.27.0` |
| `ghcr.io/ma3u/simpl-local/connector-be:1.1.3-arm64` | `…/connector/connector-be:1.1.3` |
| `ghcr.io/ma3u/simpl-local/contract-billing-stubs:2.9.0-arm64` | `…/samples/contract-billing-stubs:2.9.0` |
| `ghcr.io/ma3u/simpl-local/contract-consumption-adapter-be:1.25.1-arm64` | `…/resource-consumption/contract-consumption-adapter-be:1.25.1` |
| `ghcr.io/ma3u/simpl-local/contract-manager-be:3.7.1-arm64` | `…/contract-manager/contract-manager-be:3.7.1` |
| `ghcr.io/ma3u/simpl-local/data-quality-rules:1.0.0-arm64` | `…/data-governance/data-quality-rules:1.0.0` |
| `ghcr.io/ma3u/simpl-local/edc-connector-adapter-be:1.19.2-arm64` | `…/connector/edc-connector-adapter-be:1.19.2` |
| `ghcr.io/ma3u/simpl-local/gateway-oauth2-client-be:0.1.2-arm64` | `…/orchestration-platform/gateway-oauth2-client-be:0.1.2` |
| `ghcr.io/ma3u/simpl-local/issuer-service-be:1.4.0-arm64` | `…/issuer-service/issuer-service-be:1.4.0` |
| `ghcr.io/ma3u/simpl-local/query-mapper-adapter-be:1.1.26-arm64` | `…/catalogue-search/query-mapper-adapter-be:1.1.26` |
| `ghcr.io/ma3u/simpl-local/schema-manager-be:1.0.2-arm64` | `…/schema-manager/schema-manager-be:1.0.2` |
| `ghcr.io/ma3u/simpl-local/schema-sync-adapter-be:1.8.1-arm64` | `…/schema-manager/schema-sync-adapter-be:1.8.1` |
| `ghcr.io/ma3u/simpl-local/sd-tooling-be:1.31.0-arm64` | `…/resource-description-tooling/sd-tooling-be:1.31.0` |
| `ghcr.io/ma3u/simpl-local/signer-service-be:1.6.0-arm64` | `…/signer/signer-service-be:1.6.0` |
| `ghcr.io/ma3u/simpl-local/validation-be:1.21.1-arm64` | `…/validation/validation-be:1.21.1` |
| `ghcr.io/ma3u/simpl-local/vocabulary-manager-be:1.0.0-arm64` | `…/vocabulary-manager/vocabulary-manager-be:1.0.0` |
| `ghcr.io/ma3u/simpl-local/wallet-service-be:1.3.0-arm64` | `…/wallet-service/wallet-service-be:1.3.0` |
| **EJBCA and front ends** (6 Dec 2026, rebuilt with [rebase.py](rebase.py) on their own base) | |
| `ghcr.io/ma3u/simpl-local/ejbca-ce:8.2.0.1-arm64` | `keyfactor/ejbca-ce:8.2.0.1` (Docker Hub), on [ejbca-base.Dockerfile](ejbca-base.Dockerfile) |
| `ghcr.io/ma3u/simpl-local/schema-manager-fe:1.8.0-arm64` | `…/schema-manager/schema-manager-fe:1.8.0` (nginx) |
| `ghcr.io/ma3u/simpl-local/vocabulary-manager-fe:1.4.0-arm64` | `…/vocabulary-manager/vocabulary-manager-fe:1.4.0` (nginx) |
| `ghcr.io/ma3u/simpl-local/simpl-files:1.4.0-arm64` | `…/development/data1/simpl-files:1.4.0` (nginx) |
| `ghcr.io/ma3u/simpl-local/sd-tooling-fe:1.17.1-arm64` | `…/resource-description-tooling/sd-tooling-fe:1.17.1` (Node, [node-arm64.sh](node-arm64.sh)) |
| `ghcr.io/ma3u/simpl-local/catalogue-client-fe:2.10.1-arm64` | `…/catalogue-search/catalogue-client-fe:2.10.1` (Node, [node-arm64.sh](node-arm64.sh)) |
| `ghcr.io/ma3u/simpl-local/consent-management-fe:1.0.2-arm64` | `…/consent-management-service/consent-management-fe:1.0.2` (Docker Hardened Image nginx) |
| `ghcr.io/ma3u/simpl-local/onboarding-fe:3.0.5-arm64` | `…/onboarding/onboarding-fe:3.0.5` (Docker Hardened Image nginx) |
| `ghcr.io/ma3u/simpl-local/users-roles-fe:3.0.4-arm64` | `…/user-roles/users-roles-fe:3.0.4` (Docker Hardened Image nginx) |
| `ghcr.io/ma3u/simpl-local/authentication-provider-fe:3.0.5-arm64` | `…/authentication-provider/authentication-provider-fe:3.0.5` (Docker Hardened Image nginx) |
| `ghcr.io/ma3u/simpl-local/identity-provider-fe:3.0.8-arm64` | `…/identity-provider/identity-provider-fe:3.0.8` (Docker Hardened Image nginx) |
| `ghcr.io/ma3u/simpl-local/security-attribute-provider-fe:3.0.2-arm64` | `…/security-attributes-provider/security-attribute-provider-fe:3.0.2` (Docker Hardened Image nginx) |
| **Dagster** (6 Dec 2026; provider orchestration platform) | |
| `ghcr.io/ma3u/simpl-local/dagster-celery-k8s:1.12.8-arm64` | `dagster/dagster-celery-k8s:1.12.8` (Docker Hub; webserver and daemon), [dagster.Dockerfile](dagster.Dockerfile) |
| `ghcr.io/ma3u/simpl-local/template-code-location-utils:0.5.2-arm64` | `…/orchestration-platform/template-code-location-utils:0.5.2` (Python, [rebase.py](rebase.py)) |
| `ghcr.io/ma3u/simpl-local/dagster-workflow-template:0.1.0-arm64` | `…/data-orchestration/dagster-workflow-template:0.1.0` (Python, [rebase.py](rebase.py)) |
| `ghcr.io/ma3u/simpl-local/semaphoreui-deployer-service-chart:0.2.3-arm64` | `…/semaphoreui-deployer-service/semaphoreui-deployer-service-chart:0.2.3` (Python, [rebase.py](rebase.py)) |

Nothing else is in them: no passwords, certificates or lab state. Each core image only adds the official jar (or the providers) to a stock base image; each data-service, EJBCA and front-end image adds the official image's own layers (jar, OpenTelemetry agent, start script, WildFly and EJBCA, web assets) to it; the Node front ends also get the arm64 builds of their native npm packages from the npm registry, and the Dagster images the arm64 wheels of the exact Python package versions the official images have, from PyPI.

## Pull them (colleagues)

Paths in the commands below are relative to the workspace root; in the GitHub repository, run them from the `docs/` folder.

Needs: an Apple Silicon Mac, Docker (OrbStack or Docker Desktop), `kind`, and the lab's kind cluster `simpl` (created by [01-prerequisites.sh](../01-prerequisites.sh)). No GitHub login needed.

**With the script** (reads the image list from `native-images.yaml`, adds the Keycloak image):

```bash
local-lab/native/pull-ghcr.sh
```

**Or by hand:**

```bash
for img in \
  authentication-provider-be:3.0.7-arm64 \
  catalogue-be:1.1.2-arm64 \
  consent-management-be:3.0.2-arm64 \
  identity-provider-be:3.0.5-arm64 \
  onboarding-be:3.0.4-arm64 \
  security-attributes-provider-be:3.0.5-arm64 \
  tier-1-gateway:3.0.5-arm64 \
  tier-2-gateway:3.0.7-arm64 \
  tier-2-proxy:1.7.2-arm64 \
  users-roles-be:3.0.4-arm64 \
  catalogue-client-be:1.27.0-arm64 \
  connector-be:1.1.3-arm64 \
  contract-billing-stubs:2.9.0-arm64 \
  contract-consumption-adapter-be:1.25.1-arm64 \
  contract-manager-be:3.7.1-arm64 \
  data-quality-rules:1.0.0-arm64 \
  edc-connector-adapter-be:1.19.2-arm64 \
  gateway-oauth2-client-be:0.1.2-arm64 \
  issuer-service-be:1.4.0-arm64 \
  query-mapper-adapter-be:1.1.26-arm64 \
  schema-manager-be:1.0.2-arm64 \
  schema-sync-adapter-be:1.8.1-arm64 \
  sd-tooling-be:1.31.0-arm64 \
  signer-service-be:1.6.0-arm64 \
  validation-be:1.21.1-arm64 \
  vocabulary-manager-be:1.0.0-arm64 \
  wallet-service-be:1.3.0-arm64 \
  ejbca-ce:8.2.0.1-arm64 \
  schema-manager-fe:1.8.0-arm64 \
  vocabulary-manager-fe:1.4.0-arm64 \
  simpl-files:1.4.0-arm64 \
  sd-tooling-fe:1.17.1-arm64 \
  catalogue-client-fe:2.10.1-arm64 \
  consent-management-fe:1.0.2-arm64 \
  onboarding-fe:3.0.5-arm64 \
  users-roles-fe:3.0.4-arm64 \
  authentication-provider-fe:3.0.5-arm64 \
  identity-provider-fe:3.0.8-arm64 \
  security-attribute-provider-fe:3.0.2-arm64 \
  keycloak:26.4-optimized; do
  docker pull --platform linux/arm64 "ghcr.io/ma3u/simpl-local/$img"
  docker tag "ghcr.io/ma3u/simpl-local/$img" "simpl-local/$img"
  kind load docker-image "simpl-local/$img" --name simpl
done
```

The retag to `simpl-local/…` matters: the admission policies look for exactly these names, and kind uses the loaded copy (`imagePullPolicy: IfNotPresent`) without contacting a registry.

Then switch the pods to them:

```bash
kubectl --context kind-simpl apply -f local-lab/native/native-images.yaml
kubectl --context kind-simpl apply -f local-lab/18-keycloak-optimized.yaml
```

The policies only act when a pod is created. **Pods that are already running keep their old image until they are recreated**, for example with `kubectl --context kind-simpl -n <namespace> rollout restart deployment/<name>`.

Check: `kubectl --context kind-simpl get pods -A -o jsonpath='{range .items[*]}{.spec.containers[*].image}{"\n"}{end}' | grep -c simpl-local/` counts the containers that run a native image.

Note: on a fresh install, [01-prerequisites.sh](../01-prerequisites.sh) still builds the images itself with `build.sh` (on Apple Silicon). Building is equivalent; pulling saves downloading the 43 amd64 originals (up to 0.8 GB each) and the build time. The data-service images matter once you resume the paused data services ([22-pause-data-services.sh](../22-pause-data-services.sh) `resume` or `dataexchange`); until then their pods are scaled to 0.

## Build them yourself

```bash
local-lab/native/build.sh                 # every image in native-images.yaml; skips images with another layout
local-lab/keycloak-optimized/build.sh     # the optimised Keycloak
```

`build.sh` checks each official image's layout first. Temurin 21 on Alpine with `java -jar /app.jar` (or the catalogue's `/fc-service-server.jar`) gets the small fixed [Dockerfile](Dockerfile). Every other image goes to [rebase.py](rebase.py), which rebuilds it on the arm64 build of the same Temurin base (Alpine or Ubuntu, JDK 21 or 25) from the official image's own layers: COPY/ADD layers are reused unchanged, RUN steps run again on arm64, and user, working directory, environment, entrypoint and command are kept. It stops instead of guessing when a step can't be repeated safely (a RUN with build arguments or after USER, deleted files, an unknown base). Compare a rebuild with the original by listing both file systems; the only expected difference is the amd64 loader link `/lib64` on Ubuntu images.

Images that are not built on Temurin get their base from `rebase_args` in `build.sh`; `rebase.py` then puts every layer after that base on its arm64 build unchanged and stops if one of them holds an x86-64 binary outside the paths allowed for that image:

- `--base <image>`: the multi-arch image it was built `FROM` (nginx-unprivileged, node). `rebase.py` checks that its amd64 layers, or its build steps if the tag was rebuilt since, match the image's first ones.
- `--skip <n> --onto <image>`: drops the image's first n layers and puts the rest on an arm64 base.
  - EJBCA (`--skip 1`): its AlmaLinux 8.8 / Java 11 base has no arm64 build. [ejbca-base.Dockerfile](ejbca-base.Dockerfile) rebuilds it from the AlmaLinux 8.8 vault with the same 175 packages at the same versions; `build.sh` builds it first.
  - The six governance and IAA front ends (`--skip 5`): built on the Docker Hardened Image `dhi.io/nginx:1.31.10-alpine3.24`, whose tag was rebuilt since with another layer layout, so `--base` can't match it. Their own layers (web app, nginx template) go on the arm64 build of the same tag: same nginx 1.31.10, Alpine 3.24 and user 65532. Pulling it needs `docker login dhi.io` (a Docker account; the image is in DHI's free catalogue). In the pods only the nginx container switches; the init containers that copy the web app out of the image keep the official one.
- `--post <script>`: run as root after the layers; [node-arm64.sh](node-arm64.sh) adds the arm64 build of every `*-linux-x64` npm package at the same version.

Dagster (Dagster publishes arm64 images only from 1.13.23 on; the chart pins 1.12.8):

- Simpl's three code locations are Python images built with uv. `rebase.py` recognises their `python:<version>-slim-<Debian codename>` base and replays their build like a Temurin image: project files (`pyproject.toml`, `uv.lock`, `src/`, `workspace.yaml`) reused unchanged, `apt-get install` (same pinned versions) and `uv sync --locked`/`--frozen` run again on arm64, so uv installs exactly what the image's `uv.lock` pins. ENV, USER and EXPOSE are repeated in order (the RUN steps need them), uv itself comes from `ghcr.io/astral-sh/uv` at the version that built the venv, and any other copied x86-64 binary stops the rebuild. Compared with the originals: same package list (`uv pip freeze`), same owners and modes under `/app`, same user, Python and Dagster version, command and port.
- Dagster's own image (`dagster/dagster-celery-k8s`, webserver and daemon) installs unpinned packages, so [dagster.Dockerfile](dagster.Dockerfile) installs the versions `uv pip freeze` lists in the official image (182 packages for 1.12.8) on the arm64 build of the same Python base; `build.sh` checks that the result lists exactly the same.
- The code-location pods start the image with `args` only. The policy moves the first word into `command` (`argcmd` in [native-images.yaml](native-images.yaml)), so the vault webhook doesn't need the registry to find the entrypoint.

Base tags in `rebase_args` are pinned to what the official image was built on: update them when Simpl bumps an image (`rebase.py` stops if they no longer match).

## Publish a new version (maintainer)

After a Simpl version bump in `native-images.yaml`: rebuild, run the lab tests, then publish.

```bash
gh auth token | docker login ghcr.io -u <your GitHub user> --password-stdin
local-lab/native/push-ghcr.sh
```

[push-ghcr.sh](push-ghcr.sh) pushes every local `simpl-local/*` arm64 image (or the ones you name), labelled with the repository as its source. **A package pushed for the first time is private**: switch it to public once under its *Package settings → Change visibility* on GitHub. Update the table above.

## Not covered

Not rebuilt: the front ends' init containers (they only copy files and exit; Dagster's init containers, busybox, postgres and vault-env, already run on arm64) and the third-party images that already ship for arm64. The image scan ([../scan-images.sh](../scan-images.sh)) checks the official amd64 images, not these copies.
