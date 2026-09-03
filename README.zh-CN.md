# zq-platform（芷青开发平台）

<div align="center">

一个现代化的企业级低代码开发平台，基于 FastAPI + Vue 3 + Element Plus 构建

[![FastAPI](https://img.shields.io/badge/FastAPI-latest-green.svg)](https://fastapi.tiangolo.com/)
[![Vue](https://img.shields.io/badge/Vue-3.x-brightgreen.svg)](https://vuejs.org/)
[![Element Plus](https://img.shields.io/badge/Element%20Plus-latest-blue.svg)](https://element-plus.org/)
[![License](https://img.shields.io/badge/License-Apache%202.0-blue.svg)](LICENSE)

</div>

## 📖 项目简介

zq-platform 是一个功能完善的企业级低代码开发平台，采用前后端分离架构。后端使用 Python FastAPI 构建高性能 RESTful API，前端基于 Vue 3 + Vben Admin 5 + Element Plus 打造现代化的管理界面。

### ✨ 核心特性

- 🎯 **完整的 RBAC 权限系统** — 用户、角色、权限、部门、岗位多维度权限控制
- 🔐 **JWT 认证** — 安全的 Token 认证，支持 Access Token 和 Refresh Token
- 📊 **智能表格（Smart Table）** — 类 Notion/Airtable 的电子表格，支持多种字段类型（文本、数字、日期、附件、图片、关联记录、公式等），可动态配置视图
- 🤖 **AI 平台** — 知识库管理、AI 对话、模型接入、工作流节点编排
- 📁 **文件管理** — 完善的文件上传、下载、预览（图片/文档），支持 NAS 服务端目录浏览
- 🧩 **可视化表单设计** — 拖拽式表单构建器
- 📋 **仪表盘设计** — 可视化数据大屏设计器
- 📝 **合同/文档设计** — 在线文档模板设计
- 🎨 **暗黑模式** — 完整的暗黑主题支持
- 🌐 **国际化** — 支持简体中文、繁体中文、英文
- 📦 **Monorepo 架构** — 基于 pnpm workspace 的前端工程化方案
- 🔌 **WebSocket 支持** — 实时通信能力
- ⏰ **任务调度** — 基于 APScheduler 的定时任务管理

## 🏗️ 技术栈

### 后端技术

- **核心框架**: Python FastAPI
- **ORM**: SQLAlchemy + Alembic（数据库迁移）
- **认证**: PyJWT
- **任务调度**: APScheduler
- **缓存**: Redis
- **WebSocket**: FastAPI WebSocket
- **数据库**: MySQL / PostgreSQL / SQL Server / SQLite
- **AI**: LangChain、OpenAI API、多种模型适配
- **其他**: openpyxl、psutil

### 前端技术

- **核心框架**: Vue 3.x + TypeScript
- **构建工具**: Vite 5.x
- **UI 组件库**: Element Plus
- **后台框架**: Vben Admin 5
- **状态管理**: Pinia
- **路由**: Vue Router
- **HTTP 客户端**: Axios
- **工具库**: VueUse、dayjs、lodash-es
- **代码规范**: ESLint、Prettier、Stylelint
- **包管理**: pnpm 10.14+
- **Monorepo**: Turbo

## 📁 项目结构

```
zq-platform/
├── backend-fastapi/            # Python FastAPI 后端
│   ├── app/                    # 基础设施层（配置、数据库、缓存、工具）
│   ├── core/                   # 核心业务模块
│   │   ├── auth/               # 认证授权
│   │   ├── user/               # 用户管理
│   │   ├── role/               # 角色管理
│   │   ├── permission/         # 权限管理
│   │   ├── dept/               # 部门管理
│   │   ├── post/               # 岗位管理
│   │   ├── menu/               # 菜单管理
│   │   ├── dict/ dict_item/    # 字典管理
│   │   ├── file_manager/       # 文件管理
│   │   ├── login_log/          # 登录日志
│   │   ├── operation_log/      # 操作日志
│   │   ├── server_monitor/     # 服务器监控
│   │   ├── redis_manager/      # Redis 管理
│   │   ├── redis_monitor/      # Redis 监控
│   │   ├── database_manager/   # 数据库管理
│   │   ├── database_monitor/   # 数据库监控
│   │   ├── chat/               # 即时通讯
│   │   ├── message/            # 消息通知
│   │   ├── websocket/          # WebSocket
│   │   ├── oauth/              # OAuth 认证
│   │   ├── region/             # 行政区划
│   │   ├── system_config/      # 系统配置
│   │   ├── api_token/          # API 令牌
│   │   ├── code_generator/     # 代码生成器
│   │   ├── application/        # 应用管理
│   │   ├── device/             # 设备管理
│   │   ├── dingtalk_sync/      # 钉钉同步
│   │   ├── feishu_sync/        # 飞书同步
│   │   └── wecom_sync/         # 企业微信同步
│   ├── ai_platform/            # AI 平台
│   │   ├── api/                # AI 接口
│   │   ├── knowledge/          # 知识库
│   │   ├── models/             # 模型管理
│   │   ├── nodes/              # 工作流节点
│   │   ├── providers/          # 模型提供商适配
│   │   └── services/           # AI 服务层
│   ├── zq_smart_table/         # 智能表格后端逻辑
│   ├── scheduler/              # 任务调度
│   ├── alembic/                # 数据库迁移
│   ├── main.py                 # FastAPI 入口
│   └── requirements.txt        # Python 依赖
│
├── web/                        # Vue 前端（Monorepo）
│   ├── apps/
│   │   └── web-ele/            # Element Plus 版本主应用
│   │       └── src/
│   │           ├── components/ # 组件库
│   │           │   ├── zq-smart-table/  # 智能表格
│   │           │   ├── zq-form/         # 表单渲染器
│   │           │   ├── zq-table/        # 基础表格
│   │           │   ├── form-design/     # 表单设计器
│   │           │   ├── dashboard-design/ # 仪表盘设计器
│   │           │   ├── ai-chat-panel/   # AI 对话面板
│   │           │   └── ...
│   │           ├── views/      # 页面组件
│   │           ├── api/        # API 接口层
│   │           ├── router/     # 路由配置
│   │           ├── store/      # Pinia 状态管理
│   │           ├── locales/    # 国际化翻译
│   │           ├── styles/     # 全局样式
│   │           └── types/      # TypeScript 类型定义
│   ├── packages/               # 共享包
│   │   ├── @core/              # 核心库（基础工具、设计 Token、组合式函数、UI Kit）
│   │   ├── effects/            # 副作用包（权限、请求、布局、插件）
│   │   ├── constants/          # 常量
│   │   ├── icons/              # 图标库
│   │   ├── locales/            # 国际化
│   │   ├── stores/             # 共享 Store
│   │   ├── styles/             # 共享样式
│   │   ├── types/              # 共享类型
│   │   └── utils/              # 工具函数
│   └── internal/               # 内部工具
│
├── docker/                     # Docker 部署
│   ├── backend/                # 后端 Dockerfile
│   ├── web/                    # 前端 Dockerfile
│   └── nginx/                  # Nginx 配置
├── docker-compose.yml
└── docker-compose.windows.yml
```

## 🚀 快速开始

### 环境要求

- **后端**: Python >= 3.10、MySQL/PostgreSQL/SQL Server、Redis
- **前端**: Node.js >= 20.10.0、pnpm >= 9.12.0

### 后端启动

```bash
# 克隆项目
git clone https://github.com/jiangzhikj/zq-platform.git
cd zq-platform/backend-fastapi

# 创建虚拟环境
python -m venv venv
source venv/bin/activate  # Linux/Mac
venv\Scripts\activate     # Windows

# 安装依赖
pip install -r requirements.txt

# 配置环境变量（编辑 .env 文件）

# 数据库迁移
alembic upgrade head

# 启动服务
uvicorn main:app --reload --host 0.0.0.0 --port 8000
```

### 前端启动

```bash
cd zq-platform/web

# 安装依赖
pnpm install

# 启动开发服务器
pnpm dev

# 构建生产版本
pnpm build:ele
```

### Docker 部署

```bash
docker-compose up -d
```

## 🔧 主要功能模块

### 系统管理
- **用户管理** — 用户的增删改查、密码重置、状态管理
- **角色管理** — 角色权限分配、数据权限控制
- **权限管理** — 接口权限、按钮权限细粒度控制
- **部门管理** — 树形部门结构管理
- **岗位管理** — 岗位信息维护
- **菜单管理** — 动态菜单配置、路由管理
- **字典管理** — 系统字典维护

### 智能表格（Smart Table）
- **多种字段类型** — 文本、数字、日期、单选/多选、附件、图片、关联记录、公式、自动编号等
- **视图管理** — 表格视图、表单视图，可自定义显示字段
- **视图过滤** — 按字段值条件过滤记录
- **视图排序** — 多字段排序
- **视图分组** — 按字段分组展示
- **字段配置** — 动态添加/编辑/删除字段，支持拖拽排序
- **批量编辑** — 批量修改记录值
- **附件管理** — 文件上传、预览、下载，单元格内直观的文件类型图标展示，hover 时弹出文件列表，支持单击文件名直接预览
- **导入类型推断** — 导入 Excel/CSV 时自动识别列类型（数字、日期、单选、多选、复选框等），无需手动调整
- **单选/多选字段** — 切换字段类型为单选或多选时自动扫描已有数据生成选项标签
- **双击编辑** — 类似 nocodb 的交互方式，单击选中单元格、双击进入编辑模式（Checkbox/SingleSelect/MultiSelect 单击直接编辑）
- **编辑安全** — 编辑退出时自动处理本地缓存与 store 同步，防止值回滚覆盖
- **单选/多选单击编辑** — 单击 select 字段立即弹出选项下拉框，无需双击
- **关联记录** — 跨表关联，支持新建关联记录

### AI 平台
- **AI 对话** — 基于大语言模型的智能对话
- **知识库管理** — 文档上传、向量化、检索
- **模型管理** — 多模型适配（OpenAI、Claude 等）
- **工作流编排** — 可视化 AI 工作流节点编排

### 系统监控
- **服务器监控** — CPU、内存、磁盘、网络实时监控
- **Redis 监控** — Redis 性能指标、键值管理
- **数据库监控** — 数据库连接、性能监控
- **登录日志** — 用户登录记录、IP 地理位置

### 文件管理
- **文件上传** — 拖拽或点击上传，支持多文件
- **文件预览** — 图片在线预览、PDF/Word/Excel/PPT 文档预览、代码高亮预览
- **文件下载** — 单文件/批量下载
- **服务端目录** — NAS 文件目录浏览与选择

### 低代码工具
- **表单设计器** — 拖拽式可视化表单配置
- **仪表盘设计器** — 数据大屏可视化配置
- **合同/文档设计** — 在线文档模板管理

### 其他功能
- **消息通知** — 站内信、系统通知
- **即时通讯** — 在线聊天
- **第三方同步** — 钉钉、飞书、企业微信同步
- **OAuth 认证** — 第三方登录集成
- **定时任务** — Cron 表达式配置的任务调度

## 🛠️ 开发指南

### 前端组件开发规范

- **zq-smart-table** — 智能表格组件，支持动态字段渲染、行内编辑、虚拟滚动
- **zq-form** — 动态表单渲染器，根据字段配置自动生成表单
- 图标从 `@vben/icons` 导入
- 样式优先使用 Tailwind CSS + CSS 变量

### 后端开发规范

- 新增业务模块在 `core/` 下创建目录
- 使用 SQLAlchemy 模型定义数据库结构
- 使用 Alembic 管理数据库迁移

## 🔐 API 文档

后端启动后访问：

- Swagger UI: `http://localhost:8000/docs`
- ReDoc: `http://localhost:8000/redoc`

## 🤝 贡献指南

欢迎提交 Issue 和 Pull Request！

1. Fork 本项目
2. 创建特性分支 (`git checkout -b feature/AmazingFeature`)
3. 提交更改 (`git commit -m 'Add some AmazingFeature'`)
4. 推送到分支 (`git push origin feature/AmazingFeature`)
5. 开启 Pull Request

## 🙏 致谢

- [FastAPI](https://fastapi.tiangolo.com/) — 高性能 Python Web 框架
- [Vue Vben Admin](https://github.com/vbenjs/vue-vben-admin) — 优秀的 Vue3 后台管理模板
- [Element Plus](https://element-plus.org/) — 基于 Vue 3 的组件库

## 📞 联系方式

- Issue: [GitHub Issues](../../issues)
- Email: jiangzhikj@outlook.com

---

<div align="center">
  Made with ❤️ by ZQ Team
</div>
