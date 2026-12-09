# Upstream patches: JDK 25 for the tier-2 path (hybrid ML-KEM between participants)

This is step 1 of the post-quantum plan: roadmap step B1 in [PQC-ROADMAP.md](../PQC-ROADMAP.md), and issue [#85](https://github.com/ma3u/simpl-installation-guide/issues/85) with the reasons and the plan. Filed upstream as [tier-2-gateway#2](https://code.europa.eu/simpl/simpl-open/security/access-control-and-trust/supporting-security-services/gateway/tier-2-gateway/-/issues/2).

From JDK 25.0.5, Java offers and accepts the hybrid post-quantum key exchange X25519MLKEM768 by default. These two patches move the mTLS server (tier-2 gateway) and its client (authentication provider) to JDK 25. With both changed, the mTLS between participants is protected against "harvest now, decrypt later".

| Patch | Repository, base branch | Change |
|---|---|---|
| [tier-2-gateway](tier-2-gateway__jdk25-hybrid-mlkem.patch) | `security/access-control-and-trust/supporting-security-services/gateway/tier-2-gateway`, `develop` (`5eee45a`, 1 Dec 2026) | `ARG BASE_IMAGE=dhi.io/eclipse-temurin:21-alpine` → `:25-alpine` |
| [authentication-provider-be](authentication-provider-be__jdk25-hybrid-mlkem.patch) | `security/access-control-and-trust/authentication-provider-federation/authentication-provider/authentication-provider-be`, `develop` (`a4b705e`, 30 Nov 2026) | the same |

`tier-2-proxy` needs no patch: `develop` already uses `dhi.io/amazoncorretto:25-alpine`. Its `main` branch is still on Corretto 24.

## How it was tested

The lab ran the official 3.0.7 jars on `eclipse-temurin:25.0.5_8-jdk-alpine-3.24`, with only the base image changed, as described in [PQC-TIER2-JDK25.md](../PQC-TIER2-JDK25.md).

**Results:**
- tier-2 mTLS between participants: 0 of 34 handshakes hybrid on JDK 21, then 19 of 22 (8 Dec) and 48 of 53 (9 Dec, after a lab restart) on JDK 25. The classical ones all come from the authentication provider we left on JDK 21 as a control.
- 111/111 requests and 225/225 API tests passed every time.
- Memory stayed the same.

**What was not tested:**
- the patched `develop` Dockerfiles. The DHI images on `dhi.io` need a subscription, so the maintainers should confirm that the tag `dhi.io/eclipse-temurin:25-alpine` exists and resolves to JDK 25.0.5 or newer;
- the newer `develop` jars on JDK 25. The services compile for Java 21, so they run unchanged on 25.

## How to submit

The code.europa.eu account is external: it can file issues but can't fork or open merge requests. So the patches are attached here, and the issue is filed upstream as [tier-2-gateway#2](https://code.europa.eu/simpl/simpl-open/security/access-control-and-trust/supporting-security-services/gateway/tier-2-gateway/-/issues/2). To apply a patch on `develop`:

```bash
git apply tier-2-gateway__jdk25-hybrid-mlkem.patch
git commit -a -m "Run on JDK 25 for hybrid post-quantum TLS (X25519MLKEM768)"
```

The commit message is in the patch. The author's email address was removed.
