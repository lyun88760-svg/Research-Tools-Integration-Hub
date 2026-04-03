# 🔥 AI科研工具平台 - 第四阶段开发计划

**制定日期**: 2026-04-03
**项目经理**: 风哥
**执行人**: 老王（全栈工程师）
**当前项目状态**: 完成度 92%，代码质量 8.6/10，测试覆盖率 70%

---

## 📊 项目现状分析

### 已完成功能
- ✅ Meilisearch 全文搜索（后端）
- ✅ Redis 缓存（后端）
- ✅ 工具评分和排行榜（后端）
- ✅ AI 流式响应（后端 + 前端 ChatV2）
- ✅ 三层架构（Repository + Service + Router）
- ✅ 速率限制、日志、错误处理
- ✅ 健康检查
- ✅ 基础测试用例 16 个（覆盖率 70%）

### 已实现但未完成的功能
- ⚠️ 评论功能：**后端 API 完整**，前端**未集成**
- ⚠️ 用户收藏：**前端本地实现**，**后端无同步 API**
- ⚠️ 浏览历史：**前后端均未实现**

### 未实现功能
- ❌ 分享功能
- ❌ 工具提交审核（提交 + 管理员审核）
- ❌ 高级搜索优化
- ❌ 性能监控详细化
- ❌ Sentry 错误追踪
- ❌ CI/CD 自动化
- ❌ SEO 优化
- ❌ 生产部署配置

---

## 🎯 开发计划

### 第一阶段：核心功能收尾（Week 1-2）

#### 任务 1.1：评论功能前端集成（高优先级）
**依赖**: 评论 API 已完成（backend\app\api\comments.py）
**工作量**: 3 天

**Backend 补充**:
- 评论通知（工具作者收到新评论时通知）
- 评论排序（按时间/评分）

**Frontend 新增**:
- `components/tools/CommentSection.tsx` - 评论区域组件
- `components/tools/CommentItem.tsx` - 单条评论
- `components/tools/CommentForm.tsx` - 评论表单
- `app/tools/[id]/page.tsx` - 工具详情页（**目前缺失**）
- 集成评论到工具详情页

**任务验收**:
- [ ] 工具详情页正常访问 `/tools/{id}`
- [ ] 用户可发表/查看/删除评论
- [ ] 评论列表分页加载

---

#### 任务 1.2：用户收藏后端同步（高优先级）
**依赖**: 前端 favorites 页面已实现
**工作量**: 2 天

**Backend 新增**:
- `app/api/favorites.py` - 收藏 API
  - `GET /api/favorites` - 获取用户收藏列表
  - `POST /api/favorites/{tool_id}` - 添加收藏
  - `DELETE /api/favorites/{tool_id}` - 取消收藏
- `app/models/user.py` - 新增 `user_favorites` 表

**Frontend 改动**:
- `lib/api.ts` - 添加 favorites API 调用
- `lib/store.ts` - 改用后端同步（替代纯本地 Zustand）
- 工具卡片收藏按钮对接后端

**任务验收**:
- [ ] 登录用户收藏数据云端同步
- [ ] 换设备后收藏不丢失

---

#### 任务 1.3：浏览历史功能（高优先级）
**依赖**: 无
**工作量**: 2 天

**Backend 新增**:
- `app/api/history.py` - 浏览历史 API
  - `GET /api/history` - 获取浏览历史
  - `POST /api/history/{tool_id}` - 记录浏览
  - `DELETE /api/history/{id}` - 删除单条
  - `DELETE /api/history` - 清空全部
- `app/models/user.py` - 新增 `browse_history` 表

**Frontend 新增**:
- `app/history/page.tsx` - 浏览历史页面
- Header 导航加入"浏览历史"入口
- 工具详情页自动触发浏览记录

**任务验收**:
- [ ] 可查看近期浏览的工具
- [ ] 最多保留 100 条，自动清理旧记录

---

#### 任务 1.4：测试覆盖率提升（高优先级）
**当前**: 16 个测试用例，覆盖率 70%
**目标**: 覆盖率达 80%+
**工作量**: 2 天

**补充测试用例**:
- `tests/test_services.py` - Service 层测试（Redis/Meilisearch Mock）
- `tests/test_comments.py` - 评论 CRUD 测试
- `tests/test_ranking.py` - 排行榜算法测试
- `tests/test_auth.py` - 认证授权测试

**任务验收**:
- [ ] `pytest --cov=app --cov-report=term` 显示覆盖率 ≥ 80%
- [ ] 所有新增 API 有对应测试

---

### 第二阶段：社区与商业化功能（Week 3-4）

#### 任务 2.1：工具提交与审核（中优先级）
**工作量**: 4 天

**Backend 新增**:
- `app/api/tool_submissions.py` - 工具提交 API
  - `POST /api/submissions` - 用户提交工具
  - `GET /api/submissions` - 查看自己的提交（分页）
- `app/api/tools_admin.py` - 管理员审核 API（已存在部分）
  - `GET /admin/submissions/pending` - 待审核列表
  - `POST /admin/submissions/{id}/approve` - 审核通过
  - `POST /admin/submissions/{id}/reject` - 审核拒绝
- `app/models/tool_submission.py` - 新增提交记录表

**Frontend 新增**:
- `app/submit/page.tsx` - 工具提交页面
- `app/admin/tools/submissions/page.tsx` - 管理员审核页面
- Header 导航加入"提交工具"入口

**任务验收**:
- [ ] 用户可提交工具（含名称、描述、链接等）
- [ ] 管理员可审核通过/拒绝
- [ ] 审核结果通知用户

---

#### 任务 2.2：分享功能（中优先级）
**工作量**: 2 天

**Backend 改动**:
- 工具详情 `GET /api/tools/{id}` 增加 `share_url` 字段
- 生成永久分享链接（可指定有效期）

**Frontend 新增**:
- 工具详情页"分享"按钮（集成剪贴板复制 + 社交分享）
- `components/tools/ShareButton.tsx`

**任务验收**:
- [ ] 一键复制分享链接
- [ ] 分享链接可正常打开工具详情

---

#### 任务 2.3：高级搜索优化（中优先级）
**工作量**: 2 天

**优化内容**:
- 搜索词高亮（Meilisearch 高亮功能）
- 搜索建议/补全（autocomplete）
- 分类 + 多标签组合过滤
- 搜索历史记录（本地）

**任务验收**:
- [ ] 搜索结果关键词高亮
- [ ] 支持按多分类/标签筛选

---

### 第三阶段：运维与部署（Week 5-6）

#### 任务 3.1：性能监控详细化（中优先级）
**工作量**: 2 天

**新增**:
- `backend/app/api/monitoring.py` 增强
  - 请求耗时 P50/P95/P99
  - Meilisearch/Redis 连接状态
  - 数据库慢查询日志
- 可选接入 Prometheus 格式 metrics

**任务验收**:
- [ ] `/metrics` 端点输出 Prometheus 格式数据

---

#### 任务 3.2：Sentry 错误追踪（低优先级）
**工作量**: 1 天

**接入**:
- Backend: `pip install sentry-sdk[fastapi]`
- Frontend: Next.js Sentry 插件
- `SENTRY_DSN` 环境变量配置

**任务验收**:
- [ ] 生产环境错误自动上报到 Sentry

---

#### 任务 3.3：CI/CD 自动化（低优先级）
**工作量**: 2 天

**新增文件**:
- `.github/workflows/test.yml` - PR 时自动运行 pytest + pytest-cov
- `.github/workflows/deploy.yml` - main 分支自动部署

**任务验收**:
- [ ] PR 必须通过测试才能合并
- [ ] main 分支自动部署到服务器

---

#### 任务 3.4：SEO 优化（低优先级）
**工作量**: 1 天

**优化项**:
- Next.js metadata（title/description/OG）
- 工具详情页生成静态 HTML（SSG）
- sitemap.xml 生成
- robots.txt

**任务验收**:
- [ ] Google 搜索能收录工具详情页

---

#### 任务 3.5：部署配置优化（低优先级）
**工作量**: 2 天

**优化项**:
- `docker-compose.yml` 添加 production 模式
- `nginx.conf` 反向代理配置
- `.env.production` 示例文件
- Gunicorn/Uvicorn 生产启动配置

**任务验收**:
- [ ] `docker-compose -f docker-compose.yml -f docker-compose.prod.yml up` 可正常启动

---

## 📅 总体时间表

| 阶段 | 周期 | 任务 | 优先级 |
|------|------|------|--------|
| **第一阶段** | Week 1-2 | 评论前端集成 | 高 |
| | | 用户收藏后端同步 | 高 |
| | | 浏览历史功能 | 高 |
| | | 测试覆盖率提升 | 高 |
| **第二阶段** | Week 3-4 | 工具提交审核 | 中 |
| | | 分享功能 | 中 |
| | | 高级搜索优化 | 中 |
| **第三阶段** | Week 5-6 | 性能监控详细化 | 中 |
| | | Sentry 错误追踪 | 低 |
| | | CI/CD 自动化 | 低 |
| | | SEO 优化 | 低 |
| | | 部署配置优化 | 低 |

**预计总工期**: 6 周

---

## 📋 任务分配表（老王）

| # | 任务 | 工期 | 依赖 | 验收标准 |
|---|------|------|------|----------|
| 1 | 评论前端集成 | 3天 | API已完成 | 工具详情页评论正常 |
| 2 | 用户收藏后端同步 | 2天 | favorites前端已完成 | 云端同步不丢收藏 |
| 3 | 浏览历史功能 | 2天 | 无 | 可查100条浏览记录 |
| 4 | 测试覆盖率提升 | 2天 | 无 | 覆盖率 ≥ 80% |
| 5 | 工具提交审核 | 4天 | 无 | 提交→审核全流程 |
| 6 | 分享功能 | 2天 | 任务1 | 链接可复制分享 |
| 7 | 高级搜索优化 | 2天 | Meilisearch已接入 | 高亮+多标签筛选 |
| 8 | 性能监控详细化 | 2天 | 无 | Prometheus metrics |
| 9 | Sentry 错误追踪 | 1天 | 无 | 错误自动上报 |
| 10 | CI/CD 自动化 | 2天 | 无 | PR自动测试 |
| 11 | SEO 优化 | 1天 | 任务1 | sitemap+OG标签 |
| 12 | 部署配置优化 | 2天 | 无 | 生产Docker启动 |

---

## ⚠️ 风险提示

1. **评论功能前端集成** - 工具详情页 `app/tools/[id]/page.tsx` 目前不存在，需要新建，这是最大风险点
2. **Meilisearch 搜索优化** - 依赖 Meilisearch 服务稳定运行
3. **CI/CD** - 需要有可用的部署服务器和仓库写权限

---

## ✅ 验收总则

- 每个任务完成后，老王需提交 PR 并在群里通知风哥 review
- 测试覆盖率不达标不合并
- 新 API 必须有对应的单元测试
