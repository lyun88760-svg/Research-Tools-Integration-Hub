# Frontend CLAUDE.md

## Important: Next.js Version

**This project uses Next.js 14 with breaking changes.** Before writing any code, read `node_modules/next/dist/docs/` for current API conventions. APIs, conventions, and file structure may differ from training data.

## Key Commands
```bash
npm run dev     # http://localhost:3000
npm run build   # Production build
npm run lint    # Lint code
npm test        # Run tests
```

## Adding Shadcn UI Components
```bash
npx shadcn-ui@latest add button card input dialog tabs dropdown-menu avatar badge toast
```

## Project Structure
```
app/[locale]/     # i18n routing (en/zh)
  ├── page.tsx   # 首页
  ├── tools/     # 工具列表 + 详情
  ├── admin/     # 管理后台
  └── profile/   # 用户中心
components/
  ├── ui/        # Shadcn components
  ├── layout/    # Header, Sidebar, Footer
  ├── tools/     # ToolGrid, ToolCard, Carousel
  ├── chat/      # AIChat
  └── admin/     # ToolForm
lib/
  ├── api.ts     # Axios + API functions
  ├── store.ts   # Zustand stores
  └── utils.ts   # Utilities
```

## State Management (Zustand)
- `useAuthStore`: user, token, login(), logout(), isAdmin()
- `useFavoritesStore`: ids, add(), remove(), has()
- `useChatStore`: messages, addMessage(), clear()

## API Pattern
API functions in `lib/api.ts` automatically attach JWT from localStorage via request interceptor.