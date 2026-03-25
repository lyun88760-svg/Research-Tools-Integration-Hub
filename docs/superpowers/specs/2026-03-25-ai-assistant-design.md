# AI 助手架构设计

## 概述

为平台内嵌一个具备"思考能力"的 AI 助手，基于 RAG 检索和大模型推理能力，提供智能工具推荐服务。

## 核心需求

1. **RAG 检索**：在本地 SQLite 向量库检索相关工具，提取简介作为上下文
2. **混合推理**：接入大模型 API，支持复杂逻辑推理
3. **思维链展示**：可折叠区域显示 AI 推理步骤
4. **流式输出**：SSE 实现打字机效果
5. **Markdown 支持**：代码高亮 + 一键复制
6. **模块化设计**：检索与对话逻辑解耦

## 架构设计

```
┌─────────────────────────────────────────────────────────┐
│                    AIChat (前端组件)                     │
├─────────────────────────────────────────────────────────┤
│  ThinkingChain (可折叠思维链)  │  MessageRenderer (Markdown) │
└─────────────────────────────────────────────────────────┘
                              │
                              ▼
┌─────────────────────────────────────────────────────────┐
│               /api/rag/chat/stream (SSE)                │
└─────────────────────────────────────────────────────────┘
                              │
                              ▼
┌─────────────────────────────────────────────────────────┐
│                    RAGService                           │
├────────────────┬───────────────────────────────────────┤
│  Retriever     │           LLMService                  │
│  (检索模块)      │    (多模型: DeepSeek/OpenAI/智谱)      │
└────────────────┴───────────────────────────────────────┘
```

## 模块设计

### 1. 后端 - LLMService

**文件**: `backend/app/services/llm_service.py`

```python
class LLMProvider(ABC):
    @abstractmethod
    async def chat(self, messages: List[Dict], stream: bool = True) -> AsyncGenerator:
        pass

    @abstractmethod
    async def reasoning(self, prompt: str, stream: bool = True) -> AsyncGenerator:
        """思维链推理"""
        pass

class DeepSeekProvider(LLMProvider):
    async def chat(self, messages, stream=True): ...
    async def reasoning(self, prompt, stream=True): ...

class OpenAIProvider(LLMProvider):
    async def chat(self, messages, stream=True): ...
    async def reasoning(self, prompt, stream=True): ...

class LLMService:
    def __init__(self, provider_type: str):
        self.provider = self._create_provider(provider_type)

    async def chat_with_context(
        self,
        query: str,
        context: List[SearchResult],
        stream: bool = True
    ) -> AsyncGenerator[str, None]:
        # 1. 构建带上下文的 prompt
        # 2. 调用 provider.chat()
        # 3. yield 推理步骤和响应
```

### 2. 后端 - SSE 流式端点

**文件**: `backend/app/api/rag.py`

**端点**: `POST /api/rag/chat/stream`

**SSE 事件格式**:
```
event: thinking
data: {"step": "retrieval", "content": "正在检索相关工具..."}

event: step
data: {"step": "analysis", "content": "分析用户需求: Python 工具"}

event: tools
data: {"tools": [{"id": 1, "name": "Redis", ...}, ...]}

event: message
data: {"content": "根据您的需求..."}

event: done
data: {}
```

### 3. 前端 - ThinkingChain 组件

**文件**: `frontend/components/tools/ThinkingChain.tsx`

```tsx
interface ThinkingStep {
  step: 'retrieval' | 'analysis' | 'reasoning' | 'conclusion';
  content: string;
}

function ThinkingChain({ steps, isStreaming }: {
  steps: ThinkingStep[];
  isStreaming: boolean;
}) {
  return (
    <details className="thinking-chain">
      <summary>
        {isStreaming ? '🤔 AI 正在思考...' : '查看思考过程'}
      </summary>
      <div className="steps">
        {steps.map((step, i) => (
          <div key={i} className={`step step-${step.step}`}>
            <span className="step-icon">{getStepIcon(step.step)}</span>
            <span className="step-content">{step.content}</span>
          </div>
        ))}
      </div>
    </details>
  );
}
```

### 4. 前端 - MessageRenderer 组件

**文件**: `frontend/components/tools/MessageRenderer.tsx`

```tsx
function MessageRenderer({ content, isStreaming }: {
  content: string;
  isStreaming?: boolean;
}) {
  return (
    <div className="message-content">
      <ReactMarkdown
        components={{
          code: ({ children, className }) => (
            <CodeBlock language={className}>{children}</CodeBlock>
          )
        }}
      >
        {content}
      </ReactMarkdown>
      {isStreaming && <span className="cursor-blink">|</span>}
    </div>
  );
}
```

### 5. 管理员设置

**数据库表**: `system_settings` (已有)

新增配置项:
- `LLM_PROVIDER`: deepseek | openai | zhipu
- `LLM_API_KEY`: API 密钥
- `LLM_MODEL`: 模型名称 (如 deepseek-chat, gpt-4, glm-4)
- `LLM_API_BASE`: API 地址

## 数据流

1. 用户发送消息
2. 后端接收请求，启动 SSE 流
3. **Retriever 模块**执行向量搜索/关键词搜索
4. **LLMService** 构建上下文 prompt
5. 流式返回：思考步骤 → 工具列表 → 回复内容
6. 前端实时渲染思维链和消息

## 依赖

### 后端
- `deepseek` (官方 SDK)
- `openai` (官方 SDK)

### 前端
- `react-markdown`
- `react-syntax-highlighter`
- `@uiw/react-md-editor` (可选)

## 实现顺序

1. **LLMService** - 多模型支持核心类
2. **SSE 流式端点** - 后端流式响应
3. **前端 ThinkingChain** - 思维链展示
4. **前端 MessageRenderer** - Markdown + 代码高亮
5. **前端 SSE 消费** - 流式渲染
6. **管理员设置** - 模型选择配置
