# 发布说明

本文是发版清单。一体机怎么装、怎么用，见 [docker/all-in-one/README.md](docker/all-in-one/README.md)。

## 版本规则

产品版本用 [SemVer](https://semver.org/lang/zh-CN/)：`主版本.次版本.修订号`，例如 `2.1.0`。

| 变更 | 怎么升 |
|------|--------|
| 不兼容的接口或数据升级 | 主版本 `2.1.0` → `3.0.0` |
| 向下兼容的功能 | 次版本 `2.1.0` → `2.2.0` |
| 向下兼容的缺陷修复 | 修订号 `2.1.0` → `2.1.1` |

约定：

- 仓库文件、接口字段、环境变量：**不带 `v`**（`2.2.0`）
- Git 标签、Docker 镜像标签：**带 `v`**（`v2.2.0`）
- `latest` 始终指向当前这一版

唯一来源是根目录 [`VERSION`](VERSION)。后端 `APP_VERSION`、`GET /health`、Swagger 会读它。

## 发版改哪些文件

下面以升到 **2.2.0** 为例。把 `2.2.0` 换成实际号码即可。

### 必须改

| 文件 | 改什么 |
|------|--------|
| [`VERSION`](VERSION) | 整文件改成一行 `2.2.0` |
| [`web/apps/web-ele/package.json`](web/apps/web-ele/package.json) | `"version": "2.2.0"`（关于页用这个） |
| [`CHANGELOG.md`](CHANGELOG.md) | 顶部新增 `## 2.2.0`，写清用户能感知的变化 |

### 文档建议改

| 文件 | 改什么 |
|------|--------|
| [`README.md`](README.md) | 版本徽章 `v2.1.0` → `v2.2.0` |
| [`docker/all-in-one/README.md`](docker/all-in-one/README.md) | 文中的示例标签 `v2.1.0` |

Compose 里的 `${APP_VERSION:-2.1.0}` 只是默认值。构建时会读 `VERSION`，不改也能发。想避免文档和默认值脱节，可一并改成新号。

### 不要改

- `web/` 下其它 `package.json` 的 `5.5.9`（Vben 框架包，不是产品版本）
- `backend-fastapi/main.py`、`app/config.py` 的读取逻辑
- MCP 协议号、`FORMAT_VERSION`、`EXPORT_VERSION`（协议/格式版本）

改完 `web-ele` 的 `version` 后，浏览器本地偏好的存储 key 会变，用户可能要重新设一次界面偏好。这是预期行为。

## 发布步骤

在仓库根目录操作。Windows 上查接口用 `curl.exe`，不要用 PowerShell 的 `curl` 别名。

### 1. 改版本并提交

按上一节改文件，确认工作区没有把 `.env`、密钥打进去。

```bash
git add VERSION CHANGELOG.md README.md \
  web/apps/web-ele/package.json \
  docker/all-in-one/README.md
git commit -m "chore: release 2.2.0"
git tag v2.2.0
```

### 2. 构建一体机镜像

机器建议 16GB 内存。构建大约 5–6GB。

```bash
docker build -f docker/all-in-one/Dockerfile -t zq-platform:latest --build-arg APP_VERSION=2.2.0 .
```

或：

```bash
set APP_VERSION=2.2.0
docker compose -f docker-compose.all-in-one.yml up -d --build
```

### 3. 验收

等容器 healthy（首次约 1–3 分钟），再查：

```bash
curl.exe -s http://localhost/basic-api/health
curl.exe -s http://localhost/basic-api/
```

应看到 `"version": "2.2.0"`。再打开：

- 管理端 http://localhost → 关于页版本为 `2.2.0`
- 移动端 http://localhost:90
- Swagger http://localhost/basic-api/docs 标题版本为 `2.2.0`

### 4. 打标签并分发

**Docker Hub**（账号 `jiangzhikj`）：

```bash
docker login
docker tag zq-platform:latest jiangzhikj/zq-platform:latest
docker tag zq-platform:latest jiangzhikj/zq-platform:v2.2.0
docker push jiangzhikj/zq-platform:v2.2.0
docker push jiangzhikj/zq-platform:latest
```

推送前确认本机就是刚构建的那一版：`docker images zq-platform`。`latest` 务必在版本标签之后推，避免 Hub 上 latest 还是旧摘要。

**国内 / 离线**：不要只依赖 Docker Hub。打 tar 或推阿里云 ACR，命令见 [一体机 README「国内分发」](docker/all-in-one/README.md#国内分发不推荐直接用-docker-hub)。ACR 标签同样用 `v2.2.0`。

```bash
docker save zq-platform:latest | gzip > zq-platform-v2.2.0.tar.gz
```

### 5. 推代码与标签

```bash
git push origin HEAD
git push origin v2.2.0
```

## 别人怎么装这一版

```bash
docker pull jiangzhikj/zq-platform:v2.2.0

docker run -d --name zq-platform \
  -p 80:80 -p 90:90 \
  -v zq-data:/data \
  --restart unless-stopped \
  jiangzhikj/zq-platform:v2.2.0
```

已有数据卷时，换镜像会再跑 `alembic upgrade head`，**不会**重复导入种子。升级前建议备份 `/data`，见 [一体机 README「数据、备份、升级」](docker/all-in-one/README.md#数据备份升级)。

## 发布后核对

- [ ] `VERSION`、关于页、`GET /health`、镜像标签四者一致
- [ ] `CHANGELOG.md` 已写本版说明
- [ ] Hub / ACR / tar 至少有一种可被别人拿到
- [ ] Git 标签 `vX.Y.Z` 已推送
- [ ] 没有把含真实密码的 `.env` 打进镜像或提交进仓库
