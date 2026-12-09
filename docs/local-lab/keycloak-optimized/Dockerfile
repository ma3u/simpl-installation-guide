# Optimized Keycloak for Simpl-Open (local lab).
# The Simpl charts start the stock image with `kc.sh start` and download the two custom
# providers in an init container on every start; the fresh files make Keycloak rebuild
# itself (~45 s) each time. Here the providers are baked in and the build runs once,
# so pods start with `kc.sh start --optimized`.
# Build: ./build.sh   (builds for the node's architecture and loads it into kind)
ARG KC_VERSION=26.4
FROM quay.io/keycloak/keycloak:${KC_VERSION} AS builder

# Build-time options, identical to what the Simpl IAA charts set at runtime
# (StatefulSet env + ConfigMap keycloak-env-vars). A mismatch is ignored at runtime.
ENV KC_DB=postgres \
    KC_CACHE=ispn \
    KC_CACHE_STACK=jdbc-ping \
    KC_HTTP_RELATIVE_PATH=/ \
    KC_METRICS_ENABLED=false \
    KC_CACHE_CONFIG_FILE=cache-ispn.xml \
    KC_SPI_CEKMANAGEMENT__RSA1_5__ENABLED=false

# KC_SPI_CEKMANAGEMENT__RSA1_5__ENABLED=false: lab hardening (security/PQC-ROADMAP.md B4). Drops the legacy
# RSA1_5 (RSAES-PKCS1-v1_5) key transport for encrypted tokens; it is no longer offered in the realms' discovery.
# Build-time option, so it lives here and not in the charts' runtime env.

ADD --chown=keycloak:keycloak --chmod=644 \
    https://code.europa.eu/api/v4/projects/2214/packages/maven/eu/europa/ec/simpl/keycloak-authenticator/2.9.2/keycloak-authenticator-2.9.2.jar \
    /opt/keycloak/providers/keycloak-authenticator.jar
ADD --chown=keycloak:keycloak --chmod=644 \
    https://code.europa.eu/api/v4/projects/2218/packages/maven/eu/europa/ec/simpl/eidas-demo-keycloak-extension/0.5.4/eidas-demo-keycloak-extension-0.5.4.jar \
    /opt/keycloak/providers/keycloak-eidas-demo-authenticator.jar

RUN /opt/keycloak/bin/kc.sh build

FROM quay.io/keycloak/keycloak:${KC_VERSION}
COPY --from=builder /opt/keycloak/ /opt/keycloak/
ENV KC_DB=postgres \
    KC_CACHE=ispn \
    KC_CACHE_STACK=jdbc-ping \
    KC_HTTP_RELATIVE_PATH=/ \
    KC_METRICS_ENABLED=false \
    KC_CACHE_CONFIG_FILE=cache-ispn.xml \
    KC_SPI_CEKMANAGEMENT__RSA1_5__ENABLED=false
