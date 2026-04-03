# 贡献指南

感谢您对科研助手项目的兴趣！🎉 我们欢迎任何形式的贡献，包括但不限于：

- 🐛 报告 Bug
- 💡 提出新功能建议
- 📖 完善文档
- 🔧 提交代码改进
- 🌐 翻译 UI 文本

---

## 开发环境搭建

### 前置条件

- Node.js ≥ 18.x
- Python ≥ 3.11
- Git
- Docker (可选，用于本地开发数据库等)

### Fork & Clone

```bash
# 1. Fork 本仓库到您的 GitHub 账户

# 2. 克隆您 fork 的仓库
git clone https://github.com/<your-username>/<repo-name>.git
cd <repo-name>

# 3. 添加上游远程
git remote add upstream https://github.com/<original-owner>/<repo-name>.git
```

### 启动开发服务

```bash
# 后端
cd backend
python -m venv venv
source venv/bin/activate   # Windows: .\venv\Scripts\activate
pip install -r requirements.txt
uvicorn app.main:app --reload --port 8001

# 前端 (新开终端)
cd frontend
npm install
npm run dev
```

---

## 分支管理

我们使用 Git Flow 简化分支策略：

```
main          ← 生产环境代码
develop       ← 开发主分支（默认提交 PR 的目标分支）
feat/xxx      ← 新功能分支
fix/xxx       ← Bug 修复分支
docs/xxx      ← 文档改进分支
```

### 创建分支

```bash
# 从 develop 创建新功能分支
git checkout develop
git pull upstream develop
git checkout -b feat/add-dark-mode

# 从 develop 创建修复分支
git checkout -b fix/login-redirect-bug
```

### 提交规范

使用 [Conventional Commits](https://www.conventionalcommits.org/) 格式：

```
<type>(<scope>): <subject>

[optional body]

[optional footer]
```

**Type 类型**:

| 类型 | 说明 |
|------|------|
| `feat` | 新功能 |
| `fix` | Bug 修复 |
| `docs` | 文档修改 |
| `style` | 代码格式（不影响功能） |
| `refactor` | 重构（不修 bug 不加功能） |
| `perf` | 性能优化 |
| `test` | 测试相关 |
| `chore` | 构建/工具/依赖更新 |

**示例**:

```bash
git commit -m "feat(tools): add download count sorting"
git commit -m "fix(auth): resolve token refresh race condition"
git commit -m "docs(readme): update deployment instructions"
```

---

## 代码规范

### Python (Backend)

- 遵循 **PEP 8** 代码风格
- 使用 **type hints** 注解所有函数参数和返回值
- 所有公共 API 需要 **docstring** 说明
- 导入排序：`标准库 → 第三方库 → 本地模块`，每组之间空一行

```python
# Good
from typing import Optional, List
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.security import get_current_user
from app.schemas.tool import ToolResponse
from app.services.tool_service import ToolService

router = APIRouter(prefix="/tools", tags=["Tools"])


async def get_tools(
    category_id: Optional[int] = None,
    limit: int = 20,
) -> List[ToolResponse]:
    """获取工具列表，支持分类过滤和分页。
    
    Args:
        category_id: 分类 ID，可选
        limit: 返回数量，默认 20
    
    Returns:
        工具列表
    """
    ...
```

### TypeScript (Frontend)

- 遵循 **ESLint** 和 **Prettier** 配置
- 组件使用 **函数式组件** + **TypeScript 类型**
- 避免使用 `any`，优先使用具体类型

```typescript
// Good
interface ToolCardProps {
  id: number
  name: string
  nameZh: string
  logoUrl: string
  githubStars: number
  ratingAvg: number
}

export function ToolCard({ id, name, nameZh, logoUrl, githubStars, ratingAvg }: ToolCardProps) {
  // ...
}
```

### 前端组件规范

- 组件文件使用 **PascalCase**：`ToolCard.tsx`
- 类型定义放在同文件或 `types/` 目录
- 样式使用 **Tailwind CSS**，避免内联 style
- Shadcn UI 组件放在 `components/ui/`

---

## 测试要求

### Backend 测试

```bash
cd backend

# 运行所有测试
pytest -v

# 带覆盖率
pytest --cov=app --cov-report=html

# 指定测试文件
pytest tests/test_api.py -v
```

新增功能必须附带测试用例，测试文件放在 `backend/tests/`。

### Frontend 测试

```bash
cd frontend
npm test
```

---

## Pull Request 流程

### 1. 保持同步

提交 PR 前，确保您的分支与上游 `develop` 同步：

```bash
git checkout develop
git pull upstream develop
git checkout feat/your-branch
git rebase develop
```

### 2. 推送分支

```bash
git push origin feat/your-branch
```

### 3. 创建 PR

在 GitHub 上创建 Pull Request，填写以下信息：

- **标题**: 使用 Conventional Commits 格式
- **描述**: 说明改了什么、为什么改、怎么测试
- **截图**: UI 改动请附上前后对比截图
- **关联 Issue**: 如有相关 Issue，使用 `Fixes #123` 关联

### 4. Code Review

- 等待维护者 Review，可能会要求修改
- 收到 Review 意见后，请礼貌回复并尽快处理
- 修改后请重新推送，无需关闭 PR

### 5. 合并

合并由维护者完成，PR 合并后可以删除分支：

```bash
git checkout develop
git pull upstream develop
git branch -d feat/your-branch   # 删除本地分支
git push origin --delete feat/your-branch  # 删除远程分支
```

---

## Bug 报告

提交 Bug 报告时，请使用 GitHub Issues 并提供以下信息：

1. **问题简述**: 一句话描述
2. **复现步骤**: 清晰的步骤说明
3. **预期行为**: 应该是什么样的
4. **实际行为**: 实际发生了什么
5. **环境信息**: 浏览器版本、操作系统、后端版本等
6. **日志/截图**: 相关日志或截图

---

## 新功能建议

提交功能建议时，请说明：

1. **解决的问题**: 这个功能解决什么痛点？
2. **使用场景**: 描述典型用户如何使用
3. **可能的实现方案**: 您对实现有什么想法？
4. **替代方案**: 有没有其他解决方案？

---

## 翻译贡献

帮助我们翻译 UI 文本到更多语言！

### 添加新语言

1. 在后端 `ui_translations` 表中添加新语言条目
2. 前端 `lib/api.ts` 中添加语言加载逻辑
3. 在 `app/page.tsx` 语言切换器中添加选项

---

## 行为准则

- 尊重所有贡献者，使用友善的语言
- 对不同的实现方案保持开放心态
- 聚焦于代码和项目本身，而非个人
- 帮助新手，给出建设性的 Review 意见

---

## 许可证

贡献代码即表示您同意您的代码将基于 [MIT License](LICENSE) 开源。

---

**有问题？** 欢迎在 GitHub Issues 中提问，或提交 PR 讨论！
