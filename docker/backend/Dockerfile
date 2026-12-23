# =============================================================================
# ZQ Platform Backend
#
# 达梦版本矩阵（INSTALL_DAMENG=1 时）：
#   容器基础镜像 : python:3.12-slim（Debian bookworm / trixie，amd64）
#   DM8 客户端   : 默认 CentOS7 x86_64；Ubuntu 宿主机可改 DM8_CLIENT_URL 为 Ubuntu22 包
#   dmPython     : PyPI 2.5.32 wheel（勿 patch libdmdpi）
#   dmAsync      : PyPI；LD=dmpython.libs + dmssl + $DM_HOME/bin
#   dmSQLAlchemy : >=2.0.12
#
# 远程达梦实例建议 DM8 2024+；若握手失败可改 build-arg DM8_CLIENT_URL 对齐服务端版本。
# =============================================================================

FROM python:3.12-slim AS dameng-client

ARG INSTALL_DAMENG=0
ARG DM_HOME=/opt/dmdbms
ARG DMPYTHON_VERSION=2.5.32
ARG DM8_CLIENT_URL=https://download.dameng.com/eco/adapter/DM8/202512/dm8_20251208_x86_CentOS7_64.zip

COPY docker/dameng/auto_install_client.xml /tmp/dm8/auto_install_client.xml
COPY docker/dameng/install-debian-deps.sh /tmp/dm8/install-debian-deps.sh
COPY docker/dameng/install_python_drivers.sh /tmp/dm8/install_python_drivers.sh

RUN mkdir -p "${DM_HOME}" /root/.local && \
    if [ "${INSTALL_DAMENG}" != "1" ]; then \
      echo "skip DM8 client (INSTALL_DAMENG=${INSTALL_DAMENG})"; \
      exit 0; \
    fi && \
    sed -i 's/deb.debian.org/mirrors.aliyun.com/g' /etc/apt/sources.list.d/debian.sources 2>/dev/null || \
    sed -i 's/deb.debian.org/mirrors.aliyun.com/g' /etc/apt/sources.list && \
    sed -i 's/security.debian.org/mirrors.aliyun.com/g' /etc/apt/sources.list 2>/dev/null; \
    sh /tmp/dm8/install-debian-deps.sh && \
    cd /tmp/dm8 && \
    wget -q -O dm8.zip "${DM8_CLIENT_URL}" && \
    unzip -q dm8.zip && \
    ISO="$(ls dm8_*.iso | head -1)" && \
    bsdtar -xf "${ISO}" && \
    chmod +x DMInstall.bin && \
    groupadd -r dinstall 2>/dev/null || true && \
    useradd -m -g dinstall -d /home/dmdba -s /bin/bash dmdba && \
    chown -R dmdba:dinstall "${DM_HOME}" /tmp/dm8 /home/dmdba && \
    export LANG=en_US.UTF-8 && \
    su dmdba -s /bin/bash -c "cd /tmp/dm8 && ./DMInstall.bin -q /tmp/dm8/auto_install_client.xml" && \
    if [ -f "${DM_HOME}/script/root/root_installer.sh" ]; then \
      "${DM_HOME}/script/root/root_installer.sh" || true; \
    fi && \
    test -f "${DM_HOME}/drivers/dpi/libdmdpi.so" -o -f "${DM_HOME}/bin/libdmdpi.so" && \
    DMPYTHON_VERSION="${DMPYTHON_VERSION:-2.5.32}" sh /tmp/dm8/install_python_drivers.sh && \
    rm -rf /tmp/dm8 && \
    echo "DM8 client OK: ${DM_HOME} (from ${DM8_CLIENT_URL})"

FROM python:3.12-slim AS builder

ARG INSTALL_DAMENG=0
ARG DMPYTHON_VERSION=2.5.32

RUN sed -i 's/deb.debian.org/mirrors.aliyun.com/g' /etc/apt/sources.list.d/debian.sources 2>/dev/null || \
    sed -i 's/deb.debian.org/mirrors.aliyun.com/g' /etc/apt/sources.list && \
    sed -i 's/security.debian.org/mirrors.aliyun.com/g' /etc/apt/sources.list 2>/dev/null; \
    true

RUN pip config set global.index-url https://mirrors.aliyun.com/pypi/simple/

WORKDIR /app

RUN apt-get update && apt-get install -y --no-install-recommends \
    gcc \
    libpq-dev \
    default-libmysqlclient-dev \
    unixodbc-dev \
    && rm -rf /var/lib/apt/lists/*

COPY backend-fastapi/requirements.txt .
RUN pip install --no-cache-dir --user -r requirements.txt

FROM python:3.12-slim

ARG INSTALL_DAMENG=0
ARG DM_HOME=/opt/dmdbms
ARG DMPYTHON_VERSION=2.5.32

RUN sed -i 's/deb.debian.org/mirrors.aliyun.com/g' /etc/apt/sources.list.d/debian.sources 2>/dev/null || \
    sed -i 's/deb.debian.org/mirrors.aliyun.com/g' /etc/apt/sources.list && \
    sed -i 's/security.debian.org/mirrors.aliyun.com/g' /etc/apt/sources.list 2>/dev/null; \
    true

RUN pip config set global.index-url https://mirrors.aliyun.com/pypi/simple/

WORKDIR /app

RUN apt-get update && apt-get install -y --no-install-recommends \
    bash \
    curl \
    gnupg \
    ca-certificates \
    && curl -fsSL https://packages.microsoft.com/keys/microsoft.asc | gpg --dearmor -o /usr/share/keyrings/microsoft-prod.gpg \
    && curl -fsSL https://packages.microsoft.com/config/debian/12/prod.list -o /etc/apt/sources.list.d/mssql-release.list \
    && apt-get update && ACCEPT_EULA=Y apt-get install -y --no-install-recommends \
    libpq-dev \
    default-libmysqlclient-dev \
    unixodbc \
    msodbcsql18 \
    libpango-1.0-0 \
    libpangocairo-1.0-0 \
    libgdk-pixbuf-2.0-0 \
    libffi-dev \
    libcairo2 \
    shared-mime-info \
    fonts-noto-cjk \
    fonts-wqy-zenhei \
    fonts-wqy-microhei \
    libncurses6 \
    && (apt-get install -y --no-install-recommends libaio1t64 2>/dev/null \
        || apt-get install -y --no-install-recommends libaio1) \
    && (apt-get install -y --no-install-recommends libssl3t64 2>/dev/null \
        || apt-get install -y --no-install-recommends libssl3) \
    && rm -rf /var/lib/apt/lists/* \
    && fc-cache -fv

COPY --from=dameng-client ${DM_HOME} ${DM_HOME}
COPY --from=builder /root/.local /root/.local
RUN if [ "${INSTALL_DAMENG}" = "1" ]; then \
      PY_SITE="/root/.local/lib/python3.12/site-packages" && \
      pip install --no-cache-dir --user \
        "dmpython==${DMPYTHON_VERSION}" \
        dmAsync \
        "dmsqlalchemy>=2.0.12" \
        async_timeout && \
      export LD_LIBRARY_PATH="${PY_SITE}/dmpython.libs:${PY_SITE}/dmssl:${DM_HOME}/bin" && \
      python -c "import dmPython, dmAsync; from dmSQLAlchemy import dmasync; print('dameng drivers OK')"; \
    fi

ENV PATH=/root/.local/bin:$PATH \
    PYTHONPATH=/app \
    INSTALL_DAMENG=${INSTALL_DAMENG} \
    DM_HOME=${DM_HOME} \
    DMPYTHON_VERSION=${DMPYTHON_VERSION} \
    DMDRIVER_SOURCE=pypi \
    DAMENG_LD_MODE=pypi \
    PY_SITE=/root/.local/lib/python3.12/site-packages

COPY backend-fastapi/ .
COPY VERSION /app/VERSION

ARG APP_VERSION=2.1.0
ENV APP_VERSION=${APP_VERSION}
LABEL org.opencontainers.image.title="ZQ Platform Backend" \
      org.opencontainers.image.version="${APP_VERSION}"

COPY docker/backend/entrypoint.sh /entrypoint.sh
COPY docker/backend/wait-for-it.sh /wait-for-it.sh
COPY docker/dameng/ld_library_path.sh /ld_library_path.sh
# 去除 Windows CRLF，避免 exec /entrypoint.sh: no such file or directory
RUN sed -i 's/\r$//' /entrypoint.sh /wait-for-it.sh /ld_library_path.sh && \
    chmod +x /entrypoint.sh /wait-for-it.sh /ld_library_path.sh

RUN mkdir -p /app/env && echo "" > /app/env/prod.env

EXPOSE 8000

ENTRYPOINT ["/bin/bash", "/entrypoint.sh"]
