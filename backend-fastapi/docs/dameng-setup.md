# 达梦 DM8 部署指南

## 概述

ZQ Platform 支持将达梦 DM8 作为：

1. **平台主库**：`DB_TYPE=dameng`，使用 SQLAlchemy 异步 ORM（`dm+dmAsync://`）
2. **外部业务库**：数据库连接管理 / 在线表单 / 数据库监控

## 环境要求

| 组件 | 版本 |
|------|------|
| DM8 | 建议 2022-12 及以后（支持 `JSON_CONTAINS` 等函数） |
| Python | 3.12+ |
| SQLAlchemy | > 2.0.22 |
| dmSQLAlchemy | >= 2.0.7 |
| dmPython | 随 DM 安装包提供 |
| dmAsync | 随 DM 安装包提供 |

## 安装驱动

达梦 Python 驱动**不能**仅靠 `pip install -r requirements-dameng.txt` 完成：`requirements-dameng.txt` 里的 `dmsqlalchemy` 会依赖 `dmPython`，而 **`dmPython` / `dmAsync` 官方未在 PyPI 提供 macOS 通用包**，Linux/Windows 需从达梦安装介质编译。

---

### macOS 开发机安装（Apple Silicon / arm64）

适用于本地开发：连接远程达梦实例、在「数据库连接管理」中测试外部达梦连接。

#### 背景说明

| 问题 | 说明 |
|------|------|
| 官方不提供 macOS 客户端 | 达梦安装包无 Darwin 版，`$DM_HOME/drivers/python` 在 Mac 上通常不存在 |
| PyPI 无 `dmPython` | 执行 `pip install -r requirements-dameng.txt` 会报 `No matching distribution found for dmPython` |
| 连接测试报错 | 后端报 `No module named 'dmPython'` 表示**运行 uvicorn 的 Python 环境**未装驱动 |
| 方案 | 使用社区预编译 wheel [skhe/dmPython](https://github.com/skhe/dmPython)（内置 Go DPI 桥，无需完整 DM 安装） |

#### 1. 确认 Python 环境与版本

本项目后端常用 Conda 环境示例：

```text
环境名：zq-fastapi
解释器：~/miniconda3/envs/zq-fastapi/bin/python
版本：  Python 3.12.x
```

查看版本（wheel 须与 **cp312** 等主版本一致）：

```bash
~/miniconda3/envs/zq-fastapi/bin/python --version
# Python 3.12.12
```

若使用其他环境，将下文命令中的路径换成你的 `python` / `pip` 即可。

#### 2. 下载 macOS ARM64 预编译 wheel

按 Python 版本选择（本项目 3.12 示例）：

| Python | wheel 文件名 |
|--------|----------------|
| 3.9 | `dmpython_macos-2.5.32-cp39-cp39-macosx_14_0_arm64.whl` |
| 3.10 | `dmpython_macos-2.5.32-cp310-cp310-macosx_14_0_arm64.whl` |
| 3.11 | `dmpython_macos-2.5.32-cp311-cp311-macosx_14_0_arm64.whl` |
| 3.12 | `dmpython_macos-2.5.32-cp312-cp312-macosx_14_0_arm64.whl` |
| 3.13 | `dmpython_macos-2.5.32-cp313-cp313-macosx_14_0_arm64.whl` |

发布页：<https://github.com/skhe/dmPython/releases/tag/v2.5.32>

```bash
cd backend-fastapi
mkdir -p .deps

# 直连 GitHub（网络可达时）
curl -fsSL -o .deps/dmpython_macos-2.5.32-cp312-cp312-macosx_14_0_arm64.whl \
  "https://github.com/skhe/dmPython/releases/download/v2.5.32/dmpython_macos-2.5.32-cp312-cp312-macosx_14_0_arm64.whl"

# 或使用镜像（国内开发机常见）
curl --http1.1 -fsSL -o .deps/dmpython_macos-2.5.32-cp312-cp312-macosx_14_0_arm64.whl \
  "https://ghproxy.net/https://github.com/skhe/dmPython/releases/download/v2.5.32/dmpython_macos-2.5.32-cp312-cp312-macosx_14_0_arm64.whl"
```

可将 `.deps/*.whl` 保留在仓库外或加入 `.gitignore`，便于同团队 Mac 复装。

#### 3. 安装到 Conda 环境（zq-fastapi）

**必须**装到**实际跑 uvicorn 的环境**，不要装到无关的 `.venv` 或系统 Python。

```bash
CONDA_PIP=~/miniconda3/envs/zq-fastapi/bin/pip
WHEEL=backend-fastapi/.deps/dmpython_macos-2.5.32-cp312-cp312-macosx_14_0_arm64.whl

# ① dmPython（macOS 社区 wheel，PyPI 包名显示为 dmPython-macOS）
$CONDA_PIP install "$WHEEL"

# ② dmAsync（PyPI 有包，但会强依赖 dmPython；dmPython 已手动装时用 --no-deps）
$CONDA_PIP install dmAsync --no-deps

# ③ dmSQLAlchemy（平台主库 DB_TYPE=dameng 时需要；同样 --no-deps 避免 pip 再去拉 dmPython）
$CONDA_PIP install 'dmsqlalchemy>=2.0.12' --no-deps

# ④ dmAsync 运行时依赖
$CONDA_PIP install async_timeout
```

说明：

- 不要先执行 `pip install -r requirements-dameng.txt`，会因找不到 `dmPython` 而失败。
- `dmAsync`、`dmsqlalchemy` 使用 `--no-deps` 是因为 PyPI 上 `dmPython` 对 macOS 不可用，依赖已手动满足。

#### 4. 验证安装

```bash
~/miniconda3/envs/zq-fastapi/bin/python -c "import dmPython, dmAsync; print('dmPython OK'); print('dmAsync OK')"

~/miniconda3/envs/zq-fastapi/bin/pip show dmPython-macOS dmAsync dmsqlalchemy async_timeout
```

期望输出包含：

```text
dmPython OK
dmAsync OK
```

以及包路径在 `.../miniconda3/envs/zq-fastapi/lib/python3.12/site-packages/` 下。

#### 5. 重启后端服务

安装 **native 扩展模块** 后，`uvicorn --reload` **不会**自动加载新模块，需手动重启：

```bash
# 在运行 uvicorn 的终端 Ctrl+C 停止，然后：
cd backend-fastapi
uvicorn main:app --reload --host 0.0.0.0 --port 8000
```

确认 IDE / 终端使用的解释器为 `zq-fastapi`（与安装目标一致）。

#### 6. 测试达梦连接

1. 打开「数据库连接管理」→ 新建连接  
2. 数据库类型：**达梦 (dameng)**，端口 **5236**  
3. 填写远程主机、用户名、密码  
4. 点击「测试连接」

成功即表示 macOS 开发机驱动链路正常。

#### macOS 限制与生产环境

| 项 | 说明 |
|----|------|
| 仅用于本地/开发 | skhe/dmPython wheel **不能**用于 Linux 生产 Docker |
| 生产部署 | 在 Linux 服务器或镜像内按下方「Linux / Windows」从 `$DM_HOME` 编译官方驱动 |
| 社区驱动 | skhe/dmPython 非达梦官方维护，生产环境请优先官方 dmPython + dmAsync |

---

### Linux / Windows（官方方式）

#### 1. 安装 PyPI 包（在 dmPython 已就绪后）

```bash
cd backend-fastapi
pip install -r requirements-dameng.txt
```

若尚未安装 dmPython，此命令会失败，请先完成步骤 2。

#### 2. 编译安装 dmPython / dmAsync

从达梦安装目录 `$DM_HOME/drivers/python/` 编译：

```bash
cd $DM_HOME/drivers/python/dmPython
python setup.py install

cd $DM_HOME/drivers/python/dmAsync
python setup.py install
```

Windows 下需将 `$DM_HOME/bin` 加入 `PATH`；Linux 下设置：

```bash
export LD_LIBRARY_PATH=$DM_HOME/bin:$LD_LIBRARY_PATH
```

## 平台主库配置

`env/dev.env` 示例：

```env
DB_TYPE=dameng
DB_HOST=192.168.1.100
DB_PORT=5236
DB_USER=SYSDBA              # 登录用户
DB_PASSWORD=your_password
DB_NAME=DAMENG               # 实例名（不是 schema）
DB_SCHEMA=ZQ_PLATFORM          # 可选：平台表所在 schema，可与 DB_USER 不同
```

| 配置项 | 含义 |
|--------|------|
| `DB_NAME` | 达梦**实例名**（运维标识；`dm+dmAsync` 连接串**不**写入 URL 路径） |
| `DB_USER` | 登录用户 |
| `DB_SCHEMA` | 平台表所在 **schema**；写入 `DATABASE_URL` 路径段，连接后亦 `ALTER SESSION SET CURRENT_SCHEMA` |

**典型用法：**

- **专用用户（推荐）**：`DB_USER=ZQ_PLATFORM`，可不设 `DB_SCHEMA`，URL 路径为 `/ZQ_PLATFORM`
- **管理员登录 + 独立 schema**：`DB_USER=SYSDBA`，`DB_SCHEMA=ZQ_PLATFORM`（需先创建 schema 并授权）

连接后自动执行 `ALTER SESSION SET CURRENT_SCHEMA = ...`，ORM 与 bootstrap 建表均生效。

或使用完整 URL（路径段为 **schema**，不是实例名）：

```env
DATABASE_URL=dm+dmAsync://SYSDBA:your_password@192.168.1.100:5236/ZQ_PLATFORM
DB_SCHEMA=ZQ_PLATFORM
DB_NAME=DAMENG
```

## Schema 初始化（达梦专用）

现有 Alembic 迁移链面向 PostgreSQL，**不可**在达梦上直接 `alembic upgrade head`。

首次部署请使用 bootstrap：

```bash
python scripts/bootstrap_dameng_schema.py
```

Docker 启动时 `entrypoint.sh` 会在 `DB_TYPE=dameng` 且库为空时自动执行。

流程：`Base.metadata.create_all` → `alembic stamp head`

## 外部达梦连接

在「数据库连接管理」中新增连接，`db_type` 选择 **达梦 (dameng)**，默认端口 **5236**。

## Docker 注意事项

- 连接**外部已有**达梦实例时，与 PostgreSQL 相同使用 **`docker-compose.prod.yml`**，无需 `docker-compose.dameng.example.yml`
- `DB_TYPE=dameng` 时须在 `.env.prod` 中设置 **`INSTALL_DAMENG=1`**，`docker compose up --build` 会在镜像内：
  1. **静默安装 DM8 客户端**（官方 `libdmdpi.so`）
  2. **pip 安装** `dmpython==2.5.32` / `dmAsync`（**Python 3.12 必须用 PyPI wheel**，勿编译安装包内源码）
  3. pip 安装 `dmsqlalchemy` / `async_timeout`
- 启动时 `LD_LIBRARY_PATH` **仅** `$DM_HOME/bin` + `$DM_HOME/drivers/dpi`

### Docker 版本矩阵（默认）

| 组件 | 版本 |
|------|------|
| 基础镜像 | `python:3.12-slim`（Debian 12） |
| DM8 客户端 | `dm8_20251208_x86_CentOS7_64`（构建时 wget） |
| dmPython | `2.5.32`（PyPI cp312） |
| 远程 DM 实例 | 建议 DM8 2024+；与服务端差太多时可改 `DM8_CLIENT_URL` |

```bash
# .env.prod 可选覆盖（与远程达梦服务端版本对齐）
# DM8_CLIENT_URL=https://download.dameng.com/eco/adapter/DM8/202512/dm8_20251208_x86_CentOS7_64.zip
# DMPYTHON_VERSION=2.5.32
```

```bash
cp .env.prod.example .env.prod
# 编辑 .env.prod：DB_TYPE=dameng、DB_HOST、DB_NAME(实例名)、DB_SCHEMA、INSTALL_DAMENG=1 等
docker compose -f docker-compose.prod.yml --env-file .env.prod up -d --build
```

> 若容器报 `No module named 'dmAsync'`，说明未设 `INSTALL_DAMENG=1` 或未 `--build` 重建 backend。

可选：亦可用 `docker-compose.dameng.example.yml` + `.env.dameng.example`（等价于 prod + `INSTALL_DAMENG=1` 的简化模板）。

| 环境变量 | Docker 说明 |
|----------|-------------|
| `DB_NAME` | 达梦**实例名** |
| `DB_SCHEMA` | 平台表 schema；留空则等于 `DB_USER` 大写 |
| `DB_PORT` | 默认 `5236` |
| `INSTALL_DAMENG` | `.env.prod` 中设为 `1`，配合 `docker-compose.prod.yml` 构建 backend |

生产环境亦可通过 `docker-compose.prod.yml` 设置 `DB_TYPE=dameng`、`DB_SCHEMA` 与 `INSTALL_DAMENG=1`（推荐，与 PG 部署方式一致）。

## 集成验证清单

| 场景 | 验证点 |
|------|--------|
| 平台 bootstrap | `bootstrap_dameng_schema.py` 建表成功 |
| 登录 | 用户登录、菜单加载 |
| 外部连接 | 数据库管理器连接测试、表列表 |
| 表单 | 外部达梦库 CRUD |
| JSON | 公告、智能表格 JSON 筛选 |
| 重启 | stamp head 后不重复建表 |

## 常见问题

**Q: 连接测试报 `No module named 'dmPython'`**

- 驱动未装在**运行 uvicorn 的 Python 环境**中（常见：装到了 `.venv` 但实际用的是 Conda `zq-fastapi`）。
- macOS：按上文「macOS 开发机安装」装 wheel 后**重启 uvicorn**。
- Linux：从 `$DM_HOME/drivers/python` 编译安装，并设置 `LD_LIBRARY_PATH`。

**Q: `pip install -r requirements-dameng.txt` 失败，找不到 dmPython**

- 正常：PyPI 无 macOS 官方 dmPython。Mac 请先装 wheel，再 `pip install dmAsync dmsqlalchemy --no-deps`。
- Linux/Windows：先编译 dmPython/dmAsync，再装 requirements-dameng.txt。

**Q: 启动报 dmAsync 未安装**

- **Docker（prod 部署）**：`.env.prod` 中设 `DB_TYPE=dameng` 且 **`INSTALL_DAMENG=1`**，执行 `docker compose -f docker-compose.prod.yml --env-file .env.prod up -d --build` 重建 backend。
- **Linux 裸机**：确认已安装 `dmpython` / `dmAsync`（PyPI wheel 或 `$DM_HOME` 编译），且 `LD_LIBRARY_PATH` 含 `dmpython.libs` 与 `dmssl`。
- **macOS**：见上文 wheel + `dmAsync --no-deps` 安装步骤。

**Q: Docker 报 `-70028 Create SOCKET connection failure`**

TCP 5236 通不代表 dmPython 握手成功。常见原因：

1. **disql 成功但 dmPython 失败**：PyPI `dmpython` wheel **自带** `libdmdpi`，若 `LD_LIBRARY_PATH` 含 `/opt/dmdbms/drivers/dpi` 会加载错误 ABI → 须 **`DAMENG_LD_MODE=pypi`**（仅 `dmpython.libs` + `dmssl`）
2. **镜像未装驱动**（诊断中 `dmAsync` import 失败 → `INSTALL_DAMENG=1` 且 `--build`）
3. **达梦 IP 白名单**未放行容器出口 IP（disql/dmPython 均失败时）
4. **账号/密码/端口** 与 disql 不一致（密码含 `@` 时 disql 须加引号）

容器内诊断：

```bash
docker compose -f docker-compose.prod.yml exec backend python scripts/probe_dameng_connection.py --diagnose
```

临时验证（当前容器，无需重建）：

```bash
docker compose -f docker-compose.prod.yml exec backend bash -c \
  'export DAMENG_LD_MODE=pypi LD_LIBRARY_PATH=/root/.local/lib/python3.12/site-packages/dmpython.libs:/root/.local/lib/python3.12/site-packages/dmssl; python scripts/probe_dameng_connection.py --diagnose'
```

**Q: JSON 函数不存在**

升级 DM8 至 2022-12 后续版本，或联系 DBA 确认补丁级别。

**Q: 与 PostgreSQL 迁移如何同步**

达梦环境使用 bootstrap + stamp；后续新增 migration 请使用 `app.db_dialect` 中的跨方言 helper。
完整规范、示例与检查清单见 [../README.md#跨方言迁移规范必读](../README.md#跨方言迁移规范必读)。

**Q: macOS 装完仍报错**

1. `which python` / IDE 解释器是否为 `zq-fastapi`  
2. 是否已重启 uvicorn（非仅保存代码触发的 reload）  
3. wheel 的 cp 版本是否与 `python --version` 一致（如 3.12 → cp312）
