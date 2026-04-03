# 科研助手前端 - Next.js 14

> 科研工具分发与评价平台前端应用

## 技术栈

- **框架**: Next.js 14 (App Router)
- **UI 库**: React 19 + Tailwind CSS + Shadcn UI
- **状态管理**: Zustand + localStorage 持久化
- **HTTP 客户端**: Axios
- **图标**: Lucide React
- **国际化**: 后端存储翻译，前端动态加载

## 目录结构

```
frontend/
├── app/                    # Next.js App Router 页面
│   ├── [locale]/          # 动态 locale 路由 (en/zh)
│   │   ├── tools/         # 工具列表 + 详情
│   │   ├── admin/         # 管理后台
│   │   ├── chat/          # AI 对话
│   │   ├── profile/       # 用户中心
│   │   └── ...
│   ├── globals.css        # 全局样式
│   ├── layout.tsx         # 根布局
│   └── page.tsx           # 首页
├── components/
│   ├── ui/               # Shadcn UI 原始组件
│   ├── layout/            # Header, Footer, Sidebar
│   └── tools/             # ToolCard, ToolGrid, Carousel
├── lib/
│   ├── api.ts             # Axios 实例 + API 函数
│   ├── api-improved.ts    # 增强版 API 客户端
│   ├── store.ts           # Zustand stores (auth, favorites, chat)
│   └── utils.ts           # 工具函数
├── hooks/
│   └── useTranslation.ts  # 翻译 hook
└── public/                # 静态资源
```

## 开发

```bash
# 安装依赖
npm install

# 启动开发服务器
npm run dev        # http://localhost:3000

# 生产构建
npm run build

# 代码检查
npm run lint

# 类型检查
npx tsc --noEmit
```

## 环境变量

在 `frontend/.env.local` 中配置：

```env
NEXT_PUBLIC_API_URL=http://localhost:8001   # 后端 API 地址
```

## 添加 Shadcn UI 组件

```bash
npx shadcn-ui@latest add button card input dialog tabs dropdown-menu avatar badge toast
```

## 页面说明

| 页面 | 路由 | 说明 |
|------|------|------|
| 首页 | `/` | App Store 风格，轮播 + 分类入口 + 热门榜单 |
| 工具列表 | `/tools` | 多维检索、筛选排序 |
| 工具详情 | `/tools/[id]` | Logo、描述、截图、评分、评论 |
| AI 对话 | `/chat` | RAG 智能体推荐、流式输出 |
| 管理后台 | `/admin` | 工具 CMS、评论审核、用户管理 |
| 用户中心 | `/profile` | 收藏、历史、个人信息 |
| 登录/注册 | `/login`, `/register` | 邮箱认证 |

## 状态管理

Zustand store 持久化到 localStorage：

- `authStore` — 用户登录状态、Token
- `favoritesStore` — 收藏工具列表
- `chatStore` — AI 对话历史

## API 集成

所有 API 请求通过 `lib/api.ts` 中的 Axios 实例：

```typescript
// 示例：获取工具列表
import { getTools } from '@/lib/api'

const tools = await getTools({ q: 'python', limit: 20 })
```

---

**最后更新**: 2026-04-03
