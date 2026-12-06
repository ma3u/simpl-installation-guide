# LAB: the same Simpl jar on an arm64 Java base, so it runs natively on Apple Silicon instead of under Rosetta.
# Simpl publishes amd64-only images (FINDINGS L1); the jar itself is CPU-independent.
ARG SRC
ARG BASE=eclipse-temurin:21.0.13_9-jdk-alpine
FROM --platform=linux/amd64 ${SRC} AS src
FROM ${BASE}
RUN adduser -S -u 1001 1001
COPY --from=src --chown=1001 /app.jar /app.jar
USER 1001
ENTRYPOINT ["java", "-jar", "/app.jar"]
