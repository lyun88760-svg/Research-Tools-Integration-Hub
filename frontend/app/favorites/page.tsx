'use client';

import { Header } from '@/components/layout/Header';
import { Footer } from '@/components/layout/Footer';
import { SearchModal } from '@/components/tools/SearchModal';
import { AIChatV2 } from '@/components/tools/AIChatV2';
import { ToolCard } from '@/components/tools/ToolCard';
import { useFavoritesStore } from '@/lib/store';
import { useEffect, useState } from 'react';
import { toolsApi } from '@/lib/api';
import type { Tool } from '@/types';

export default function FavoritesPage() {
  const { ids, fetchFromBackend } = useFavoritesStore();
  const [tools, setTools] = useState<Tool[]>([]);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    // Sync favorites from backend on mount
    fetchFromBackend();
  }, [fetchFromBackend]);

  useEffect(() => {
    const fetchTools = async () => {
      setLoading(true);
      try {
        const response = await toolsApi.list({ page_size: 100 });
        const favoriteTools = (response.data || []).filter((t: Tool) => ids.includes(t.id));
        setTools(favoriteTools);
      } catch {
        setTools([]);
      } finally {
        setLoading(false);
      }
    };
    fetchTools();
  }, [ids]);

  return (
    <div className="min-h-screen bg-slate-50">
      <Header />
      <div className="fixed top-3 right-32 z-50">
        <SearchModal />
      </div>

      <main className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8 py-8">
        <h1 className="text-3xl font-bold text-slate-900 mb-8">我的收藏</h1>

        {loading ? (
          <div className="text-center py-12 text-slate-400">加载中...</div>
        ) : tools.length > 0 ? (
          <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-6">
            {tools.map((tool) => (
              <ToolCard key={tool.id} tool={tool} />
            ))}
          </div>
        ) : (
          <div className="text-center py-16">
            <div className="text-6xl mb-4">❤️</div>
            <p className="text-slate-500 text-lg">暂无收藏</p>
            <p className="text-slate-400 text-sm mt-2">点击工具卡片上的心形图标添加收藏</p>
          </div>
        )}
      </main>

      <Footer />
      <AIChatV2 />
    </div>
  );
}
