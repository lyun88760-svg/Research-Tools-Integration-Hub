# 科研助手 - 工具集成平台

> 计算机科学与技术科研工具分发与评价平台（侧重传统系统与算法）

[![License: MIT](https://img.shields.io/badge/License-MIT-blue.svg)](LICENSE)
[![Frontend: Next.js 14](https://img.shields.io/badge/Frontend-Next.js%2014-black)](https://nextjs.org)
[![Backend: FastAPI](https://img.shields.io/badge/Backend-FastAPI-green)](https://fastapi.tiangolo.com)

---

## 🎯 项目简介

**科研助手**是一个科研工具分发与评价平台，参考 App Store 的视觉与交互体验，为计算机科学研究者提供：

- 🔍 **多维检索** — 关键词搜索、学科分类、热门榜单
- 🤖 **AI 智能推荐** — RAG 语义搜索、一键工具对比
- ⭐ **社区评分** — 1-5星评分、真实用户评论
- 🚀 **版本追踪** — GitHub 自动同步、版本更新提醒
- 🌍 **多语言支持** — 中英文界面无缝切换

---

## ✨ 核心特性

| 特性 | 说明 |
|------|------|
| **App Store 视觉** | 卡片式设计、大图轮播、学科分类入口 |
| **多语言** | 后端存储 UI 翻译，支持任意语言扩展 |
| **全文搜索** | Meilisearch 毫秒级模糊搜索 |
| **AI 对话** | RAG 智能体推荐，支持流式输出（SSE） |
| **GitHub 同步** | APScheduler 定时爬取，自动更新版本信息 |
| **权限管理** | RBAC 角色体系（管理员 / 内容编辑 / 普通用户） |
| **评论系统** | 楼中楼回复、评论审核、违规账号封禁 |

---

## 🏗 技术栈

```
Frontend  Next.js 14 (App Router) + React 19 + Tailwind CSS + Shadcn UI + Zustand
Backend   FastAPI (Python 3.13) + SQLAlchemy (async) + Pydantic v2
Database  SQLite + sqlite-vec (向量存储) + Redis (缓存/榜单)
Search    Meilisearch (全文检索)
AI        OpenAI / DeepSeek API + LangChain (RAG)
Crawler   Playwright (动态网页) + GitHub REST API
Auth      JWT (python-jose)
Scheduler APScheduler (GitHub 定时爬取)
```

---

## 🚀 快速开始

### 环境要求

| 依赖 | 版本 |
|------|------|
| Node.js | ≥ 18.x |
| Python | ≥ 3.11 |
| pip | latest |
| npm / yarn / pnpm | latest |

### 1. 克隆项目

```bash
git clone <your-repo-url>
cd 新建文件夹
```

### 2. 启动后端

```bash
cd backend

# 创建虚拟环境
python -m venv venv
# Windows: .\venv\Scripts\activate
# Linux/Mac: source venv/bin/activate

# 安装依赖
pip install -r requirements.txt

# 初始化数据库
python -m app.main
curl -X POST http://localhost:8001/init-db

# 启动开发服务器
uvicorn app.main:app --reload --port 8001
```

后端运行在 **http://localhost:8001**，API 文档：**http://localhost:8001/docs**

### 3. 启动前端

```bash
cd frontend

# 安装依赖
npm install

# 启动开发服务器
npm run dev
```

前端运行在 **http://localhost:3000**

### 4. 可选：启动外部服务

```bash
# Redis (缓存 + 热门榜单)
docker run -d -p 6379:6379 redis:latest

# Meilisearch (全文搜索)
docker run -d -p 7700:7700 -v $(pwd)/meilidata:/meili_data getmeili/meilisearch:latest
```

---

## 🐳 Docker 部署

```bash
# 配置环境变量
cp .env.production .env
# 编辑 .env，填入 GITHUB_TOKEN、OPENAI_API_KEY 等

# 启动所有服务
docker-compose --profile production up -d

# 查看状态
docker-compose ps
```

---

## 📁 项目结构

```
.
├── backend/                  # FastAPI 后端
│   ├── app/
│   │   ├── api/            # 路由处理 (auth, tools, rag, crawler...)
│   │   ├── core/           # 配置、安全、中间件
│   │   ├── crud/           # 数据库增删改查
│   │   ├── models/         # SQLAlchemy 模型
│   │   ├── schemas/        # Pydantic 请求/响应模型
│   │   ├── services/       # 业务逻辑 (GitHub, RAG, Meilisearch...)
│   │   └── repositories/   # 数据访问层
│   ├── scripts/            # 工具脚本 (迁移、优化、爬虫)
│   ├── tests/              # 单元测试
│   ├── requirements.txt
│   └── Dockerfile
├── frontend/               # Next.js 14 前端
│   ├── app/               # App Router 页面
│   │   ├── tools/         # 工具列表 + 详情页
│   │   ├── admin/         # 管理后台
│   │   └── chat/          # AI 对话
│   ├── components/        # React 组件
│   │   ├── ui/            # Shadcn UI 组件
│   │   ├── layout/        # Header, Footer, Sidebar
│   │   └── tools/         # ToolCard, ToolGrid, Carousel
│   ├── lib/               # API 客户端、状态管理
│   └── package.json
├── docs/                  # 设计文档
├── scripts/               # 顶层脚本
├── database/              # SQL 初始化脚本
├── docker-compose.yml     # Docker 编排
├── nginx.conf            # Nginx 反向代理配置
└── DEPLOYMENT.md         # 完整部署文档
```

---

## 🔌 主要 API 端点

| 端点 | 方法 | 说明 |
|------|------|------|
| `/auth/login` | POST | 邮箱登录 |
| `/auth/register` | POST | 用户注册 |
| `/api/tools` | GET | 工具列表（搜索/分页/排序） |
| `/api/tools/{id}` | GET | 工具详情 |
| `/api/ranking/stars` | GET | GitHub Stars 排行榜 |
| `/api/ranking/rating` | GET | 评分排行榜 |
| `/api/ranking/downloads` | GET | 下载量排行榜 |
| `/api/ranking/hot` | GET | 热门排行榜 |
| `/api/rag/chat/stream` | POST | AI 对话（流式 SSE） |
| `/api/admin/tools` | POST | 管理工具（需管理员权限） |
| `/health` | GET | 系统健康检查 |
| `/init-db` | POST | 初始化数据库 |

完整 API 文档见 **http://localhost:8001/docs**

---

## 🧪 测试

```bash
# 前端测试
cd frontend && npm test

# 后端测试
cd backend && pytest -v
```

---

## 📚 文档导航

| 文档 | 内容 |
|------|------|
| [DEPLOYMENT.md](DEPLOYMENT.md) | 生产环境部署完整指南 |
| [CLAUDE.md](CLAUDE.md) | 开发者上下文（Claude Code 使用） |
| [NEW_FEATURES.md](NEW_FEATURES.md) | 新功能说明与使用指南 |
| [BEST_PRACTICES_IMPROVEMENTS.md](BEST_PRACTICES_IMPROVEMENTS.md) | 架构优化与最佳实践 |
| [COMPLETE_SUMMARY.md](COMPLETE_SUMMARY.md) | 项目完整总结报告 |
| [FAQ.md](FAQ.md) | 常见问题解答 |
| [CHANGELOG.md](CHANGELOG.md) | 版本变更记录 |
| [CONTRIBUTING.md](CONTRIBUTING.md) | 贡献指南 |

---

## 🛡 安全说明

- 🔑 **JWT Token** 存储在前端 `localStorage`，请求头 `Authorization: Bearer <token>`
- 🔒 **云端 API Key** 不在前端暴露，统一通过后端 FastAPI 转发并限频
- 🚫 **爬虫合规**：合理设置爬取间隔，避免 GitHub 封禁 IP
- 🏠 **本地优先**：数据默认存储在本地 SQLite，保证数据安全

---

## 📄 License

本项目基于 [MIT License](LICENSE) 开源。

---

**最后更新**: 2026-04-03
