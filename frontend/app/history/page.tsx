'use client';

import { Header } from '@/components/layout/Header';
import { Footer } from '@/components/layout/Footer';
import { SearchModal } from '@/components/tools/SearchModal';
import { AIChatV2 } from '@/components/tools/AIChatV2';
import { historyApi } from '@/lib/api';
import { useAuthStore } from '@/lib/store';
import { useEffect, useState } from 'react';
import { useRouter } from 'next/navigation';
import Link from 'next/link';
import Image from 'next/image';
import { Clock, Trash2 } from 'lucide-react';
import type { Tool } from '@/types';

interface HistoryItem {
  id: number;
  tool_id: number;
  user_id: number;
  created_at: string;
  tool: Tool;
}

export default function HistoryPage() {
  const { user } = useAuthStore();
  const router = useRouter();
  const [history, setHistory] = useState<HistoryItem[]>([]);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    if (!user) {
      router.push('/login');
      return;
    }
    fetchHistory();
  }, [user, router]);

  const fetchHistory = async () => {
    setLoading(true);
    try {
      const response = await historyApi.list();
      setHistory(response.data?.history || []);
    } catch {
      setHistory([]);
    } finally {
      setLoading(false);
    }
  };

  const handleDelete = async (historyId: number) => {
    if (!confirm('确定要删除这条浏览记录吗？')) return;
    try {
      await historyApi.remove(historyId);
      setHistory(history.filter(h => h.id !== historyId));
    } catch (error) {
      console.error('Failed to delete history:', error);
    }
  };

  const handleClearAll = async () => {
    if (!confirm('确定要清空所有浏览记录吗？此操作不可恢复。')) return;
    try {
      await historyApi.clear();
      setHistory([]);
    } catch (error) {
      console.error('Failed to clear history:', error);
    }
  };

  return (
    <div className="min-h-screen bg-slate-50">
      <Header />
      <div className="fixed top-3 right-32 z-50">
        <SearchModal />
      </div>

      <main className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8 py-8">
        <div className="flex items-center justify-between mb-8">
          <h1 className="text-3xl font-bold text-slate-900 flex items-center gap-3">
            <Clock className="w-8 h-8" />
            浏览历史
          </h1>
          {history.length > 0 && (
            <button
              onClick={handleClearAll}
              className="flex items-center gap-2 px-4 py-2 text-sm text-red-600 hover:text-red-700 hover:bg-red-50 rounded-lg transition-colors"
            >
              <Trash2 className="w-4 h-4" />
              清空全部
            </button>
          )}
        </div>

        {loading ? (
          <div className="text-center py-12 text-slate-400">加载中...</div>
        ) : history.length > 0 ? (
          <div className="space-y-4">
            {history.map((item) => (
              <div
                key={item.id}
                className="bg-white rounded-xl border border-slate-100 p-4 flex items-center gap-4 hover:shadow-md transition-shadow"
              >
                <Link href={`/tools/${item.tool_id}`} className="flex-1 flex items-center gap-4 min-w-0">
                  {/* Logo */}
                  <div className="w-12 h-12 rounded-xl bg-gradient-to-br from-blue-500 to-purple-600 flex items-center justify-center flex-shrink-0">
                    {item.tool?.logo_url ? (
                      <Image
                        src={item.tool.logo_url}
                        alt=""
                        width={48}
                        height={48}
                        className="w-full h-full rounded-xl object-cover"
                      />
                    ) : (
                      <span className="text-xl font-bold text-white">
                        {((item.tool?.name || 'T') as string).charAt(0)}
                      </span>
                    )}
                  </div>
                  {/* Info */}
                  <div className="flex-1 min-w-0">
                    <h3 className="font-semibold text-slate-900 truncate">
                      {item.tool?.name || '未命名工具'}
                    </h3>
                    <p className="text-sm text-slate-500 truncate">
                      {item.tool?.description || item.tool?.name_en || ''}
                    </p>
                    <div className="flex items-center gap-3 mt-1">
                      {item.tool?.github_stars !== undefined && item.tool?.github_stars > 0 && (
                        <span className="text-xs text-slate-400">
                          ⭐ {item.tool.github_stars}
                        </span>
                      )}
                      {item.tool?.current_version && (
                        <span className="text-xs text-slate-400">
                          v{item.tool.current_version}
                        </span>
                      )}
                      <span className="text-xs text-slate-400">
                        {new Date(item.created_at).toLocaleString('zh-CN')}
                      </span>
                    </div>
                  </div>
                </Link>
                {/* Delete Button */}
                <button
                  onClick={() => handleDelete(item.id)}
                  className="p-2 text-slate-400 hover:text-red-600 hover:bg-red-50 rounded-lg transition-colors flex-shrink-0"
                  title="删除记录"
                >
                  <Trash2 className="w-5 h-5" />
                </button>
              </div>
            ))}
          </div>
        ) : (
          <div className="text-center py-16">
            <div className="text-6xl mb-4">🕐</div>
            <p className="text-slate-500 text-lg">暂无浏览记录</p>
            <p className="text-slate-400 text-sm mt-2">访问工具详情页会自动记录浏览历史</p>
            <Link href="/tools" className="inline-block mt-4 text-blue-600 hover:underline">
              去逛逛 →
            </Link>
          </div>
        )}
      </main>

      <Footer />
      <AIChatV2 />
    </div>
  );
}
