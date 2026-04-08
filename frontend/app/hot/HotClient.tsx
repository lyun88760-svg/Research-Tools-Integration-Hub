'use client';

import { useState, useEffect } from 'react';
import { Header } from '@/components/layout/Header';
import { Footer } from '@/components/layout/Footer';
import { SearchModal } from '@/components/tools/SearchModal';
import { ToolCardV2 } from '@/components/tools/ToolCardV2';
import { toolsApi } from '@/lib/api';
import { TrendingUp, Star, Eye, Loader2 } from 'lucide-react';
import type { Tool } from '@/types';

const sortOptions: Array<{ key: 'stars' | 'view_count'; icon: typeof Star; label: string }> = [
  { key: 'stars', icon: Star, label: 'Stars 排序' },
  { key: 'view_count', icon: Eye, label: '浏览量排序' },
];

export function HotClient() {
  const [tools, setTools] = useState<Tool[]>([]);
  const [isLoading, setIsLoading] = useState(true);
  const [sortBy, setSortBy] = useState<'stars' | 'view_count'>('stars');

  useEffect(() => {
    const fetchData = async () => {
      setIsLoading(true);
      try {
        const res = await toolsApi.list({ sort_by: sortBy, page_size: 50 });
        setTools(res.data || []);
      } catch {
        setTools([]);
      } finally {
        setIsLoading(false);
      }
    };
    fetchData();
  }, [sortBy]);

  return (
    <div className="min-h-screen bg-slate-50">
      <Header />
      <div className="fixed top-3 right-32 z-50">
        <SearchModal />
      </div>

      <main className="flex-1">
        <div className="bg-white border-b border-slate-100">
          <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8 py-12">
            <div className="flex items-center gap-3 mb-4">
              <TrendingUp className="w-8 h-8 text-red-500" />
              <h1 className="text-3xl font-bold text-slate-900">热门榜单</h1>
            </div>
            <p className="text-slate-500">发现最受欢迎的科研工具</p>
          </div>
        </div>

        <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8 py-8">
          <div className="flex gap-2 mb-6">
            {sortOptions.map((option) => (
              <button
                key={option.key}
                onClick={() => setSortBy(option.key)}
                className={`flex items-center gap-2 px-4 py-2 rounded-lg text-sm font-medium transition-colors ${
                  sortBy === option.key
                    ? 'bg-red-500 text-white'
                    : 'bg-white text-slate-600 hover:bg-slate-100 border border-slate-200'
                }`}
              >
                {option.icon && <option.icon className="w-4 h-4" />}
                {option.label}
              </button>
            ))}
          </div>

          {isLoading ? (
            <div className="flex items-center justify-center py-16">
              <Loader2 className="w-8 h-8 animate-spin text-slate-400" />
            </div>
          ) : (
            <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-6">
              {tools.map((tool, index) => (
                <div key={tool.id} className="relative">
                  <div className="absolute -top-2 -left-2 z-10 flex items-center justify-center w-8 h-8 bg-red-500 text-white text-sm font-bold rounded-full shadow-lg">
                    {index + 1}
                  </div>
                  <ToolCardV2 tool={tool} />
                </div>
              ))}
            </div>
          )}
        </div>
      </main>

      <Footer />
    </div>
  );
}
