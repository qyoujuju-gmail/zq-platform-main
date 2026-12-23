# zq-platform 飞牛 NAS 部署记录

| 项目 | 内容 |
|---|---|
| 日期 | 2026-12-22 |
| NAS | 飞牛 fnOS `192.168.8.166`，主机名 `MEmini-1F30`，fnOS `1.2.1202` |
| 部署目录 | NAS `/vol1/1000/Docker/zq-platform` |
| Compose 项目 | `zq-platform`（配置 `/vol1/1000/Docker/zq-platform/docker-compose.yml`） |
| 管理端 | http://192.168.8.166/ |
| 移动端 H5 | http://192.168.8.166:90/ |
| 后端健康检查 | http://192.168.8.166/basic-api/health |

## 部署内容

- 将本机正在运行、已经累积历次 `docker cp` 补丁的 `zq-platform` 容器固化为镜像
  `zq-platform:2.1.0-nas.20261222`（本机 commit `sha256:09a6bfff0849e52402545c76b9344e54aaa96e628a25156d4eac946dc164d1d1`，NAS 导入后镜像 ID `sha256:4449deef343edbafcbb8e6fbeb57275d8c8e8c9e601ab3189907788230329726`）。
- 同时部署移动端镜像 `zq-platform-uniapp:latest`。
- 为保留当前库里的用户、角色、全部表单/页面/数据源及业务数据，**整目录迁移了运行中的 `/data`**，
  不是仅导入 `migration/` 精选包。数据快照在停止本机 `zq-platform` 后取得：
  - 来源：`D:\zq-platform\data`
  - 大小：431,441,920 字节
  - SHA256：`A0158B1E34F0D0BDF88CA9ECA2BB9D512CD8EB80DD8537FBFF042E3547053FF5`
  - 镜像离线包大小：1,864,017,408 字节，SHA256：`5B846A986AE996B0BB6417F030B0AEECC785CB40D9A91392C53A715FC597AFBB`
  - NAS 备份位置：`/vol1/1000/Docker/zq-platform/_deploy/`
- Compose 定义（端口、环境变量、健康检查）见部署目录内 `docker-compose.yml`；
  `zq` 服务映射 80，`uniapp` 映射 90，均 `restart: unless-stopped`。

## 踩坑与处理

- fnOS 文件接口直接解压 `.tar` 后，文件内容完整但属主/权限被重置（PG 数据目录无法由 postgres 启动；
  `docker top` 可见后端卡在 `wait-for-it 127.0.0.1 5432`，后端健康接口 404）。
- 解决：用临时 Compose 项目起一个 root 一次性容器，挂载快照目录与数据目录，
  在容器内执行 `tar -xpf /incoming/zq-platform-data-20261222.tar -C /data --numeric-owner`
  恢复原始权限和属主；随后重新启动正式 `zq-platform` 项目。临时项目已删除。
- 以后手工迁移数据目录时，不要直接用 fnOS 文件管理解压覆盖；应在容器内用 root `tar -xp` 还原权限。

## 验证（2026-12-22）

- `zq-platform`、`zq-platform-uniapp` 容器均 `running (healthy)`。
- 管理端 `/`、`/basic-api/health`，H5 `:90/`、`:90/basic-api/health` 均 HTTP 200；
  两端 `/basic-api/health` 均为 `{"status":"ok","name":"zq-platform","version":"2.1.0","env":"prod"}`。
- 管理端入口 HTML 与入口 JS `/jse/index-index-DjBRO4Mu.js` 的 SHA256 与本机完全一致，
  确认 NAS 页面使用当前已打补丁的构建产物。
- 用当前库同一 JWT 密钥签发的管理员只读令牌请求 NAS：用户 158、当前用户菜单 47，
  全部 38 个表单的列表接口状态与总数逐一和本机一致，**DIFF COUNT 0**。
  关键业务数：`pipe_material_base=2494`、`pipe_material_item=53582`、
  `structure_material_item=3143`、`steel_component=6404`、`steel_record=68`、
  `weld_joint_pick=48505`、`weld_record_entry=24`。
- 本机 `zq-platform` 停机快照后已立即恢复，`/basic-api/health` 200。
- 只读校验完整输出：`D:\zq-platform\nas-deploy-20261222\validation_nas_20261222.txt`。
- 备注：本机原本就有 7 个历史/测试表单列表返回 500 或 400（如 `cheliangguanli`、`test2` 等），
  NAS 与之一致；这是既有数据源/测试表单问题，不是本次迁移新增。

## 后续更新注意

- NAS 与本机现在是**两份独立数据库**，不会自动同步。继续使用时应选定一个主环境，避免双写分叉。
- 以后更新 NAS：在本机把当前运行容器 `docker commit` 成新的日期标签 → `docker save` → 上传并
  `appcgi.dockermgr.imageLoad` → 修改 NAS compose 中 `zq` 的 `image` 标签 → 用 fnOS Docker 重建/启动项目。
- NAS 的 `_deploy/` 里保留了本次镜像离线包和数据快照用于回滚；确认长期稳定后可按需清理。
