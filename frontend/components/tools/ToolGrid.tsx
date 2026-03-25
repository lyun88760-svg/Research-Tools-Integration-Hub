'use client';

import { ToolCard } from './ToolCard';
import { Loader2 } from 'lucide-react';
import type { Tool } from '@/types';

interface ToolGridProps {
  tools: Tool[];
  isLoading?: boolean;
  emptyText?: string;
}

export function ToolGrid({ tools, isLoading, emptyText = '暂无工具' }: ToolGridProps) {
  if (isLoading) {
    return (
      <div className="flex items-center justify-center py-12">
        <Loader2 className="w-8 h-8 animate-spin text-slate-400" />
      </div>
    );
  }

  if (tools.length === 0) {
    return (
      <div className="text-center py-12">
        <p className="text-slate-400">{emptyText}</p>
      </div>
    );
  }

  return (
    <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-3 xl:grid-cols-4 gap-6">
      {tools.map((tool) => (
        <ToolCard key={tool.id} tool={tool} />
      ))}
    </div>
  );
}
