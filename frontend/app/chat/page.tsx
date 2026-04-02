'use client';

import { useState, useRef, useEffect, useCallback } from 'react';
import { Header } from '@/components/layout/Header';
import { Footer } from '@/components/layout/Footer';
import { SearchModal } from '@/components/tools/SearchModal';
import { Send, Bot, User, Sparkles, Wand2, GitCompare, MessageSquare, ThumbsUp, ThumbsDown, Copy, Check, Loader2 } from 'lucide-react';
import { Button } from '@/components/ui/Button';
import { useChatStore } from '@/lib/store';
import Link from 'next/link';
import { cn } from '@/lib/utils';

const capabilities = [
  {
    icon: Wand2,
    title: '智能推荐',
    description: '描述你的需求，AI推荐合适的科研工具',
    color: 'from-blue-500 to-cyan-500',
  },
  {
    icon: GitCompare,
    title: '工具对比',
    description: '对比两个相似工具的优缺点',
    color: 'from-purple-500 to-pink-500',
  },
  {
    icon: MessageSquare,
    title: '答疑解惑',
    description: '解答关于工具使用的各类问题',
    color: 'from-green-500 to-emerald-500',
  },
];

const exampleQuestions = [
  '找一个高性能图计算库',
  '推荐分布式系统工具',
  '有哪些算法可视化工具？',
  '帮我比较 Z3 和 CVC5',
  'Rust 和 Go 哪个更适合系统编程？',
  '推荐机器学习可解释性工具',
];

interface Source {
  tool_id: number;
  tool_name: string;
  tool_name_zh?: string;
  description?: string;
}

interface Message {
  id: string;
  role: 'user' | 'assistant';
  content: string;
  sources?: Source[];
}

export default function ChatPage() {
  const [input, setInput] = useState('');
  const [isLoading, setIsLoading] = useState(false);
  const [copiedId, setCopiedId] = useState<string | null>(null);
  const [messages, setMessages] = useState<Message[]>([]);
  const messagesEndRef = useRef<HTMLDivElement>(null);

  const scrollToBottom = () => {
    messagesEndRef.current?.scrollIntoView({ behavior: 'smooth' });
  };

  useEffect(() => {
    scrollToBottom();
  }, [messages]);

  const handleSuggestion = (question: string) => {
    setInput(question);
  };

  const handleCopy = (content: string, msgId: string) => {
    navigator.clipboard.writeText(content);
    setCopiedId(msgId);
    setTimeout(() => setCopiedId(null), 2000);
  };

  const handleRating = (msgId: string, isGood: boolean) => {
    console.log('Rating:', msgId, isGood);
  };

  const handleSend = useCallback(async () => {
    if (!input.trim() || isLoading) return;

    const userMessage = input.trim();
    setInput('');
    setIsLoading(true);

    // Add user message
    const userMsg: Message = {
      id: `user-${Date.now()}`,
      role: 'user',
      content: userMessage,
    };
    setMessages(prev => [...prev, userMsg]);

    // Add empty assistant message
    const assistantMsgId = `assistant-${Date.now()}`;
    let fullContent = '';
    let sources: Source[] = [];

    setMessages(prev => [...prev, {
      id: assistantMsgId,
      role: 'assistant',
      content: '',
    }]);

    try {
      const apiUrl = process.env.NEXT_PUBLIC_API_URL || 'http://localhost:8001';
      const response = await fetch(`${apiUrl}/api/rag/chat/stream`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ message: userMessage }),
      });

      if (!response.ok) {
        throw new Error('Request failed');
      }

      const reader = response.body?.getReader();
      const decoder = new TextDecoder();

      if (!reader) throw new Error('No reader');

      while (true) {
        const { done, value } = await reader.read();
        if (done) break;

        const chunk = decoder.decode(value);
        const lines = chunk.split('\n');

        for (let i = 0; i < lines.length; i++) {
          const line = lines[i];
          if (line.startsWith('event: ')) {
            const eventType = line.slice(7);
            const dataLine = lines[i + 1];
            if (dataLine?.startsWith('data: ')) {
              try {
                const data = JSON.parse(dataLine.slice(6));

                if (eventType === 'tools' && data.tools) {
                  sources = data.tools;
                  setMessages(prev => prev.map(msg =>
                    msg.id === assistantMsgId
                      ? { ...msg, sources }
                      : msg
                  ));
                } else if (eventType === 'message' && data.content) {
                  fullContent += data.content;
                  setMessages(prev => prev.map(msg =>
                    msg.id === assistantMsgId
                      ? { ...msg, content: fullContent }
                      : msg
                  ));
                }
              } catch (e) {
                // Skip malformed JSON
              }
            }
          }
        }
      }
    } catch (error) {
      console.error('Chat error:', error);
      setMessages(prev => prev.map(msg =>
        msg.id === assistantMsgId
          ? { ...msg, content: '抱歉，AI 服务暂时不可用。请稍后再试。' }
          : msg
      ));
    } finally {
      setIsLoading(false);
    }
  }, [input, isLoading]);

  return (
    <div className="min-h-screen bg-slate-50">
      <Header />
      <div className="fixed top-3 right-32 z-50">
        <SearchModal />
      </div>

      <main className="max-w-4xl mx-auto px-4 sm:px-6 lg:px-8 py-8">
        {/* Page Header */}
        <div className="text-center mb-8">
          <div className="inline-flex items-center justify-center w-16 h-16 rounded-full bg-gradient-to-r from-blue-500 to-purple-600 mb-4">
            <Sparkles className="w-8 h-8 text-white" />
          </div>
          <h1 className="text-3xl font-bold text-slate-900">AI 智能助手</h1>
          <p className="text-slate-500 mt-2">描述你的需求，我来推荐合适的科研工具</p>
        </div>

        {/* Capabilities */}
        <div className="grid grid-cols-1 sm:grid-cols-3 gap-4 mb-8">
          {capabilities.map((cap) => (
            <div
              key={cap.title}
              className={cn(
                'flex items-center gap-4 p-4 rounded-2xl bg-white border border-slate-100',
                'hover:border-slate-200 hover:shadow-md transition-all'
              )}
            >
              <div
                className={cn(
                  'w-12 h-12 rounded-xl bg-gradient-to-br flex items-center justify-center',
                  cap.color
                )}
              >
                <cap.icon className="w-6 h-6 text-white" />
              </div>
              <div>
                <h3 className="font-semibold text-slate-900">{cap.title}</h3>
                <p className="text-sm text-slate-500">{cap.description}</p>
              </div>
            </div>
          ))}
        </div>

        {/* Chat Container */}
        <div className="bg-white rounded-2xl border border-slate-100 shadow-sm overflow-hidden">
          {/* Messages */}
          <div className="h-[400px] overflow-y-auto p-4 space-y-4">
            {messages.length === 0 ? (
              <div className="h-full flex flex-col items-center justify-center text-center">
                <Bot className="w-12 h-12 text-slate-200 mb-4" />
                <p className="text-slate-500 mb-6">问我任何关于科研工具的问题</p>
                <div className="flex flex-wrap gap-2 justify-center max-w-md">
                  {exampleQuestions.map((q) => (
                    <button
                      key={q}
                      onClick={() => handleSuggestion(q)}
                      className="px-3 py-1.5 text-sm bg-slate-100 hover:bg-slate-200 rounded-full transition-colors"
                    >
                      {q}
                    </button>
                  ))}
                </div>
              </div>
            ) : (
              messages.map((msg) => (
                <div
                  key={msg.id}
                  className={cn(
                    'flex gap-3',
                    msg.role === 'user' ? 'justify-end' : 'justify-start'
                  )}
                >
                  {msg.role === 'assistant' && (
                    <div className="w-8 h-8 rounded-full bg-gradient-to-r from-blue-500 to-purple-600 flex items-center justify-center flex-shrink-0">
                      <Sparkles className="w-4 h-4 text-white" />
                    </div>
                  )}
                  <div
                    className={cn(
                      'max-w-[75%] rounded-2xl px-4 py-3',
                      msg.role === 'user'
                        ? 'bg-slate-900 text-white'
                        : 'bg-slate-100 text-slate-900'
                    )}
                  >
                    <p className="whitespace-pre-wrap text-sm">{msg.content}</p>

                    {/* Tool Sources */}
                    {msg.sources && msg.sources.length > 0 && (
                      <div className="mt-3 pt-3 border-t border-slate-200">
                        <p className="text-xs text-slate-500 mb-2">推荐工具</p>
                        <div className="space-y-2">
                          {msg.sources.slice(0, 3).map((tool) => (
                            <Link
                              key={tool.tool_id}
                              href={`/tools/${tool.tool_id}`}
                              className="flex items-center gap-2 p-2 bg-white rounded-lg hover:bg-slate-50 transition-colors"
                            >
                              <div className="w-8 h-8 bg-gradient-to-br from-blue-500 to-cyan-400 rounded-lg flex items-center justify-center">
                                <span className="text-white text-xs font-bold">
                                  {(tool.tool_name || tool.tool_name_zh || 'T').charAt(0)}
                                </span>
                              </div>
                              <div className="flex-1 min-w-0">
                                <p className="text-sm font-medium text-slate-900 truncate">
                                  {tool.tool_name || tool.tool_name_zh}
                                </p>
                                {tool.description && (
                                  <p className="text-xs text-slate-500 truncate">
                                    {tool.description}
                                  </p>
                                )}
                              </div>
                            </Link>
                          ))}
                        </div>
                      </div>
                    )}

                    {/* Message Actions */}
                    {msg.role === 'assistant' && (
                      <div className="mt-3 pt-2 border-t border-slate-200 flex items-center gap-1">
                        <button
                          onClick={() => handleRating(msg.id, true)}
                          className="p-1 text-slate-400 hover:text-green-600 transition-colors"
                          title="有帮助"
                        >
                          <ThumbsUp className="w-3.5 h-3.5" />
                        </button>
                        <button
                          onClick={() => handleRating(msg.id, false)}
                          className="p-1 text-slate-400 hover:text-red-600 transition-colors"
                          title="没帮助"
                        >
                          <ThumbsDown className="w-3.5 h-3.5" />
                        </button>
                        <button
                          onClick={() => handleCopy(msg.content, msg.id)}
                          className="p-1 text-slate-400 hover:text-slate-600 transition-colors"
                          title="复制"
                        >
                          {copiedId === msg.id ? (
                            <Check className="w-3.5 h-3.5 text-green-600" />
                          ) : (
                            <Copy className="w-3.5 h-3.5" />
                          )}
                        </button>
                      </div>
                    )}
                  </div>
                  {msg.role === 'user' && (
                    <div className="w-8 h-8 rounded-full bg-slate-200 flex items-center justify-center flex-shrink-0">
                      <User className="w-4 h-4 text-slate-600" />
                    </div>
                  )}
                </div>
              ))
            )}

            {isLoading && (
              <div className="flex gap-3">
                <div className="w-8 h-8 rounded-full bg-gradient-to-r from-blue-500 to-purple-600 flex items-center justify-center">
                  <Sparkles className="w-4 h-4 text-white" />
                </div>
                <div className="bg-slate-100 rounded-2xl px-4 py-3 flex items-center gap-2">
                  <Loader2 className="w-4 h-4 animate-spin text-slate-400" />
                  <span className="text-sm text-slate-400">AI 正在思考...</span>
                </div>
              </div>
            )}

            <div ref={messagesEndRef} />
          </div>

          {/* Input */}
          <div className="p-4 border-t border-slate-100">
            <form
              onSubmit={(e) => {
                e.preventDefault();
                handleSend();
              }}
              className="flex gap-2"
            >
              <input
                type="text"
                value={input}
                onChange={(e) => setInput(e.target.value)}
                placeholder="描述你的需求..."
                disabled={isLoading}
                className={cn(
                  'flex-1 px-4 py-3 text-sm',
                  'bg-slate-50 border border-slate-200 rounded-xl',
                  'outline-none focus:ring-2 focus:ring-blue-500/20 focus:border-blue-500',
                  'placeholder:text-slate-400',
                  'disabled:opacity-50'
                )}
              />
              <Button
                type="submit"
                disabled={isLoading || !input.trim()}
                className="px-6"
              >
                {isLoading ? (
                  <Loader2 className="w-4 h-4 animate-spin" />
                ) : (
                  <Send className="w-4 h-4" />
                )}
              </Button>
            </form>
            <div className="mt-3 flex items-center justify-between text-xs text-slate-400">
              <span>AI 可能会产生不准确的信息，请谨慎参考</span>
              {messages.length > 0 && (
                <button
                  onClick={() => setMessages([])}
                  className="hover:text-slate-600 transition-colors"
                >
                  清除对话
                </button>
              )}
            </div>
          </div>
        </div>
      </main>

      <Footer />
    </div>
  );
}
