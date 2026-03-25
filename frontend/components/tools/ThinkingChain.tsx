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