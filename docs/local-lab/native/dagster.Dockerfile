# LAB: Dagster's own image (dagster/dagster-celery-k8s, Dagster webserver and daemon) for arm64: Dagster publishes
# arm64 builds only from 1.13.23 on. Same Python base (python:<version>-slim-<Debian codename> of the official
# image) and the exact package versions installed in the official amd64 image (build.sh freezes them into
# requirements.txt), installed the same way (uv pip into the system Python).
ARG BASE
FROM --platform=linux/arm64 ${BASE}
ARG UV SRC
COPY requirements.txt /tmp/requirements.txt
RUN pip install -U "uv==${UV}" && python -m uv pip install --system --no-cache -r /tmp/requirements.txt && rm /tmp/requirements.txt
LABEL simpl.native.source="${SRC}"
CMD ["python3"]
