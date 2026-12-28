# One image for the service and the jobs. It works as any user and with a read-only root file system.
FROM alpine:3.25
RUN apk add --no-cache git py3-psycopg py3-psycopg-c python3
ENV PYTHONDONTWRITEBYTECODE=1 PYTHONUNBUFFERED=1
WORKDIR /app
COPY notebook notebook
# Since 0.6 a service is also told it, in DEVOPS_PLUGIN_VERSION; a job is not
ARG VERSION
ENV PLUGIN_VERSION=$VERSION
USER 65532
ENTRYPOINT ["python3", "-m", "notebook"]
