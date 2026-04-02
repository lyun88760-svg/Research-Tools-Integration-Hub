'use client';

import { useState, useRef, useEffect } from 'react';
import { Send, Bot, X, Loader2, Sparkles } from 'lucide-react';
import { Button } from '@/components/ui/Button';
import { Input } from '@/components/ui/Input';
import { Card } from '@/components/ui/Card';
import { useChatStore } from '@/lib/store';
import { useTranslation } from '@/hooks/useTranslation';
import { ragApi } from '@/lib/api';
import { ThinkingChain } from './ThinkingChain';
import { MessageRenderer } from './MessageRenderer';
import Link from 'next/link';
import type { Tool } from '@/types';

const suggestions = [
  '找一个高性能图计算库',
  '推荐好用的分布式系统工具',
  '有哪些优秀的算法可视化工具？',
  '帮我比较一下这两个工具',
];

export function AIChat() {
  const [input, setInput] = useState('');
  const [isOpen, setIsOpen] = useState(false);
  const messagesEndRef = useRef<HTMLDivElement>(null);
  const { messages, addMessage, updateMessage, isLoading, setLoading, clear, thinkingSteps, addThinkingStep, clearThinkingSteps } = useChatStore();
  const { t } = useTranslation();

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
      if (!reader) {
        throw new Error('Response body is not readable');
      }
      const decoder = new TextDecoder();
      let currentEvent = '';
      let buffer = '';

      while (true) {
        const { done, value } = await reader.read();
        if (done) break;

        buffer += decoder.decode(value, { stream: true });
        const lines = buffer.split('\n');
        buffer = lines.pop() || '';

        for (const line of lines) {
          if (line.startsWith('event:')) {
            currentEvent = line.slice(6).trim();
          } else if (line.startsWith('data:')) {
            const data = JSON.parse(line.slice(5).trim());

            if (currentEvent === 'thinking' || data.step) {
              const step = data.step ? data : { step: data.type, content: data.content };
              addThinkingStep(step);
              updateMessage(msgId, (prev) => ({
                ...prev,
                thinking: [...(prev.thinking || []), step]
              }));
            }
            if (currentEvent === 'tools' || data.tools) {
              updateMessage(msgId, (prev) => ({
                ...prev,
                sources: data.tools
              }));
            }
            if (currentEvent === 'message' || data.content) {
              updateMessage(msgId, (prev) => ({
                ...prev,
                content: prev.content + data.content
              }));
            }
          }
          if (currentEvent === 'done') {
            updateMessage(msgId, (prev) => ({
              ...prev,
              isStreaming: false
            }));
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

  const handleSuggestion = (suggestion: string) => {
    setInput(suggestion);
  };

  return (
    <>
      {/* Chat Button */}
      <button
        onClick={() => setIsOpen(true)}
        className="fixed bottom-6 right-6 z-40 w-14 h-14 rounded-full bg-gradient-to-r from-blue-500 to-purple-600 text-white shadow-lg hover:shadow-xl hover:scale-110 transition-all flex items-center justify-center"
      >
        <Bot className="w-6 h-6" />
      </button>

      {/* Chat Window */}
      {isOpen && (
        <div className="fixed bottom-24 right-6 z-50 w-96 max-w-[calc(100vw-3rem)] h-[500px] bg-white rounded-2xl shadow-2xl border border-slate-200 flex flex-col">
          {/* Header */}
          <div className="flex items-center justify-between p-4 border-b border-slate-100">
            <div className="flex items-center gap-2">
              <div className="w-8 h-8 rounded-full bg-gradient-to-r from-blue-500 to-purple-600 flex items-center justify-center">
                <Sparkles className="w-4 h-4 text-white" />
              </div>
              <div>
                <h3 className="font-semibold text-slate-900">{t('title', 'chat')}</h3>
                <p className="text-xs text-slate-500">AI 智能推荐</p>
              </div>
            </div>
            <div className="flex items-center gap-2">
              <Button variant="ghost" size="sm" onClick={clear}>
                {t('clear', 'chat')}
              </Button>
              <Button variant="ghost" size="sm" onClick={() => setIsOpen(false)}>
                <X className="w-4 h-4" />
              </Button>
            </div>
          </div>

          {/* Messages */}
          <div className="flex-1 overflow-y-auto p-4 space-y-4">
            {messages.length === 0 && (
              <div className="text-center py-8">
                <Bot className="w-12 h-12 mx-auto text-slate-300 mb-3" />
                <p className="text-sm text-slate-500 mb-4">
                  {t('placeholder', 'chat')}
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
            )}

            {messages.map((msg) => (
              <div
                key={msg.id}
                className={`flex ${msg.role === 'user' ? 'justify-end' : 'justify-start'}`}
              >
                <div
                  className={`max-w-[80%] rounded-2xl px-4 py-2 ${
                    msg.role === 'user'
                      ? 'bg-blue-500 text-white'
                      : 'bg-slate-100 text-slate-900'
                  }`}
                >
                  {msg.role === 'assistant' && (
                    <ThinkingChain steps={msg.thinking || []} isStreaming={msg.isStreaming} />
                  )}

                  {msg.role === 'user' ? (
                    <p className="text-sm whitespace-pre-wrap">{msg.content}</p>
                  ) : (
                    <MessageRenderer content={msg.content} isStreaming={msg.isStreaming} />
                  )}

                  {/* Sources */}
                  {msg.sources && msg.sources.length > 0 && (
                    <div className="mt-3 pt-3 border-t border-slate-200">
                      <p className="text-xs text-slate-500 mb-2">推荐工具:</p>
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
            ))}

            {isLoading && (
              <div className="flex justify-start">
                <div className="bg-slate-100 rounded-2xl px-4 py-2 flex items-center gap-2">
                  <Loader2 className="w-4 h-4 animate-spin text-slate-400" />
                  <span className="text-sm text-slate-500">{t('thinking', 'chat')}</span>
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
              <Input
                value={input}
                onChange={(e) => setInput(e.target.value)}
                placeholder={t('placeholder', 'chat')}
                disabled={isLoading}
              />
              <Button type="submit" disabled={isLoading || !input.trim()}>
                <Send className="w-4 h-4" />
              </Button>
            </form>
          </div>
        </div>
      )}
    </>
  );
}
