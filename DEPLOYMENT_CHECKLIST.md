# 部署检查清单

> 科研助手 - 工具集成平台 · 生产环境上线前必读

使用此清单确保所有关键步骤已完成。上线前请逐项核对 ✅

---

## 一、环境准备

### 1.1 服务器要求

- [ ] **操作系统**: Linux (Ubuntu 20.04+) 或 macOS，Windows 仅用于开发
- [ ] **CPU**: ≥ 2 核（推荐 4 核+）
- [ ] **内存**: ≥ 4 GB（推荐 8 GB+）
- [ ] **磁盘**: ≥ 20 GB（SQLite + Redis + Meilisearch 数据增长）
- [ ] **域名**: 已配置 DNS 指向服务器 IP
- [ ] **防火墙**: 开放 80（HTTP）、443（HTTPS）端口

### 1.2 软件依赖

- [ ] **Docker**: `docker --version` ≥ 20.10
- [ ] **Docker Compose**: `docker-compose --version` ≥ 2.0
- [ ] **Git**: `git --version` 最新版
- [ ] **SSL 证书**: Let's Encrypt 或购买证书已准备就绪

---

## 二、代码与配置

### 2.1 代码部署

- [ ] 代码已拉取到服务器：`git clone` 或 `git pull`
- [ ] 不在代码中硬编码任何密钥或密码
- [ ] `docker-compose.yml` 已正确配置

### 2.2 环境变量检查

**`backend/.env`**（以下均为必须项）:

| 变量 | 检查 | 说明 |
|------|------|------|
| `ENVIRONMENT=production` | ✅ | 切换到生产模式 |
| `DATABASE_URL` | ✅ | 生产使用 PostgreSQL |
| `SECRET_KEY` | ✅ | 使用 `openssl rand -hex 32` 生成强密钥 |
| `POSTGRES_PASSWORD` | ✅ | PostgreSQL 强密码（≥ 16 位） |
| `MEILISEARCH_KEY` | ✅ | Meilisearch 主密钥 |
| `GITHUB_TOKEN` | ✅ | GitHub API Token（可选但推荐） |
| `OPENAI_API_KEY` | ✅ | OpenAI API Key（可选，无则无 AI 功能） |
| `REDIS_URL` | ✅ | Redis 连接地址 |
| `SENTRY_DSN` | ✅ | Sentry DSN（可选，用于错误追踪） |

**`frontend/.env.local`**:

| 变量 | 检查 |
|------|------|
| `NEXT_PUBLIC_API_URL` | ✅ 生产环境 API 地址 |
| `NEXT_PUBLIC_APP_URL` | ✅ 生产环境前端地址 |

> ⚠️ **绝对不要** 将 `.env` 文件提交到 Git！

### 2.3 Docker 镜像

- [ ] Docker Hub 账号可访问所需镜像（nginx, postgres, redis, meilisearch）
- [ ] 或已在内网镜像仓库配置好所有镜像
- [ ] `docker-compose build --no-cache` 构建成功（无报错）

---

## 三、数据库

### 3.1 数据库初始化

```bash
# 运行数据库迁移
docker-compose exec backend python scripts/migrate_db.py --env production

# 确认迁移成功
docker-compose exec backend python -c "
from app.models import Tool, User
from app.db.database import async_session
import asyncio
async def check():
    async with async_session() as s:
        result = await s.execute('SELECT COUNT(*) FROM tools')
        print('Tools count:', result.scalar())
asyncio.run(check())
"
```

### 3.2 数据库安全

- [ ] PostgreSQL `pg_hba.conf` 限制只允许应用服务器连接
- [ ] 不使用默认端口 5432（改为高位端口如 65432）
- [ ] 定期备份策略已配置

---

## 四、外部服务

### 4.1 Redis

```bash
# 确认 Redis 正常运行
docker-compose exec redis redis-cli ping
# 应返回: PONG
```

- [ ] Redis 密码已配置（防止未授权访问）
- [ ] `redis.conf` 中 `maxmemory` 设置合理（建议物理内存的 50%）
- [ ] 数据持久化开启（AOF 或 RDB）

### 4.2 Meilisearch

```bash
# 确认 Meilisearch 正常运行
curl http://localhost:7700/health
# 应返回: {"status":"available"}
```

- [ ] Meilisearch Master Key 已设置（不能为空）
- [ ] 索引已创建：`curl -X POST http://localhost:8001/api/tools/sync/meilisearch`

---

## 五、网络与安全

### 5.1 Nginx

- [ ] `nginx.conf` 已复制到 `/etc/nginx/nginx.conf`
- [ ] `nginx -t` 配置测试通过（无语法错误）
- [ ] SSL 证书已配置（HTTPS 可用）
- [ ] HTTP → HTTPS 重定向已设置
- [ ] Gzip 压缩已开启
- [ ] 请求体大小限制：`client_max_body_size 10M;`

### 5.2 安全配置

- [ ] **防火墙**: 仅开放必要端口（80, 443, SSH）
- [ ] **SSH**: 使用密钥登录，禁用密码登录
- [ ] **CORS**: 后端 CORS 白名单只包含前端域名
- [ ] **Rate Limiting**: Nginx 或后端限流已启用
- [ ] **SECRET_KEY**: 不使用默认或弱密钥

### 5.3 HTTPS 验证

```bash
# 确认 HTTPS 可用（替换 your-domain.com）
curl -I https://your-domain.com

# 检查证书有效期
openssl s_client -connect your-domain.com:443 -showcerts | openssl x509 -noout -dates
```

---

## 六、运维验证

### 6.1 健康检查

```bash
# 后端健康检查
curl http://localhost:8000/health

# 预期响应: {"status":"healthy","database":"connected",...}

# 前端健康检查
curl -I http://localhost:3000

# Nginx 反向代理检查
curl -I http://localhost/

# PostgreSQL 检查
docker-compose exec postgres pg_isready -U research_admin

# Redis 检查
docker-compose exec redis redis-cli ping
```

### 6.2 日志验证

- [ ] 后端日志无 ERROR 级别输出
- [ ] Nginx 访问日志正常记录
- [ ] Docker 日志可正常查看：`docker-compose logs --tail=100`

### 6.3 功能验证清单

```
[ ] 首页加载正常，大图轮播显示
[ ] 工具搜索返回结果
[ ] 用户注册和登录成功
[ ] 工具详情页正常显示
[ ] AI 对话功能正常（如已配置 API Key）
[ ] GitHub Stars 数据正常显示
[ ] 管理后台可访问（管理员账号）
```

---

## 七、备份与恢复

### 7.1 备份策略

- [ ] **数据库**: 每日自动备份，备份文件存储在独立存储
- [ ] **Redis**: AOF 持久化开启，定期备份 `.rdb` 文件
- [ ] **文件**: `uploads/` 等用户上传目录已加入备份

### 7.2 恢复测试

- [ ] 已在测试环境中验证备份可正常恢复
- [ ] 恢复步骤文档化（时间 < 30 分钟）

---

## 八、监控与告警

- [ ] **Sentry**: 前端和后端错误追踪已配置
- [ ] **Prometheus Metrics**: `http://localhost:8000/metrics` 可访问
- [ ] **磁盘告警**: 磁盘使用率 > 80% 时有告警
- [ ] **内存告警**: 内存使用率 > 85% 时有告警
- [ ] **日志监控**: ERROR 日志增加时有告警

---

## 九、法律与合规

- [ ] **隐私政策**: `/privacy` 页面已填写并上线
- [ ] **服务条款**: `/terms` 页面已填写并上线（如有）
- [ ] **Cookie 声明**: 符合 GDPR/CNPD 等法规（如面向欧盟/中国用户）
- [ ] **数据存储**: 符合当地数据保护法规

---

## 十、上线前最终确认

### 命令执行清单

```bash
# 1. 构建镜像（无缓存）
docker-compose build --no-cache

# 2. 启动所有服务
docker-compose up -d

# 3. 确认所有服务运行中
docker-compose ps

# 4. 健康检查
curl http://localhost:8000/health
curl -I http://localhost/

# 5. 查看日志确认无 ERROR
docker-compose logs --tail=50 | grep -i error

# 6. 开放外部访问
# 配置域名 DNS 指向服务器 IP
# 开放防火墙: sudo ufw allow 80/tcp && sudo ufw allow 443/tcp
```

### 联系人清单

- [ ] 运维联系人记录在案
- [ ] 紧急停机步骤已文档化
- [ ] 回滚方案已测试（`docker-compose down && git checkout <prev-tag> && docker-compose up -d`）

---

## 🚀 完成后

恭喜！所有检查项均已 ✅。

上线后请：
1. 监控系统运行状态 24-48 小时
2. 收集用户反馈
3. 定期运行 `docker-compose pull` 更新依赖镜像
4. 定期检查证书有效期（Let's Encrypt 90 天）

---

*检查清单版本: 1.0 | 最后更新: 2026-04-03*
