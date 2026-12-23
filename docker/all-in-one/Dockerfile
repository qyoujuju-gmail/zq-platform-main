# ZQ Platform all-in-one: Nginx + FastAPI + PostgreSQL + Redis + MinIO + Qdrant + Elasticsearch
# Build: docker build -f docker/all-in-one/Dockerfile -t zq-platform:latest .

FROM node:20-alpine AS web-builder

ARG APP_VERSION=2.1.0
ARG VITE_GLOB_API_URL=/basic-api
ARG VITE_APP_TITLE=ZQ-Platform
ARG VITE_APP_NAMESPACE=vben-web-ele

ENV VITE_GLOB_API_URL=$VITE_GLOB_API_URL \
    VITE_APP_TITLE=$VITE_APP_TITLE \
    VITE_APP_NAMESPACE=$VITE_APP_NAMESPACE \
    VITE_APP_VERSION=$APP_VERSION \
    NODE_OPTIONS=--max-old-space-size=8192

WORKDIR /app
RUN npm install -g pnpm@9 --registry=https://registry.npmmirror.com
COPY web/ .
RUN pnpm install --frozen-lockfile --prefer-offline \
    && pnpm run build --filter=@vben/web-ele

FROM python:3.12-slim AS backend-builder

RUN sed -i 's/deb.debian.org/mirrors.aliyun.com/g' /etc/apt/sources.list.d/debian.sources 2>/dev/null || \
    sed -i 's/deb.debian.org/mirrors.aliyun.com/g' /etc/apt/sources.list && \
    sed -i 's/security.debian.org/mirrors.aliyun.com/g' /etc/apt/sources.list 2>/dev/null; \
    pip config set global.index-url https://mirrors.aliyun.com/pypi/simple/

WORKDIR /app
RUN apt-get update && apt-get install -y --no-install-recommends \
    gcc libpq-dev default-libmysqlclient-dev unixodbc-dev \
    && rm -rf /var/lib/apt/lists/*

COPY backend-fastapi/requirements.txt .
RUN pip install --no-cache-dir --user -r requirements.txt

FROM qdrant/qdrant:v1.12.1 AS qdrant

FROM elasticsearch:8.15.0 AS elasticsearch
USER root
WORKDIR /usr/share/elasticsearch
RUN bin/elasticsearch-plugin install --batch \
    https://get.infini.cloud/elasticsearch/analysis-ik/8.15.0

FROM python:3.12-slim

ENV DEBIAN_FRONTEND=noninteractive \
    LANG=C.UTF-8 \
    LC_ALL=C.UTF-8 \
    PATH=/root/.local/bin:$PATH \
    PYTHONPATH=/app \
    ENV=prod \
    ES_HOME=/opt/elasticsearch \
    ES_JAVA_HOME=/opt/elasticsearch/jdk

RUN sed -i 's/deb.debian.org/mirrors.aliyun.com/g' /etc/apt/sources.list.d/debian.sources 2>/dev/null || \
    sed -i 's/deb.debian.org/mirrors.aliyun.com/g' /etc/apt/sources.list && \
    sed -i 's/security.debian.org/mirrors.aliyun.com/g' /etc/apt/sources.list 2>/dev/null; \
    pip config set global.index-url https://mirrors.aliyun.com/pypi/simple/

# Reserve uid 1000 for Elasticsearch (official image layout)
RUN groupadd -f -g 0 root && \
    useradd -u 1000 -g 0 -M -d /opt/elasticsearch -s /bin/bash elasticsearch || true

# Prevent apt from starting services during install
RUN printf '#!/bin/sh\nexit 101\n' > /usr/sbin/policy-rc.d && chmod +x /usr/sbin/policy-rc.d

RUN apt-get update && apt-get install -y --no-install-recommends \
    bash curl ca-certificates \
    nginx \
    supervisor \
    postgresql postgresql-contrib \
    redis-server \
    libunwind8 \
    libpq5 \
    default-libmysqlclient-dev \
    unixodbc \
    libpango-1.0-0 \
    libpangocairo-1.0-0 \
    libgdk-pixbuf-2.0-0 \
    libcairo2 \
    shared-mime-info \
    fonts-noto-cjk \
    fonts-wqy-zenhei \
    fonts-wqy-microhei \
    && (apt-get install -y --no-install-recommends libffi-dev || true) \
    && rm -rf /var/lib/apt/lists/* \
    && fc-cache -fv \
    && rm -f /etc/nginx/sites-enabled/default /etc/nginx/conf.d/default.conf

RUN curl -fsSL -o /usr/local/bin/minio \
      https://dl.min.io/server/minio/release/linux-amd64/archive/minio.RELEASE.2024-11-07T00-52-20Z \
    && chmod +x /usr/local/bin/minio \
    && minio --version

ARG APP_VERSION=2.1.0
ENV APP_VERSION=${APP_VERSION}
LABEL org.opencontainers.image.title="ZQ Platform" \
      org.opencontainers.image.version="${APP_VERSION}"

WORKDIR /app

COPY --from=backend-builder /root/.local /root/.local
COPY --from=qdrant /qdrant /opt/qdrant
COPY --from=elasticsearch /usr/share/elasticsearch /opt/elasticsearch
COPY --from=web-builder /app/apps/web-ele/dist /usr/share/nginx/html

COPY backend-fastapi/ .
COPY VERSION /app/VERSION
COPY VERSION /VERSION

COPY docker/backend/wait-for-it.sh /wait-for-it.sh
COPY docker/all-in-one/entrypoint.sh /entrypoint.sh
COPY docker/all-in-one/start-postgres.sh /start-postgres.sh
COPY docker/all-in-one/start-redis.sh /start-redis.sh
COPY docker/all-in-one/start-minio.sh /start-minio.sh
COPY docker/all-in-one/start-qdrant.sh /start-qdrant.sh
COPY docker/all-in-one/start-elasticsearch.sh /start-elasticsearch.sh
COPY docker/all-in-one/start-backend.sh /start-backend.sh
COPY docker/all-in-one/supervisord.conf /etc/supervisor/supervisord.conf
COPY docker/all-in-one/nginx.conf /etc/nginx/nginx.conf
COPY docker/all-in-one/conf.d/ /etc/nginx/conf.d/
COPY docker/all-in-one/elasticsearch.yml /opt/elasticsearch/config/elasticsearch.yml

RUN sed -i 's/\r$//' /entrypoint.sh /wait-for-it.sh \
      /start-postgres.sh /start-redis.sh /start-minio.sh /start-qdrant.sh \
      /start-elasticsearch.sh /start-backend.sh && \
    chmod +x /entrypoint.sh /wait-for-it.sh /usr/local/bin/minio \
      /start-postgres.sh /start-redis.sh /start-minio.sh /start-qdrant.sh \
      /start-elasticsearch.sh /start-backend.sh && \
    mkdir -p /app/env /data /var/log/supervisor && \
    echo "" > /app/env/prod.env && \
    chown -R elasticsearch:root /opt/elasticsearch && \
    nginx -t

EXPOSE 80 90

HEALTHCHECK --interval=15s --timeout=5s --start-period=300s --retries=20 \
    CMD curl -sf http://127.0.0.1/ || exit 1

ENTRYPOINT ["/bin/bash", "/entrypoint.sh"]
