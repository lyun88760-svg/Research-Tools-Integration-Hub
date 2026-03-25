# AI 助手实现计划

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** 为平台实现具备"思考能力"的 AI 助手，支持思维链展示、流式输出、Markdown 渲染

**Architecture:** 模块化设计，将检索逻辑（Retriever）与对话逻辑（LLMService）解耦，通过 SSE 流式传输推理步骤和响应内容

**Tech Stack:** Python (FastAPI), Next.js 16 (React 19), SSE, react-markdown, react-syntax-highlighter

---

## 文件结构

```
backend/app/services/
├── llm_service.py          # LLM 服务抽象层 (新建)
├── rag_service.py          # 现有 RAG 服务 (修改)

frontend/components/tools/
├── ThinkingChain.tsx       # 思维链组件 (新建)
├── MessageRenderer.tsx     # Markdown 渲染组件 (新建)
├── AIChat.tsx             # 现有 AI 聊天组件 (修改)

backend/app/api/
├── rag.py                 # SSE 流式端点 (修改)

frontend/lib/
├── store.ts               # Chat 状态管理 (修改)

frontend/types/
├── index.ts               # 类型定义 (修改)
```

---

## 任务 1: LLMService 多模型支持

**Files:**
- Create: `backend/app/services/llm_service.py`
- Modify: `backend/app/services/rag_service.py:1-50` (imports)
- Test: `backend/app/services/test_llm_service.py`

- [ ] **Step 1: 创建 LLMProvider 抽象基类**

```python
# backend/app/services/llm_service.py
from abc import ABC, abstractmethod
from typing import List, Dict, AsyncGenerator, Optional
import os

class LLMProvider(ABC):
    """LLM Provider 抽象基类"""

    @abstractmethod
    async def chat(
        self,
        messages: List[Dict[str, str]],
        model: Optional[str] = None,
        stream: bool = True
    ) -> AsyncGenerator[Dict, None]:
        """发送对话请求"""
        pass

    @abstractmethod
    async def reasoning(
        self,
        prompt: str,
        model: Optional[str] = None,
        stream: bool = True
    ) -> AsyncGenerator[Dict, None]:
        """思维链推理 - 支持 DeepSeek Reasoner"""
        pass
```

- [ ] **Step 2: 创建 DeepSeekProvider**

```python
class DeepSeekProvider(LLMProvider):
    """DeepSeek 提供者"""

    def __init__(self, api_key: str, api_base: str = "https://api.deepseek.com"):
        self.api_key = api_key
        self.api_base = api_base

    async def chat(self, messages, model="deepseek-chat", stream=True):
        # 实现 DeepSeek Chat API 调用
        pass

    async def reasoning(self, prompt, model="deepseek-reasoner", stream=True):
        # 实现 DeepSeek Reasoner API 调用 (如果可用)
        pass
```

- [ ] **Step 3: 创建 OpenAIProvider**

```python
class OpenAIProvider(LLMProvider):
    """OpenAI 提供者"""

    def __init__(self, api_key: str, api_base: str = "https://api.openai.com/v1"):
        self.api_key = api_key
        self.api_base = api_base

    async def chat(self, messages, model="gpt-4", stream=True):
        # 实现 OpenAI Chat API 调用
        pass
```

- [ ] **Step 4: 创建 LLMService 主服务类**

```python
class LLMService:
    """统一 LLM 服务"""

    PROVIDERS = {
        "deepseek": DeepSeekProvider,
        "openai": OpenAIProvider,
        "zhipu": ZhipuProvider,
    }

    def __init__(self, provider_type: str, api_key: str, api_base: str = None, default_model: str = None):
        provider_class = self.PROVIDERS.get(provider_type)
        if not provider_class:
            raise ValueError(f"Unknown provider: {provider_type}")
        self.provider = provider_class(api_key, api_base)
        self.default_model = default_model

    async def chat_with_context(
        self,
        query: str,
        context: List[Dict],
        stream: bool = True
    ) -> AsyncGenerator[Dict, None]:
        """带上下文的对话"""
        # 构建 prompt
        context_str = "\n".join([
            f"- {item['name']}: {item['description']}"
            for item in context
        ])
        prompt = f"""基于以下工具信息回答用户问题：

工具列表：
{context_str}

用户问题：{query}

请根据工具信息给出推荐，并解释原因。"""

        messages = [
            {"role": "system", "content": "你是一个专业的科研工具推荐助手。"},
            {"role": "user", "content": prompt}
        ]

        async for chunk in self.provider.chat(messages, model=self.default_model, stream=stream):
            yield chunk
```

- [ ] **Step 5: 提交代码**

```bash
git add backend/app/services/llm_service.py
git commit -m "feat(ai): add LLMService with multi-provider support (DeepSeek, OpenAI, Zhipu)"
```

---

## 任务 2: SSE 流式端点

**Files:**
- Modify: `backend/app/api/rag.py` (新增 /chat/stream 端点)
- Modify: `backend/app/services/rag_service.py` (集成 LLMService)

- [ ] **Step 1: 添加 SSE 端点到 rag.py**

```python
@router.post("/chat/stream")
async def ai_chat_stream(request: AIChatRequest):
    """
    AI 对话式推荐 (流式响应)
    """
    async def generate():
        # 1. 检索相关工具
        yield {
            "event": "thinking",
            "data": {"step": "retrieval", "content": "正在检索相关工具..."}
        }

        async with async_session_maker() as db:
            results = await rag_service.search_tools(
                query=request.message,
                top_k=5,
                db=db
            )

        # 2. 返回工具列表
        tools_data = [r.model_dump() for r in results]
        yield {
            "event": "tools",
            "data": {"tools": tools_data}
        }

        # 3. 流式生成回复
        llm_config = await get_llm_config_from_db()
        llm_service = LLMService(**llm_config)

        prompt = build_context_prompt(request.message, results)

        yield {
            "event": "thinking",
            "data": {"step": "reasoning", "content": "正在分析需求..."}
        }

        async for chunk in llm_service.chat_with_context(prompt, tools_data):
            yield {
                "event": "message",
                "data": {"content": chunk}
            }

        yield {"event": "done", "data": {}}

    return StreamingResponse(generate(), media_type="text/event-stream")
```

- [ ] **Step 2: 添加获取 LLM 配置的辅助函数**

```python
async def get_llm_config_from_db() -> Dict:
    """从数据库获取 LLM 配置"""
    provider = await get_setting_from_db("LLM_PROVIDER") or "deepseek"
    api_key = await get_setting_from_db("LLM_API_KEY") or settings.OPENAI_API_KEY
    api_base = await get_setting_from_db("LLM_API_BASE")
    model = await get_setting_from_db("LLM_MODEL")

    return {
        "provider_type": provider,
        "api_key": api_key,
        "api_base": api_base,
        "default_model": model
    }
```

- [ ] **Step 3: 提交代码**

```bash
git add backend/app/api/rag.py backend/app/services/rag_service.py
git commit -m "feat(ai): add SSE streaming endpoint for AI chat"
```

---

## 任务 3: 前端 ThinkingChain 组件

**Files:**
- Create: `frontend/components/tools/ThinkingChain.tsx`

- [ ] **Step 1: 创建 ThinkingChain 组件**

```tsx
'use client';

import { useState } from 'react';
import { ChevronDown, Loader2 } from 'lucide-react';
import { cn } from '@/lib/utils';

interface ThinkingStep {
  step: 'retrieval' | 'analysis' | 'reasoning' | 'conclusion';
  content: string;
}

interface ThinkingChainProps {
  steps: ThinkingStep[];
  isStreaming?: boolean;
}

const stepLabels = {
  retrieval: '🔍 检索工具',
  analysis: '📝 分析需求',
  reasoning: '🤔 推理中',
  conclusion: '✅ 得出结论'
};

export function ThinkingChain({ steps, isStreaming }: ThinkingChainProps) {
  const [isOpen, setIsOpen] = useState(false);

  if (steps.length === 0 && !isStreaming) return null;

  return (
    <div className="thinking-chain my-2">
      <button
        onClick={() => setIsOpen(!isOpen)}
        className={cn(
          "flex items-center gap-2 text-xs text-slate-500 hover:text-slate-700 transition-colors",
          isStreaming && "text-blue-500"
        )}
      >
        {isStreaming ? (
          <Loader2 className="w-3 h-3 animate-spin" />
        ) : (
          <ChevronDown className={cn("w-3 h-3 transition-transform", isOpen && "rotate-180")} />
        )}
        <span>{isStreaming ? 'AI 正在思考...' : '查看思考过程'}</span>
      </button>

      {isOpen && (
        <div className="mt-2 p-3 bg-slate-50 rounded-lg text-xs space-y-2">
          {steps.map((step, i) => (
            <div key={i} className="flex items-start gap-2">
              <span className="text-slate-400">{stepLabels[step.step]}</span>
              <span className="text-slate-600">{step.content}</span>
            </div>
          ))}
          {isStreaming && (
            <div className="flex items-center gap-2 text-blue-500">
              <Loader2 className="w-3 h-3 animate-spin" />
              <span>继续思考中...</span>
            </div>
          )}
        </div>
      )}
    </div>
  );
}
```

- [ ] **Step 2: 添加样式**

```css
/* frontend/app/globals.css */
.thinking-chain {
  font-size: 0.75rem;
}

.thinking-chain summary {
  cursor: pointer;
  list-style: none;
}

.thinking-chain summary::-webkit-details-marker {
  display: none;
}
```

- [ ] **Step 3: 提交代码**

```bash
git add frontend/components/tools/ThinkingChain.tsx frontend/app/globals.css
git commit -m "feat(ai): add ThinkingChain component for reasoning display"
```

---

## 任务 4: 前端 MessageRenderer 组件

**Files:**
- Create: `frontend/components/tools/MessageRenderer.tsx`

- [ ] **Step 1: 创建 MessageRenderer 组件**

```tsx
'use client';

import { useState } from 'react';
import ReactMarkdown from 'react-markdown';
import { Prism as SyntaxHighlighter } from 'react-syntax-highlighter';
import { Copy, Check } from 'lucide-react';
import { cn } from '@/lib/utils';

interface MessageRendererProps {
  content: string;
  isStreaming?: boolean;
}

export function MessageRenderer({ content, isStreaming }: MessageRendererProps) {
  const [copied, setCopied] = useState<string | null>(null);

  const handleCopy = async (code: string, id: string) => {
    await navigator.clipboard.writeText(code);
    setCopied(id);
    setTimeout(() => setCopied(null), 2000);
  };

  return (
    <div className="message-content prose prose-sm max-w-none">
      <ReactMarkdown
        components={{
          code({ className, children, ...props }) {
            const match = /language-(\w+)/.exec(className || '');
            const code = String(children).replace(/\n$/, '');
            const id = `code-${Math.random().toString(36).substr(2, 9)}`;

            if (match) {
              return (
                <div className="relative group">
                  <SyntaxHighlighter
                    language={match[1]}
                    PreTag="div"
                    className="!mt-0 !mb-2 !rounded-lg !bg-slate-900"
                  >
                    {code}
                  </SyntaxHighlighter>
                  <button
                    onClick={() => handleCopy(code, id)}
                    className="absolute top-2 right-2 p-1.5 rounded-md bg-slate-700 hover:bg-slate-600 opacity-0 group-hover:opacity-100 transition-opacity"
                  >
                    {copied === id ? (
                      <Check className="w-4 h-4 text-green-400" />
                    ) : (
                      <Copy className="w-4 h-4 text-slate-300" />
                    )}
                  </button>
                </div>
              );
            }

            return (
              <code className="px-1.5 py-0.5 bg-slate-100 rounded text-slate-700 font-mono text-xs">
                {children}
              </code>
            );
          },
          p({ children }) {
            return <p className="mb-2 last:mb-0">{children}</p>;
          },
          ul({ children }) {
            return <ul className="list-disc list-inside mb-2 space-y-1">{children}</ul>;
          },
          ol({ children }) {
            return <ol className="list-decimal list-inside mb-2 space-y-1">{children}</ol>;
          },
        }}
      >
        {content}
      </ReactMarkdown>
      {isStreaming && (
        <span className="inline-block w-2 h-4 bg-slate-400 animate-pulse ml-1" />
      )}
    </div>
  );
}
```

- [ ] **Step 2: 安装依赖**

```bash
cd frontend
npm install react-markdown react-syntax-highlighter
```

- [ ] **Step 3: 提交代码**

```bash
git add frontend/components/tools/MessageRenderer.tsx frontend/package.json
git commit -m "feat(ai): add MessageRenderer with Markdown and code highlighting"
```

---

## 任务 5: 前端 SSE 消费与流式渲染

**Files:**
- Modify: `frontend/components/tools/AIChat.tsx`
- Modify: `frontend/lib/store.ts`
- Modify: `frontend/types/index.ts`

- [ ] **Step 1: 更新类型定义**

```typescript
// frontend/types/index.ts
export interface ThinkingStep {
  step: 'retrieval' | 'analysis' | 'reasoning' | 'conclusion';
  content: string;
}

export interface Message {
  id: string;
  role: 'user' | 'assistant';
  content: string;
  thinking?: ThinkingStep[];
  sources?: Tool[];
  isStreaming?: boolean;
}
```

- [ ] **Step 2: 更新 ChatStore**

```typescript
// frontend/lib/store.ts
interface ChatState {
  messages: Message[];
  isLoading: boolean;
  thinkingSteps: ThinkingStep[];

  addMessage: (msg: Omit<Message, 'id'>) => string;
  updateStreamingMessage: (id: string, content: string) => void;
  addThinkingStep: (step: ThinkingStep) => void;
  clearThinkingSteps: () => void;
  // ...
}

addThinkingStep: (step) => set((state) => ({
  thinkingSteps: [...state.thinkingSteps, step]
})),

updateStreamingMessage: (id, content) => set((state) => ({
  messages: state.messages.map((m) =>
    m.id === id ? { ...m, content, isStreaming: true } : m
  )
})),
```

- [ ] **Step 3: 重写 AIChat 组件使用 SSE**

```tsx
// frontend/components/tools/AIChat.tsx
// 修改 handleSend 函数使用 SSE

const handleSend = async () => {
  if (!input.trim() || isLoading) return;

  const userMessage = input.trim();
  setInput('');
  const msgId = addMessage({ role: 'user', content: userMessage });
  setLoading(true);
  clearThinkingSteps();

  try {
    const response = await fetch('/api/rag/chat/stream', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ message: userMessage }),
    });

    const reader = response.body?.getReader();
    const decoder = new TextDecoder();

    while (reader) {
      const { done, value } = await reader.read();
      if (done) break;

      const text = decoder.decode(value);
      const lines = text.split('\n');

      for (const line of lines) {
        if (line.startsWith('event:')) {
          const event = line.slice(6).trim();
          continue;
        }
        if (line.startsWith('data:')) {
          const data = JSON.parse(line.slice(5).trim());

          if (data.step) {
            addThinkingStep(data);
          }
          if (data.tools) {
            updateStreamingMessage(msgId, (prev) => ({
              ...prev,
              sources: data.tools
            }));
          }
          if (data.content) {
            updateStreamingMessage(msgId, (prev) => prev + data.content);
          }
        }
        if (line === 'event: done') {
          finishStreamingMessage(msgId);
        }
      }
    }
  } catch (error) {
    addMessage({
      role: 'assistant',
      content: '抱歉，请稍后重试。',
    });
  } finally {
    setLoading(false);
  }
};
```

- [ ] **Step 4: 更新消息显示**

```tsx
{/* 在消息显示部分 */}
<div className="flex justify-start">
  <div className="max-w-[80%] rounded-2xl px-4 py-2 bg-slate-100">
    {/* 思维链 */}
    <ThinkingChain steps={msg.thinking || []} isStreaming={msg.isStreaming} />

    {/* 消息内容 */}
    <MessageRenderer content={msg.content} isStreaming={msg.isStreaming} />

    {/* 推荐工具 */}
    {msg.sources && msg.sources.length > 0 && (
      <div className="mt-2 pt-2 border-t border-slate-200">
        <p className="text-xs text-slate-500 mb-1">推荐工具:</p>
        <div className="flex flex-wrap gap-1">
          {msg.sources.map((tool) => (
            <Link
              key={tool.id}
              href={`/tools/${tool.id}`}
              className="text-xs text-blue-600 hover:underline"
            >
              {tool.name || tool.name_en || tool.name_zh}
            </Link>
          ))}
        </div>
      </div>
    )}
  </div>
</div>
```

- [ ] **Step 5: 提交代码**

```bash
git add frontend/components/tools/AIChat.tsx frontend/lib/store.ts frontend/types/index.ts
git commit -m "feat(ai): integrate SSE streaming and real-time rendering"
```

---

## 任务 6: 管理员设置 - 模型选择

**Files:**
- Modify: `frontend/app/admin/settings/page.tsx` (添加模型配置 UI)
- Modify: `backend/app/api/settings.py` (确保 LLM 配置可读写)

- [ ] **Step 1: 添加 LLM 设置 UI**

```tsx
{/* 在 admin/settings/page.tsx 添加 */}

<div className="space-y-4">
  <h3 className="text-lg font-medium">AI 模型设置</h3>

  <div className="grid gap-4">
    <div>
      <label className="block text-sm font-medium text-slate-700 mb-1">
        AI 提供商
      </label>
      <select
        value={settings.LLM_PROVIDER || 'deepseek'}
        onChange={(e) => updateSetting('LLM_PROVIDER', e.target.value)}
        className="w-full px-3 py-2 border rounded-lg"
      >
        <option value="deepseek">DeepSeek</option>
        <option value="openai">OpenAI</option>
        <option value="zhipu">智谱 (GLM)</option>
      </select>
    </div>

    <div>
      <label className="block text-sm font-medium text-slate-700 mb-1">
        API Key
      </label>
      <Input
        type="password"
        value={settings.LLM_API_KEY || ''}
        onChange={(e) => updateSetting('LLM_API_KEY', e.target.value)}
        placeholder="输入 API Key"
      />
    </div>

    <div>
      <label className="block text-sm font-medium text-slate-700 mb-1">
        模型名称
      </label>
      <Input
        value={settings.LLM_MODEL || ''}
        onChange={(e) => updateSetting('LLM_MODEL', e.target.value)}
        placeholder="如: deepseek-chat, gpt-4, glm-4"
      />
    </div>

    <div>
      <label className="block text-sm font-medium text-slate-700 mb-1">
        API 地址 (可选)
      </label>
      <Input
        value={settings.LLM_API_BASE || ''}
        onChange={(e) => updateSetting('LLM_API_BASE', e.target.value)}
        placeholder="如: https://api.deepseek.com/v1"
      />
    </div>
  </div>
</div>
```

- [ ] **Step 2: 提交代码**

```bash
git add frontend/app/admin/settings/page.tsx backend/app/api/settings.py
git commit -m "feat(admin): add LLM provider settings UI"
```

---

## 任务 7: 集成测试

**Files:**
- Test: `backend/app/services/test_llm_service.py`
- Test: `frontend/components/tools/AIChat.test.tsx`

- [ ] **Step 1: 后端 LLM 服务测试**

```bash
cd backend
pytest app/services/test_llm_service.py -v
```

- [ ] **Step 2: 前端组件测试**

```bash
cd frontend
npm test -- --testPathPattern="AIChat" --watchAll=false
```

- [ ] **Step 3: 端到端手动测试**

1. 启动后端: `cd backend && python -m uvicorn app.main:app --reload --port 8001`
2. 启动前端: `cd frontend && npm run dev`
3. 打开 http://localhost:3000
4. 点击右下角 AI 助手按钮
5. 发送 "推荐数据库工具"
6. 验证：思维链显示 → 流式回复 → 代码高亮

---

## 依赖清单

### 后端
```bash
pip install deepseek openai
```

### 前端
```bash
cd frontend
npm install react-markdown react-syntax-highlighter
```

---

**Plan complete.** 保存于 `docs/superpowers/plans/2026-03-25-ai-assistant.md`
