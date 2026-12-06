# Native arm64 images for the local lab (Apple Silicon)

Simpl publishes its images for amd64 only (finding L1), so on an Apple Silicon Mac they run under Rosetta. The images here are the **same official Simpl jars** on the arm64 build of the same Java base image (`eclipse-temurin:21…-jdk-alpine`). They use about 27 % less memory per service and start about twice as fast ([OPTIMIZATIONS.md](../../performance-tuning.md#native-arm64-images-instead-of-rosetta-6-dec-2026)).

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

Nothing else is in them: no passwords, certificates or lab state. Each image only adds the official jar (or the providers) to a stock base image.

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

Note: on a fresh install, [01-prerequisites.sh](../01-prerequisites.sh) still builds the images itself with `build.sh` (on Apple Silicon). Building is equivalent; pulling saves downloading the ten amd64 originals (about 0.5 GB each) and the build time.

## Build them yourself

```bash
local-lab/native/build.sh                 # every image in native-images.yaml; skips images with another layout
local-lab/keycloak-optimized/build.sh     # the optimised Keycloak
```

`build.sh` checks each official image's layout first (Temurin 21 on Alpine, `java -jar /app.jar` or the catalogue's `/fc-service-server.jar`) and skips the ones that don't match.

## Publish a new version (maintainer)

After a Simpl version bump in `native-images.yaml`: rebuild, run the lab tests, then publish.

```bash
gh auth token | docker login ghcr.io -u <your GitHub user> --password-stdin
local-lab/native/push-ghcr.sh
```

[push-ghcr.sh](push-ghcr.sh) pushes every local `simpl-local/*` arm64 image (or the ones you name), labelled with the repository as its source. **A package pushed for the first time is private**: switch it to public once under its *Package settings → Change visibility* on GitHub. Update the table above.

## Not covered

EJBCA (WildFly, amd64), the front ends (nginx), Dagster (Python with native wheels) and the paused data services without a known layout still run on the official amd64 images under Rosetta. The image scan ([../scan-images.sh](../scan-images.sh)) checks the official amd64 images, not these copies.
