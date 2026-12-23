# ZQ Platform 一体机镜像

把管理端、移动端 H5、FastAPI、PostgreSQL、Redis、MinIO、Qdrant、Elasticsearch 打进 **一个镜像**。别人装好 Docker 后，一条命令即可使用。

OnlyOffice 不在镜像内。需要在线编辑 Word/Excel 时，再挂官方 Document Server 容器，见下文。

## 访问地址

| 入口 | 地址 |
|------|------|
| 管理端 | http://服务器IP 或 http://localhost |
| 移动端 H5 | http://服务器IP:90 或 http://localhost:90 |
| API | http://服务器IP/basic-api/ |
| Swagger | http://服务器IP/basic-api/docs |

首次启动会自动建库、执行迁移，并导入 `backend-fastapi/db_init.json`。账号以种子数据为准（文档示例一般为 `zhangwei` / `123456`）。

当前产品版本见仓库根目录 [`VERSION`](../../VERSION)（SemVer，现为 **2.1.0**）。改号、打标签、推镜像的完整步骤见 [`RELEASE.md`](../../RELEASE.md)。

接口可查版本：`GET /health`、`GET /`（字段 `version`）。

## 环境要求

- Docker >= 24.0（Docker Compose >= 2.20 可选）
- 内存建议 **4GB** 以上（再开 OnlyOffice 建议 8GB）
- 磁盘建议预留 **15GB**（镜像约 5–6GB，加上数据卷）

## 别人怎么装（只有镜像）

把 `zq-platform:latest` 交给对方后：

```bash
# 若收到的是 tar 包
docker load -i zq-platform.tar

docker run -d --name zq-platform \
  -p 80:80 \
  -p 90:90 \
  -v zq-data:/data \
  --restart unless-stopped \
  zq-platform:latest
```

等 1–3 分钟（首次会建库并导入种子）。浏览器打开 http://服务器IP 即可。

**生产必须挂 `-v`。** 不挂 volume 时容器一删，库和上传文件都会丢。

## 本仓库构建与启动

在项目根目录：

```bash
# 构建并启动
docker compose -f docker-compose.all-in-one.yml up -d --build

# 只构建
docker build -f docker/all-in-one/Dockerfile -t zq-platform:latest .

# 查看日志
docker logs -f zq-platform

# 停止
docker compose -f docker-compose.all-in-one.yml down
```

导出给离线环境：

```bash
docker save zq-platform:latest -o zq-platform.tar
```

## 推送到 Docker Hub

镜像本地名是 `zq-platform:latest`。Docker Hub 要求写成 `用户名/仓库:标签`。

```bash
# 1. 登录（按提示输入密码或 Access Token）
docker login

# 2. 打上仓库标签
docker tag zq-platform:latest jiangzhikj/zq-platform:latest
docker tag zq-platform:latest jiangzhikj/zq-platform:v2.1.0

# 3. 推送（镜像约 5–6GB，视网速可能要较长时间）
docker push jiangzhikj/zq-platform:latest
docker push jiangzhikj/zq-platform:v2.1.0
```

仓库若不存在，第一次 `push` 时 Docker Hub 会自动创建（需已登录对应账号）。建议同时推 `latest` 和一个版本号，方便回滚。

别人安装：

```bash
docker pull jiangzhikj/zq-platform:v2.1.0

docker run -d --name zq-platform \
  -p 80:80 -p 90:90 \
  -v zq-data:/data \
  --restart unless-stopped \
  jiangzhikj/zq-platform:v2.1.0
```

注意：

- 免费账号对匿名 `pull` 有次数限制；给客户用时让他们 `docker login`，或把仓库设为公开。
- 不要把含真实密码的 `.env` 打进镜像。JWT 会在首次启动写入 `/data/secrets.env`，与镜像无关。
- 推送前确认本机就是要发布的那一版：`docker images zq-platform`

## 国内分发（不推荐直接用 Docker Hub）

镜像约 5–6GB，Docker Hub 在国内上传、下载都很容易超时。更稳妥的三种方式：

### 1. 打成 tar（给少数客户 / 内网，最省事）

```bash
# 本机导出（可用 gzip 减小体积）
docker save zq-platform:latest | gzip > zq-platform.tar.gz

# 对方机器导入
gzip -dc zq-platform.tar.gz | docker load
docker run -d --name zq-platform \
  -p 80:80 -p 90:90 \
  -v zq-data:/data \
  --restart unless-stopped \
  zq-platform:latest
```

文件放到网盘、U 盘或内网即可，不依赖任何公共仓库。

### 2. 阿里云容器镜像服务 ACR（要给很多人在线 pull，首选）

个人版免费。控制台创建「个人实例」，地域选离用户近的（如 `cn-hangzhou`），命名空间例如 `zq-platform`。

```bash
# 登录（用户名是阿里云账号，密码用控制台里的镜像固定密码）
docker login --username=你的阿里云账号 registry.cn-hangzhou.aliyuncs.com

docker tag zq-platform:latest \
  registry.cn-hangzhou.aliyuncs.com/你的命名空间/zq-platform:1.0.0

docker push registry.cn-hangzhou.aliyuncs.com/你的命名空间/zq-platform:1.0.0
```

别人安装：

```bash
docker pull registry.cn-hangzhou.aliyuncs.com/你的命名空间/zq-platform:1.0.0

docker run -d --name zq-platform \
  -p 80:80 -p 90:90 \
  -v zq-data:/data \
  --restart unless-stopped \
  registry.cn-hangzhou.aliyuncs.com/你的命名空间/zq-platform:1.0.0
```

腾讯云 TCR、华为云 SWR 用法相同，只是仓库地址不同。

### 3. 自建 Harbor（公司内网）

有自己的服务器时，用 Harbor 当私有仓库，内网 `push` / `pull`，不走公网。

---

不要只给 Docker Hub 配「国内镜像加速」当分发方案：加速一般只加快 **pull 官方基础镜像**，对你自己推上去的 5GB+ 大包帮助有限，而且公共加速经常失效。

## 镜像里有什么

一个容器，对外只开放 **80**、**90**。其余服务只监听 `127.0.0.1`。

```text
zq-platform:latest
├── nginx        :80   Vue 管理端 + /basic-api + /ws + /minio + /onlyoffice
│                :90   UniApp H5（同样反代 API）
├── uvicorn      :8000 FastAPI（默认 2 workers）
├── postgres     :5432 默认库 zq_platform
├── redis        :6379
├── minio        :9000 对象存储（仅 127.0.0.1，经 /minio 反代）
├── qdrant       :6333 向量检索
└── elasticsearch:9200 全文检索（含 IK 分词）

/data                  唯一数据盘
├── postgres/
├── redis/
├── minio/             上传文件（默认存储）
├── qdrant/
├── elasticsearch/
├── storage/           仅 FILE_STORAGE_TYPE=local 时使用
└── secrets.env        JWT 与 MinIO 密钥
```

启动顺序：准备 `/data` → 拉起基础设施 → 等端口就绪 → `alembic upgrade head` → 用户表为空则导入 `db_init.json` → 启动 FastAPI。

## 常用环境变量

均可在 `docker run -e` 或 compose 的 `environment` 里覆盖。

| 变量 | 默认 | 说明 |
|------|------|------|
| `DB_PASSWORD` | `zqplatform` | PostgreSQL 密码（仅容器内访问） |
| `REDIS_PASSWORD` | `zqplatform` | Redis 密码 |
| `FILE_STORAGE_TYPE` | `minio` | 文件存储。可改回 `local`（目录 `/data/storage`） |
| `MINIO_ACCESS_KEY` | `zqplatform` | MinIO 用户，写入 `/data/secrets.env` |
| `MINIO_SECRET_KEY` | `zqplatform` | MinIO 密码，至少 8 位 |
| `MINIO_BUCKET_NAME` | `zq-platform` | 存储桶，首次启动自动创建 |
| `JWT_SECRET_KEY` | 首次自动生成并写入 `/data/secrets.env` | 已有 secrets 时重启沿用 |
| `UVICORN_WORKERS` | `2` | FastAPI worker 数 |
| `ES_JAVA_OPTS` | `-Xms256m -Xmx512m` | ES 堆内存 |
| `TIMEZONE` | `Asia/Shanghai` | 时区 |
| `WEB_PORT` | `80` | 管理端宿主机端口（仅 compose） |
| `ONLYOFFICE_ENABLED` | `false` | 是否启用在线文档 |
| `ONLYOFFICE_JWT_SECRET` | `onlyoffice-jwt-secret-change-me` | 须与 OnlyOffice 容器一致 |

改密码或密钥示例：

```bash
docker run -d --name zq-platform \
  -p 80:80 -p 90:90 \
  -v zq-data:/data \
  -e DB_PASSWORD=自己的库密码 \
  -e JWT_SECRET_KEY=自己的密钥 \
  --restart unless-stopped \
  zq-platform:latest
```

`DB_PASSWORD` 只在 **第一次 initdb** 时生效。已经有数据的 volume 不会改库密码。

## 数据、备份、升级

数据只认 `/data`。换镜像、删容器，只要 volume 还在，库和文件都在。

```bash
# 备份（停服务更稳妥）
docker run --rm -v zq-platform-aio-data:/data -v ${PWD}:/backup alpine \
  tar czf /backup/zq-data-backup.tgz -C /data .

# 升级：拉/换新镜像后用同一个 volume 再 run
docker compose -f docker-compose.all-in-one.yml up -d
```

升级时入口会再次执行 `alembic upgrade head`。已有用户则跳过种子导入。

从早期「本地磁盘」一体机升上来时：新上传进 MinIO（`/data/minio`）。此前写在 `/data/storage` 且记录为 `local` 的文件，下载可能对不上，需要重新上传，或启动时加 `-e FILE_STORAGE_TYPE=local` 暂时沿用旧存储。

完全清空（不可恢复）：

```bash
docker compose -f docker-compose.all-in-one.yml down -v
```

## 可选：OnlyOffice 在线编辑

镜像内已预留 `/onlyoffice/` 反代。OnlyOffice 未启动时，管理端其余功能不受影响。

1. 一体机和 OnlyOffice 必须在同一 Docker 网络，OnlyOffice 容器名必须是 `onlyoffice`。
2. 两边 `JWT_SECRET` 必须一致。
3. 宿主机建议再留约 4GB 内存。浏览器只访问 80 端口，不必映射 8088。

```bash
docker network create zq-net

docker run -d --name zq-platform --network zq-net \
  -p 80:80 -p 90:90 \
  -v zq-data:/data \
  -e ONLYOFFICE_ENABLED=true \
  -e ONLYOFFICE_DS_PUBLIC_URL=same-origin \
  -e ONLYOFFICE_DS_INTERNAL_URL=http://onlyoffice \
  -e ONLYOFFICE_CALLBACK_BASE_URL=http://zq-platform:8000 \
  -e ONLYOFFICE_JWT_SECRET=换成你自己的密钥 \
  --restart unless-stopped \
  zq-platform:latest

docker run -d --name onlyoffice --network zq-net \
  -e JWT_ENABLED=true \
  -e JWT_SECRET=换成你自己的密钥 \
  -e JWT_HEADER=Authorization \
  -v onlyoffice-data:/var/www/onlyoffice/Data \
  --restart unless-stopped \
  onlyoffice/documentserver:9.4.0.1
```

若一体机已用 compose 启动，网络名一般是 `zq-platform-aio_default`，把 `--network` 改成该名称即可。

## 常用运维命令

```bash
# 进程状态
docker exec zq-platform supervisorctl status

# 看日志
docker logs -f zq-platform

# 进容器
docker exec -it zq-platform bash
```

| 现象 | 处理 |
|------|------|
| 打开 80 是旧站点或端口占用 | 停掉占用 80 的容器或改 `WEB_PORT` |
| 首次打开很慢 | 正常。在等 Postgres / ES 就绪、迁移和导入种子，可看 `docker logs -f zq-platform` |
| 知识库向量不可用 | 确认 `supervisorctl status` 里 `qdrant` 为 RUNNING |
| 上传文件失败 | 确认 `minio` 为 RUNNING；`supervisorctl tail minio` |
| 页面 502 | 等 backend 起来；`supervisorctl status backend` |
| 重启后数据没了 | 启动时没有挂 `/data` volume |

## 和多容器 Compose 的关系

| 方式 | 文件 | 说明 |
|------|------|------|
| **一体机（本文）** | `docker-compose.all-in-one.yml` | 一个自建镜像，开箱即用 |
| 全量拆分 | `docker-compose.yml` | Postgres / Redis / 业务各一个容器 |
| 生产拆分 | `docker-compose.prod.yml` | 连接外部库和 Redis |

两套可以并存于仓库，不要同时占用本机 80/90。
