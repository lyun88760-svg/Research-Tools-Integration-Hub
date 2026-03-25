# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## Project Overview

**定位**: 计算机科学与技术科研工具分发与评价平台（侧重传统系统与算法）

**核心特色**: 应用商店视觉、多语言支持、GitHub 自动版本追踪、RAG 智能体推荐

**部署模式**: 本地化部署（数据安全）+ 云端 AI API（智能推理）

---

## Tech Stack

| Layer | Technology |
|-------|------------|
| Frontend | Next.js 16.2.0 (App Router), React 19.2.4, Tailwind CSS, Shadcn UI, Zustand |
| Backend | FastAPI (Python 3.13), SQLAlchemy (async) |
| Database | SQLite + sqlite-vec (向量存储) + Redis (缓存/榜单) |
| Search | Meilisearch (毫秒级模糊搜索) |
| AI | OpenAI/DeepSeek API + LangChain (RAG 智能体) |
| Crawler | Playwright (动态网页) + GitHub REST API |
| Auth | JWT (python-jose), token in localStorage |
| Scheduler | APScheduler (GitHub 定时爬取) |

---

## Important: Next.js Version

**This project uses Next.js 16.** Before writing any frontend code, read `node_modules/next/dist/docs/` for current API conventions. APIs, conventions, and file structure may differ from training data.

---

## Commands

### Backend
```bash
cd backend
pip install -r requirements.txt
python -m app.main                    # or: uvicorn app.main:app --reload --port 8000
curl -X POST http://localhost:8000/init-db   # Initialize database
python scripts/insert_test_data.py    # Add test data
```

### Frontend
```bash
cd frontend
npm run dev     # http://localhost:3000
npm run build   # Production build
npm run lint    # Lint code
```

### Docker (Full Stack)
```bash
docker-compose up --build
# Requires GITHUB_TOKEN and OPENAI_API_KEY environment variables
```

### Tests
```bash
cd frontend && npm test # Frontend tests
# Backend: no test framework configured (test_crawler.py is a manual script)
```

### Single Component (Shadcn UI)
```bash
npx shadcn-ui@latest add button card input dialog tabs dropdown-menu avatar badge toast
```

---

## Core Features

### User Side
- **应用商店视觉**: App Store 风格卡片设计、大图轮播、学科分类入口、热门榜单
- **多维检索**: 关键词搜索、学科标签、按点击量/评分/时间排序
- **工具详情**: Logo、多语言简介、版本号、GitHub Stars、运行截图
- **互动社区**: 邮箱注册登录、1-5 星评分、文字评论、楼中楼回复

### Admin Side
- **工具 CMS**: CRUD 工具，多语言字段并行编辑
- **权限管理 (RBAC)**: 超级管理员 / 内容编辑
- **评论审核**: 监控言论、置顶/拉黑违规账号

### AI & Automation
- **GitHub 版本哨兵**: APScheduler 定时爬取，自动更新版本/下载链接
- **RAG 智能体**: 语义推荐、一键对比、辅助录入

---

## Architecture

### Backend (`backend/app/`)
```
api/        # FastAPI route handlers
core/       # Config, JWT security
crud/       # Database operations
models/     # SQLAlchemy models
schemas/    # Pydantic request/response
services/   # Business logic (GitHub sync, RAG, crawler)
```

### Frontend (`frontend/`)
```
app/[locale]/        # i18n dynamic routing (en/zh)
  ├── page.tsx       # 首页 - 应用商店
  ├── tools/        # 工具列表 + 详情页
  ├── admin/         # 管理后台
  └── profile/       # 用户中心
components/
  ├── ui/            # Shadcn UI 组件
  ├── layout/        # Header, Sidebar, Footer
  ├── tools/         # ToolGrid, ToolCard, Carousel
  ├── chat/          # AIChat, ChatWindow
  └── admin/         # ToolForm, CommentModeration
lib/
  ├── api.ts         # Axios 实例 + API 函数
  ├── store.ts       # Zustand stores (auth, favorites, chat)
  └── utils.ts       # 工具函数
```

### Frontend Patterns
- **Routing**: Next.js App Router + `[locale]` 动态路由
- **State**: Zustand + localStorage 持久化
- **Auth**: JWT 存 localStorage，`Authorization: Bearer <token>`
- **i18n**: 后端存储 UI 翻译，frontend 启动时请求 `/api/translations/all`

### API Endpoints
| Prefix | Description |
|--------|-------------|
| `/auth` | Login, register, token refresh |
| `/api/tools` | Tool CRUD, categories |
| `/api/rag` | Semantic search, AI chat |
| `/api/github` | Repo info, releases proxy |
| `/api/crawler` | GitHub/website sync (admin) |
| `/api/admin` | Tool/user management |
| `/api/translations` | UI i18n |
| `/init-db` | DB initialization |
| `/health` | Health check |

---

## Database Schema

| Table | Description |
|-------|-------------|
| `tools` | 主表：ID、分类、点击数、评分、GitHub 路径、状态 (pending→approved/rejected→archived) |
| `tool_translations` | 多语言 Name、Slogan、Description |
| `tool_vectors` | sqlite-vec 向量特征（RAG 语义匹配） |
| `users` | 邮箱、Hash 密码、收藏、角色 (admin/editor/user) |
| `categories` | 二级学科分类体系 |
| `comments` | 评分、评论、楼中楼回复 (parent_id) |
| `ui_translations` | UI i18n by section |

---

## UI/UX Design

- **风格**: App Store 卡片式设计，大图轮播，分类入口
- **Spacing**: p-8 (32px) minimum padding
- **Cards**: White bg, border-slate-100, shadow-sm, hover lift effect
- **Typography**: Inter font, tight tracking
- **Icons**: Lucide React
- **Markdown**: Code blocks with dark theme, copy button

---

## Developer Tips

1. **数据存储**: 所有数据必须存储在数据库中，禁止硬编码。URL 映射、配置项、UI 翻译等均需创建对应的数据库表
2. **API 安全**: 云端 API Key 严禁前端暴露，必须通过后端 FastAPI 转发并限频
3. **爬虫合规**: 合理设置爬取间隔（Cron Job），避免 GitHub 封禁 IP
4. **部署**: 本地化部署优先（数据安全），AI 推理使用云端 API

---

## Environment Variables

**Backend (`backend/.env`)**
```
DATABASE_URL=sqlite+aiosqlite:///./data.db
SECRET_KEY=<jwt-secret>
GITHUB_TOKEN=<github-token>
OPENAI_API_KEY=<openai-key>
REDIS_URL=redis://localhost:6379
MEILISEARCH_URL=http://localhost:7700
MEILISEARCH_KEY=
PORT=8001
```

**Frontend (`frontend/.env.local`)**
```
NEXT_PUBLIC_API_URL=http://localhost:8001
```

---

## Services

| Service | Port | URL |
|---------|------|-----|
| Frontend (Next.js) | 3000 | http://localhost:3000 |
| Backend (FastAPI) | 8001 | http://localhost:8001 |
