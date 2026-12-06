# LAB: the federated catalogue (catalogue-be) jar on an arm64 Java base; same layout as the official image
# (user dockerUser 8877, writable /files, /fc-service-server.jar). See Dockerfile for the other back ends.
ARG SRC
ARG BASE=eclipse-temurin:21.0.13_9-jdk-alpine
FROM --platform=linux/amd64 ${SRC} AS src
FROM ${BASE}
COPY --from=src /fc-service-server.jar /fc-service-server.jar
RUN mkdir /files && chmod 775 /files && adduser -u 8877 -D dockerUser && chown -R dockerUser:dockerUser /files
USER dockerUser
ENTRYPOINT ["java", "-jar", "/fc-service-server.jar"]
