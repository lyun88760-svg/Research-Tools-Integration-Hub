# 常见问题解答 (FAQ)

---

## 🚀 快速入门

### Q1: 如何启动项目？

**后端**:
```bash
cd backend
python -m venv venv && source venv/bin/activate   # 或 .\venv\Scripts\activate (Windows)
pip install -r requirements.txt
uvicorn app.main:app --reload --port 8001
```

**前端**:
```bash
cd frontend
npm install
npm run dev
```

详细步骤见 [README.md](README.md)。

---

### Q2: 首次运行时显示数据库错误怎么办？

后端首次启动需要初始化数据库：

```bash
# 启动后端后，执行：
curl -X POST http://localhost:8001/init-db
```

---

## 🔧 配置与环境变量

### Q3: 必需的环境变量有哪些？

**后端 (`backend/.env`)**:
```env
DATABASE_URL=sqlite+aiosqlite:///./data/research_tools.db
SECRET_KEY=<随机密钥，运行: python -c "import secrets; print(secrets.token_hex(32))">
PORT=8001
```

**可选（解锁完整功能）**:
```env
GITHUB_TOKEN=<GitHub API Token>        # GitHub 版本追踪
OPENAI_API_KEY=<OpenAI API Key>         # AI 对话和 RAG
REDIS_URL=redis://localhost:6379/0     # 缓存和热门榜单
MEILISEARCH_URL=http://localhost:7700  # 全文搜索
```

**前端 (`frontend/.env.local`)**:
```env
NEXT_PUBLIC_API_URL=http://localhost:8001
```

---

### Q4: GitHub Token 怎么获取？

1. 登录 GitHub → Settings → Developer settings → Personal access tokens → Tokens (classic)
2. 点击 "Generate new token (classic)"
3. 勾选 `repo` 权限（用于读取仓库信息）
4. 生成后复制 Token 填入 `backend/.env` 的 `GITHUB_TOKEN`

> 无 Token 也能运行，但 GitHub 相关功能（版本追踪、Stars 排行）将受限。

---

### Q5: OpenAI API Key 怎么获取？

1. 访问 [OpenAI Platform](https://platform.openai.com/)
2. 注册/登录账号并充值（或使用免费额度）
3. 在 API Keys 页面创建新密钥
4. 填入 `backend/.env` 的 `OPENAI_API_KEY`

> 无 API Key 时，RAG/AI 对话功能不可用，但搜索和工具浏览不受影响。

---

## 🐳 Docker 部署

### Q6: Docker 部署需要哪些前置条件？

- Docker ≥ 20.10
- Docker Compose ≥ 2.0
- 最少 2 核 CPU + 4GB 内存

---

### Q7: `docker-compose up` 报权限错误怎么办？

```bash
# Linux/Mac：确保 Docker 以当前用户运行
sudo usermod -aG docker $USER
newgrp docker

# 或使用 sudo（不推荐生产环境）
sudo docker-compose up -d
```

---

### Q8: Docker 部署后前端无法访问？

1. 检查 nginx 是否正常启动：
   ```bash
   docker-compose logs nginx
   ```

2. 检查前端容器是否正常运行：
   ```bash
   docker-compose ps
   ```

3. 确认端口未被占用（默认 80）：
   ```bash
   lsof -i :80
   ```

---

## 🗄️ 数据库

### Q9: 如何迁移 SQLite 到 PostgreSQL（生产环境）？

```bash
# 1. 在 `backend/.env` 中设置 PostgreSQL 连接
DATABASE_URL=postgresql://user:pass@postgres:5432/research_tools

# 2. 运行迁移脚本
docker-compose exec backend python scripts/migrate_db.py --env production

# 3. 可选：使用 pgloader 迁移数据
pgloader source.db 'postgresql://user:pass@localhost/research_tools'
```

---

### Q10: 数据库文件损坏怎么办？

```bash
# 停止服务
docker-compose down

# 备份现有数据（如果有）
cp -r ./data ./data_backup

# 删除旧数据库重新初始化
rm -f backend/data/research_tools.db
docker-compose up -d backend
curl -X POST http://localhost:8001/init-db
```

---

### Q11: 如何查看数据库内容？

```bash
# 使用 Docker 进入后端容器
docker-compose exec backend bash

# 启动 SQLite
sqlite3 data/research_tools.db

# 查询示例
sqlite> SELECT id, name, status FROM tools LIMIT 5;
sqlite> .schema tools
sqlite> .quit
```

---

## 🔍 搜索和缓存

### Q12: 搜索结果为空？

1. 确认 Meilisearch 已启动：
   ```bash
   curl http://localhost:7700/health
   ```

2. 手动同步工具到 Meilisearch：
   ```bash
   curl -X POST http://localhost:8001/api/tools/sync/meilisearch
   ```

3. 检查工具状态是否为 `approved`（未批准的工具有 `pending` 状态，不显示在搜索中）

---

### Q13: 排行榜数据不更新？

Redis 记录的是实时访问统计，新工具需要积累访问量才会出现在热门榜单中。

清理 Redis 缓存并重新统计：
```bash
docker-compose exec redis redis-cli FLUSHDB
```

---

## 🤖 AI / RAG 功能

### Q14: AI 对话回复很慢？

1. 检查 API Key 额度：`https://platform.openai.com/usage`
2. 切换到更快的模型：在 `backend/app/core/config.py` 中调整 `OPENAI_MODEL`
3. 检查网络延迟：后端服务器到 OpenAI API 的网络质量

---

### Q15: AI 推荐结果不准确？

RAG 推荐依赖 `tool_vectors` 向量表。确保：
1. 数据库中有足够的工具数据（至少 10 条）
2. `tool_vectors` 表不为空
3. `OPENAI_API_KEY` 配置正确

---

## 🌐 多语言

### Q16: 如何添加新语言？

1. **后端**: 在 `ui_translations` 表中插入新语言条目
2. **前端**: 在 `lib/api.ts` 的 `getTranslations` 函数中添加 locale 支持
3. **数据库**: 在 `categories` 表中添加对应语言的翻译

---

### Q17: 工具描述显示不正确？

工具描述存储在 `tool_translations` 表中，每个工具每种语言一条记录。

检查数据库：
```sql
SELECT * FROM tool_translations WHERE tool_id = ? AND locale = 'zh';
```

---

## 🔒 安全

### Q18: 前端代码能看到 API Key 吗？

**不能**。API Key 只存在于后端 `.env` 文件和数据库 `system_settings` 表中。

- 前端所有请求发往 `/api/*` 端点
- Key 相关的操作（如 GitHub 爬取、AI 推理）**在后端完成**
- 前端只接收处理后的结果

---

### Q19: JWT Token 存在哪里？安全吗？

Token 存在浏览器 `localStorage`，随请求头 `Authorization: Bearer <token>` 发送。

**风险**: XSS 攻击可能窃取 token
**缓解**: Token 设置短期过期（默认 7 天），配合 refresh token 机制

> 生产环境建议：考虑使用 HttpOnly Cookie 存储 Token（需要后端改造）

---

## 🐛 故障排查

### Q20: 页面空白或白屏？

1. 清除浏览器缓存
2. 检查浏览器控制台错误（F12 → Console）
3. 确认后端 API 可访问：`curl http://localhost:8001/health`
4. 检查前端环境变量 `NEXT_PUBLIC_API_URL` 是否正确

---

### Q21: 502 Bad Gateway？

```bash
# 1. 确认后端正常运行
docker-compose ps backend

# 2. 检查后端日志
docker-compose logs backend

# 3. 重启 nginx
docker-compose restart nginx
```

---

### Q22: 端口被占用怎么办？

```bash
# 查找占用端口的进程
# Linux: lsof -i :8001
# Windows: netstat -ano | findstr :8001

# 杀掉进程后重试，或修改 .env 中的 PORT
```

---

## 📊 运维

### Q23: 如何查看日志？

```bash
# Docker Compose 日志
docker-compose logs -f backend
docker-compose logs -f frontend
docker-compose logs -f nginx

# 直接查看日志文件（如果配置了 volume）
cat ./logs/backend.log
```

---

### Q24: 如何备份数据？

```bash
# SQLite 数据库备份
cp backend/data/research_tools.db backup/research_tools_$(date +%Y%m%d).db

# Docker volume 备份
docker-compose stop postgres
tar -czf postgres_backup.tar.gz ./postgres_data
docker-compose start postgres

# Redis 数据备份
docker-compose exec redis redis-cli BGSAVE
```

---

### Q25: 如何更新到最新版本？

```bash
# 拉取最新代码
git pull upstream main

# 重新构建镜像
docker-compose build --no-cache

# 运行数据库迁移（如有）
docker-compose exec backend python scripts/migrate_db.py

# 重启服务
docker-compose down
docker-compose up -d
```

---

## ❓ 其他问题

### Q26: 开发时修改代码不生效？

```bash
# 后端（uvicorn --reload 已开启自动重载，如未开启）：
docker-compose restart backend

# 前端
cd frontend && npm run build

# 或清除 Next.js 缓存
rm -rf frontend/.next
npm run dev
```

---

### Q27: 如何联系维护者？

- GitHub Issues: https://github.com/<owner>/<repo>/issues
- 提交 Bug 或功能建议前，请先搜索是否已有类似问题

---

### Q28: 贡献代码有什么激励？

所有贡献者将在项目 Contributors 页面展示！
提交有价值的 PR 将有机会获得：
- 代码 Review 反馈
- 项目架构设计讨论邀请
- 核心贡献者资格

---

*没有找到答案？* 请在 [GitHub Issues](https://github.com/<owner>/<repo>/issues/new) 中提问！
