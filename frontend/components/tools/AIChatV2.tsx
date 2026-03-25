'use client';

import { useState, useRef, useEffect } from 'react';
import { Send, Bot, X, Sparkles, Loader2 } from 'lucide-react';
import { Button } from '@/components/ui/Button';
import { cn } from '@/lib/utils';
import { useChatStore } from '@/lib/store';
import { ragApi } from '@/lib/api';
import Link from 'next/link';
import type { Tool } from '@/types';

const suggestions = [
  '找一个高性能图计算库',
  '推荐分布式系统工具',
  '有哪些算法可视化工具？',
  '帮我比较两个工具',
];

export function AIChatV2() {
  const [isOpen, setIsOpen] = useState(false);
  const [input, setInput] = useState('');
  const messagesEndRef = useRef<HTMLDivElement>(null);
  const { messages, addMessage, isLoading, setLoading, clear } = useChatStore();

  const scrollToBottom = () => {
    messagesEndRef.current?.scrollIntoView({ behavior: 'smooth' });
  };

  useEffect(() => {
    scrollToBottom();
  }, [messages]);

  const handleSend = async () => {
    if (!input.trim() || isLoading) return;

    const userMessage = input.trim();
    setInput('');
    addMessage({ role: 'user', content: userMessage });
    setLoading(true);

    try {
      const history = messages.map((m) => ({
        role: m.role,
        content: m.content,
      }));

      const response = await ragApi.chat(userMessage, history);
      addMessage({
        role: 'assistant',
        content: response.data.response,
        sources: response.data.sources,
      });
    } catch (error) {
      // Mock response for demo
      addMessage({
        role: 'assistant',
        content: getMockResponse(userMessage),
      });
    } finally {
      setLoading(false);
    }
  };

  const handleSuggestion = (suggestion: string) => {
    setInput(suggestion);
  };

  return (
    <>
      {/* Floating Button */}
      <button
        onClick={() => setIsOpen(true)}
        className={cn(
          'fixed bottom-6 right-6 z-40',
          'w-14 h-14 rounded-full',
          'bg-gradient-to-r from-blue-500 to-purple-600',
          'text-white shadow-lg',
          'hover:shadow-xl hover:scale-110',
          'transition-all duration-300',
          'flex items-center justify-center',
          'animate-in fade-in zoom-in'
        )}
      >
        <Bot className="w-6 h-6" />
      </button>

      {/* Chat Window */}
      {isOpen && (
        <div
          className={cn(
            'fixed bottom-24 right-6 z-50',
            'w-80 sm:w-96',
            'bg-white/80 backdrop-blur-xl',
            'rounded-2xl shadow-2xl border border-white/20',
            'overflow-hidden',
            'animate-in fade-in zoom-in-95 duration-300',
            'flex flex-col',
            'max-h-[500px]'
          )}
        >
          {/* Header */}
          <div className="flex items-center justify-between px-4 py-3 border-b border-slate-100">
            <div className="flex items-center gap-2">
              <div className="w-8 h-8 rounded-full bg-gradient-to-r from-blue-500 to-purple-600 flex items-center justify-center">
                <Sparkles className="w-4 h-4 text-white" />
              </div>
              <div>
                <h3 className="font-semibold text-slate-900 text-sm">AI 助手</h3>
                <p className="text-xs text-slate-500">智能推荐</p>
              </div>
            </div>
            <div className="flex items-center gap-1">
              <button
                onClick={clear}
                className="p-1.5 text-slate-400 hover:text-slate-600 rounded-lg hover:bg-slate-100 transition-colors"
              >
                <X className="w-4 h-4" />
              </button>
              <button
                onClick={() => setIsOpen(false)}
                className="p-1.5 text-slate-400 hover:text-slate-600 rounded-lg hover:bg-slate-100 transition-colors"
              >
                <X className="w-4 h-4" />
              </button>
            </div>
          </div>

          {/* Messages */}
          <div className="flex-1 overflow-y-auto p-3 space-y-3 max-h-[320px]">
            {messages.length === 0 ? (
              <div className="text-center py-6">
                <Bot className="w-10 h-10 mx-auto text-slate-200 mb-3" />
                <p className="text-sm text-slate-500 mb-4">
                  描述你的需求，我来推荐合适的工具
                </p>
                <div className="flex flex-wrap gap-2 justify-center">
                  {suggestions.map((s) => (
                    <button
                      key={s}
                      onClick={() => handleSuggestion(s)}
                      className="px-3 py-1.5 text-xs bg-slate-100 hover:bg-slate-200 rounded-full transition-colors"
                    >
                      {s}
                    </button>
                  ))}
                </div>
              </div>
            ) : (
              messages.map((msg) => (
                <div
                  key={msg.id}
                  className={cn(
                    'flex',
                    msg.role === 'user' ? 'justify-end' : 'justify-start'
                  )}
                >
                  <div
                    className={cn(
                      'max-w-[85%] rounded-2xl px-3 py-2',
                      msg.role === 'user'
                        ? 'bg-slate-900 text-white'
                        : 'bg-slate-100 text-slate-900'
                    )}
                  >
                    <p className="text-sm whitespace-pre-wrap">{msg.content}</p>

                    {msg.sources && msg.sources.length > 0 && (
                      <div className="mt-2 pt-2 border-t border-slate-200">
                        <p className="text-xs text-slate-500 mb-1.5">推荐工具</p>
                        <div className="space-y-1">
                          {msg.sources.slice(0, 3).map((tool: Tool) => (
                            <Link
                              key={tool.id}
                              href={`/tools/${tool.id}`}
                              className="block text-xs text-blue-600 hover:underline"
                            >
                              {tool.name || tool.name_en || tool.name_zh || 'Tool'}
                            </Link>
                          ))}
                        </div>
                      </div>
                    )}
                  </div>
                </div>
              ))
            )}

            {isLoading && (
              <div className="flex justify-start">
                <div className="bg-slate-100 rounded-2xl px-3 py-2 flex items-center gap-2">
                  <Loader2 className="w-3.5 h-3.5 animate-spin text-slate-400" />
                  <span className="text-xs text-slate-400">AI 正在思考...</span>
                </div>
              </div>
            )}

            <div ref={messagesEndRef} />
          </div>

          {/* Input */}
          <form
            onSubmit={(e) => {
              e.preventDefault();
              handleSend();
            }}
            className="p-3 border-t border-slate-100"
          >
            <div className="flex gap-2">
              <input
                type="text"
                value={input}
                onChange={(e) => setInput(e.target.value)}
                placeholder="描述你的需求..."
                disabled={isLoading}
                className={cn(
                  'flex-1 px-3 py-2 text-sm',
                  'bg-slate-50 border-0 rounded-xl',
                  'outline-none focus:ring-2 focus:ring-blue-500/20',
                  'placeholder:text-slate-400'
                )}
              />
              <button
                type="submit"
                disabled={isLoading || !input.trim()}
                className={cn(
                  'p-2 rounded-xl transition-colors',
                  input.trim()
                    ? 'bg-blue-500 text-white hover:bg-blue-600'
                    : 'bg-slate-100 text-slate-400'
                )}
              >
                <Send className="w-4 h-4" />
              </button>
            </div>
          </form>
        </div>
      )}
    </>
  );
}

function getMockResponse(query: string): string {
  if (query.includes('图计算') || query.includes('图')) {
    return '推荐 **GraphBLAS**，这是一个高性能图计算标准库，基于稀疏矩阵运算，适合大规模图分析任务。\n\n同时 **Gunrock** 也是不错的选择，专注于 GPU 加速的图计算。';
  }
  if (query.includes('分布式')) {
    return '推荐以下分布式系统工具：\n\n1. **etcd** - 分布式键值存储\n2. **Consul** - 服务发现与配置\n3. **gRPC** - 高性能 RPC 框架';
  }
  if (query.includes('算法')) {
    return '推荐 **Algorithm Visualizer**，这是一个交互式的算法可视化工具，支持多种经典算法的可视化演示。';
  }
  return '根据您的需求，我可以推荐以下工具。请详细描述您的使用场景，我可以给出更精准的推荐。';
}
