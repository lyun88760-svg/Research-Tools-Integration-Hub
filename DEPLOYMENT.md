# 部署指南

> 科研助手-工具集成平台 - 生产环境部署文档

---

## 目录

- [环境要求](#环境要求)
- [快速部署 (Docker Compose)](#快速部署-docker-compose)
- [手动部署](#手动部署)
- [环境变量配置](#环境变量配置)
- [数据库迁移](#数据库迁移)
- [Nginx 反向代理配置](#nginx-反向代理配置)
- [SSL 证书配置](#ssl-证书配置)
- [运维监控](#运维监控)
- [故障排查](#故障排查)

---

## 环境要求

| 组件 | 最低配置 | 推荐配置 |
|------|----------|----------|
| CPU | 2 核 | 4 核+ |
| 内存 | 4 GB | 8 GB+ |
| 磁盘 | 20 GB | 50 GB+ |
| Docker | 20.10+ | 最新版 |
| Docker Compose | 2.0+ | 最新版 |

---

## 快速部署 (Docker Compose)

### 1. 克隆项目

```bash
git clone <repository-url>
cd research-tools-platform
```

### 2. 配置环境变量

```bash
# 复制生产环境配置模板
cp .env.production .env

# 编辑 .env 文件，填入实际值
nano .env
```

**必须修改的配置项:**

```env
# 数据库密码 (强密码)
POSTGRES_PASSWORD=your-very-secure-password-here

# JWT 密钥 (使用以下命令生成)
# openssl rand -hex 32
SECRET_KEY=your-generated-secret-key-here

# Meilisearch 主密钥
MEILISEARCH_KEY=your-meilisearch-master-key-here

# OpenAI API Key (用于 RAG 功能)
OPENAI_API_KEY=sk-your-openai-key-here
```

### 3. 启动服务 (生产模式)

```bash
# 使用 production profile 启动所有服务
docker-compose --profile production up -d

# 查看服务状态
docker-compose ps

# 查看日志
docker-compose logs -f backend
```

### 4. 验证部署

```bash
# API 健康检查
curl http://localhost:8000/health

# 前端访问
curl http://localhost:3000

# 通过 Nginx 访问 (如果已配置)
curl http://localhost/
```

---

## 手动部署

### Backend (FastAPI + Gunicorn)

#### 1. 安装依赖

```bash
cd backend

# 创建虚拟环境
python -m venv venv
source venv/bin/activate  # Linux/Mac
# 或: .\venv\Scripts\activate  # Windows

# 安装依赖
pip install -r requirements.txt
```

#### 2. 安装 Gunicorn

```bash
pip install gunicorn
```

#### 3. 配置环境变量

```bash
cp .env.example .env
# 编辑 .env 填入实际值
```

#### 4. 数据库迁移

```bash
# 开发环境 (SQLite)
python scripts/migrate_db.py

# 生产环境 (PostgreSQL)
python scripts/migrate_db.py --env production
```

#### 5. 启动服务

```bash
# 直接启动 (开发)
uvicorn app.main:app --host 0.0.0.0 --port 8000 --reload

# Gunicorn 启动 (生产)
gunicorn app.main:app \
    --bind 0.0.0.0:8000 \
    --workers 4 \
    --worker-class uvicorn.workers.UvicornWorker \
    --timeout 120 \
    --keep-alive 5 \
    --access-logfile - \
    --error-logfile -
```

### Frontend (Next.js)

#### 1. 安装依赖

```bash
cd frontend
npm install
```

#### 2. 构建生产版本

```bash
NEXT_PUBLIC_API_URL=http://localhost:8000 \
NEXT_PUBLIC_APP_URL=http://localhost:3000 \
npm run build
```

#### 3. 启动服务

```bash
# 生产模式 (需要 Node.js 服务器)
npm start

# 或使用 PM2
pm2 start npm --name "frontend" -- start
```

---

## 环境变量配置

### Backend 环境变量

| 变量名 | 必填 | 默认值 | 说明 |
|--------|------|--------|------|
| `ENVIRONMENT` | 是 | `production` | 运行环境 |
| `DATABASE_URL` | 是 | - | PostgreSQL 连接 URL |
| `REDIS_URL` | 否 | `redis://localhost:6379/0` | Redis 连接 URL |
| `MEILISEARCH_URL` | 否 | `http://localhost:7700` | Meilisearch 地址 |
| `MEILISEARCH_KEY` | 是 | - | Meilisearch 主密钥 |
| `SECRET_KEY` | 是 | - | JWT 签名密钥 (建议 32+ 字符) |
| `ALGORITHM` | 否 | `HS256` | JWT 算法 |
| `ACCESS_TOKEN_EXPIRE_MINUTES` | 否 | `10080` | Token 过期时间 (7天) |
| `GITHUB_TOKEN` | 否 | - | GitHub API Token |
| `OPENAI_API_KEY` | 否 | - | OpenAI API Key |
| `OPENAI_API_BASE` | 否 | `https://api.openai.com/v1` | OpenAI API 地址 |
| `SENTRY_DSN` | 否 | - | Sentry 错误跟踪 DSN |
| `LOG_LEVEL` | 否 | `INFO` | 日志级别 |
| `DEBUG` | 否 | `false` | 调试模式 |

### Frontend 环境变量

| 变量名 | 必填 | 说明 |
|--------|------|------|
| `NEXT_PUBLIC_API_URL` | 是 | Backend API 地址 |
| `NEXT_PUBLIC_APP_URL` | 是 | 前端应用地址 |

---

## 数据库迁移

### 自动迁移 (推荐)

```bash
cd backend
python scripts/migrate_db.py --env production
```

### 迁移脚本功能

1. **自动检测环境**: 根据 `DATABASE_URL` 判断使用 SQLite 还是 PostgreSQL
2. **创建表结构**: 创建所有模型对应的表
3. **PostgreSQL 扩展**: 自动创建 `uuid-ossp` 和 `vector` 扩展
4. **向量表初始化**: 创建 `tool_vectors` 表和 HNSW 索引
5. **初始数据**: 插入默认分类和管理员账户

### 手动迁移 (SQLite → PostgreSQL)

如果需要从 SQLite 迁移数据到 PostgreSQL:

```python
# 使用 pgloader (推荐)
pgloader source.db 'postgresql://user:pass@localhost/research_tools'
```

---

## Nginx 反向代理配置

### 基本配置

项目已包含 `nginx.conf` 配置文件。

```bash
# 将 nginx.conf 复制到 Nginx 配置目录
sudo cp nginx.conf /etc/nginx/nginx.conf

# 测试配置
sudo nginx -t

# 重载 Nginx
sudo systemctl reload nginx
```

### 目录结构要求

```
project/
├── nginx.conf          # 主配置文件
├── ssl/                # SSL 证书目录
│   ├── fullchain.pem   # 完整证书
│   └── privkey.pem     # 私钥
```

---

## SSL 证书配置

### 使用 Let's Encrypt (推荐)

```bash
# 安装 certbot
sudo apt install certbot python3-certbot-nginx

# 获取证书
sudo certbot --nginx -d your-domain.com

# 自动续期 (certbot 会自动配置)
```

### 自定义证书

将证书文件放入 `ssl/` 目录:

```bash
mkdir -p ssl
cp /path/to/fullchain.pem ssl/
cp /path/to/privkey.pem ssl/
```

然后在 `nginx.conf` 中取消 HTTPS server 块的注释。

---

## 运维监控

### Docker Compose 运维命令

```bash
# 查看所有服务状态
docker-compose ps

# 查看实时日志
docker-compose logs -f [service_name]

# 重启服务
docker-compose restart [service_name]

# 停止所有服务
docker-compose down

# 停止并删除数据卷 (慎用!)
docker-compose down -v
```

### 健康检查

```bash
# Backend
curl http://localhost:8000/health

# Frontend
curl http://localhost:3000

# PostgreSQL
docker-compose exec postgres pg_isready -U research_admin

# Redis
docker-compose exec redis redis-cli ping
```

### 性能监控

- **Prometheus Metrics**: `http://localhost:8000/metrics`
- **Gunicorn Workers**: 建议 2-4 workers per CPU core
- **Redis**: 监控内存使用 `docker-compose exec redis redis-cli info memory`

---

## 故障排查

### 常见问题

#### 1. Backend 启动失败

```bash
# 查看详细日志
docker-compose logs backend

# 常见原因:
# - 数据库连接失败: 检查 DATABASE_URL 和 postgres 服务
# - 端口被占用: lsof -i :8000
# - 依赖缺失: 重新构建镜像 docker-compose build backend
```

#### 2. 数据库迁移失败

```bash
# PostgreSQL 连接测试
docker-compose exec backend python -c "
import asyncio
from app.db.database import engine
asyncio.run(engine.connect().__aenter__())
"

# 手动运行迁移
docker-compose exec backend python scripts/migrate_db.py --env production
```

#### 3. 前端构建失败

```bash
# 清理缓存重新构建
docker-compose build --no-cache frontend

# 检查环境变量
docker-compose exec frontend env | grep NEXT_PUBLIC
```

#### 4. Nginx 502 Bad Gateway

```bash
# 检查后端是否正常运行
docker-compose ps backend

# 检查 Nginx 日志
docker-compose logs nginx

# 检查 upstream 配置
docker-compose exec nginx nginx -t
```

#### 5. Redis 连接失败

```bash
# 测试 Redis 连接
docker-compose exec redis redis-cli -h redis -p 6379 ping

# Backend 重连
docker-compose restart backend
```

### 日志位置

```
docker-compose logs backend      # Backend 日志
docker-compose logs frontend     # Frontend 日志
docker-compose logs nginx         # Nginx 日志
docker-compose logs postgres      # PostgreSQL 日志
docker-compose logs redis         # Redis 日志
```

### 紧急恢复

```bash
# 1. 停止所有服务
docker-compose down

# 2. 备份数据
docker-compose stop postgres
cp -r ./postgres_data ./postgres_data_backup

# 3. 清理并重新创建
docker-compose down -v
docker-compose up -d

# 4. 重新迁移
docker-compose exec backend python scripts/migrate_db.py --env production
```

---

## 安全建议

1. **不要提交 `.env` 文件** 到版本控制
2. **使用强密码** 作为 `SECRET_KEY` 和数据库密码
3. **配置防火墙** 只开放 80/443 端口 (如果使用 Nginx)
4. **定期更新** Docker 镜像和依赖包
5. **配置备份** 定期备份 PostgreSQL 和 Redis 数据
6. **使用 HTTPS** 生产环境必须启用 SSL

---

## 扩展阅读

- [FastAPI 生产部署指南](https://fastapi.tiangolo.com/deployment/)
- [Gunicorn 文档](https://docs.gunicorn.org/)
- [Docker Compose 最佳实践](https://docs.docker.com/compose/compose-file/)
- [Nginx 反向代理配置](https://docs.nginx.com/nginx/admin-guide/load-balancer/http-load-balancer/)
