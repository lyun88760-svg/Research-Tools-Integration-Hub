'use client';

import { useEffect, useState } from 'react';
import Link from 'next/link';
import { BookOpen, Clock, Star } from 'lucide-react';
import { Header } from '@/components/layout/Header';
import { Footer } from '@/components/layout/Footer';
import { CategoryCard, defaultCategories } from '@/components/tools/CategoryCard';
import { AIChatV2 } from '@/components/tools/AIChatV2';
import { AdvancedSearch } from '@/components/tools/AdvancedSearch';
import { LiteratureSection } from '@/components/tools/LiteratureSection';
import { SearchModal } from '@/components/tools/SearchModal';
import { ToolCardV2 } from '@/components/tools/ToolCardV2';
import { toolsApi, categoriesApi } from '@/lib/api';
import { useAuthStore } from '@/lib/store';
import type { Category, Tool } from '@/types';

const sortOptions: Array<{ key: 'stars' | 'rating' | 'created_at'; icon?: typeof Star; label: string }> = [
  { key: 'stars', icon: Star, label: '热门' },
  { key: 'rating', label: '评分' },
  { key: 'created_at', icon: Clock, label: '最新' },
];

export default function Home() {
  const [tools, setTools] = useState<Tool[]>([]);
  const [categories, setCategories] = useState<Category[]>([]);
  const [isLoading, setIsLoading] = useState(true);
  const [sortBy, setSortBy] = useState<'stars' | 'rating' | 'created_at'>('stars');
  const [selectedLiteratureToolId, setSelectedLiteratureToolId] = useState<number | null>(null);
  const { user } = useAuthStore();

  const sortedTools = [...tools].sort((a, b) => {
    if (sortBy === 'stars') return (b.github_stars || 0) - (a.github_stars || 0);
    if (sortBy === 'rating') return (b.rating_avg || 0) - (a.rating_avg || 0);
    if (sortBy === 'created_at') {
      return new Date(b.created_at || 0).getTime() - new Date(a.created_at || 0).getTime();
    }
    return 0;
  });

  const categoryItems = categories.length > 0 ? categories : defaultCategories;
  const literatureTools = sortedTools.slice(0, 6);
  const selectedLiteratureTool =
    literatureTools.find((tool) => tool.id === selectedLiteratureToolId) ?? literatureTools[0] ?? null;

  useEffect(() => {
    const fetchData = async () => {
      setIsLoading(true);
      try {
        const [toolsRes, categoriesRes] = await Promise.all([
          toolsApi.list({ sort_by: sortBy, page_size: 12 }),
          categoriesApi.list(),
        ]);

        setTools(toolsRes.data || []);
        setCategories(categoriesRes.data || []);
      } catch {
        setTools([]);
        setCategories(defaultCategories);
      } finally {
        setIsLoading(false);
      }
    };

    void fetchData();
  }, [sortBy]);

  useEffect(() => {
    if (!literatureTools.length) {
      setSelectedLiteratureToolId(null);
      return;
    }

    if (!selectedLiteratureToolId || !literatureTools.some((tool) => tool.id === selectedLiteratureToolId)) {
      setSelectedLiteratureToolId(literatureTools[0].id);
    }
  }, [literatureTools, selectedLiteratureToolId]);

  return (
    <div className="min-h-screen bg-slate-50">
      <Header />

      <main className="flex-1">
        <section className="border-b border-slate-100 bg-white">
          <div className="mx-auto max-w-7xl px-4 py-16 sm:px-6 lg:px-8">
            <div className="max-w-3xl">
              <h1 className="mb-4 text-4xl font-bold tracking-tight text-slate-900 sm:text-5xl">
                发现优质科研工具
              </h1>
              <p className="mb-8 text-xl text-slate-500">
                面向计算机科学与技术研究者的工具分发、评价与文献协作平台。
              </p>
              <SearchModal />
            </div>
          </div>
        </section>

        <section className="mx-auto max-w-7xl px-4 py-12 sm:px-6 lg:px-8">
          <div className="mb-6 flex items-center justify-between">
            <h2 className="text-xl font-bold text-slate-900">分类浏览</h2>
            <Link href="/categories" className="text-sm font-medium text-blue-600 hover:text-blue-700">
              查看全部
            </Link>
          </div>

          <div className="grid grid-cols-1 gap-4 sm:grid-cols-2 xl:grid-cols-4">
            {categoryItems.slice(0, 8).map((category) => (
              <CategoryCard key={category.id} category={category} />
            ))}
          </div>
        </section>

        <section className="mx-auto max-w-7xl px-4 py-4 sm:px-6 lg:px-8">
          <div className="rounded-[32px] border border-slate-200 bg-white p-6 shadow-sm sm:p-8">
            <div className="flex flex-col gap-4 lg:flex-row lg:items-start lg:justify-between">
              <div className="max-w-3xl">
                <div className="flex items-center gap-3">
                  <div className="flex h-12 w-12 items-center justify-center rounded-2xl bg-blue-100 text-blue-700">
                    <BookOpen className="h-5 w-5" />
                  </div>
                  <div>
                    <h2 className="text-2xl font-bold text-slate-900">首页文献工作台</h2>
                    <p className="text-sm text-slate-500">把工具文献检索、导入和 AI 概括直接放到首页。</p>
                  </div>
                </div>
                <p className="mt-4 text-sm leading-relaxed text-slate-500">
                  选择一个工具后，下面会直接展开完整文献区。未登录也能查看文献和检索入口，登录后可以生成摘要、导入 arXiv 和维护文献。
                </p>
              </div>

              {selectedLiteratureTool && (
                <Link
                  href={`/tools/${selectedLiteratureTool.id}`}
                  className="inline-flex items-center rounded-xl border border-slate-200 px-4 py-2 text-sm font-medium text-slate-700 transition-colors hover:border-slate-300 hover:bg-slate-50"
                >
                  打开详情页
                </Link>
              )}
            </div>

            {literatureTools.length > 0 ? (
              <>
                <div className="mt-6 flex flex-wrap gap-2">
                  {literatureTools.map((tool) => {
                    const isSelected = selectedLiteratureTool?.id === tool.id;
                    const toolName = tool.name || tool.name_zh || tool.name_en || `工具 ${tool.id}`;

                    return (
                      <button
                        key={tool.id}
                        type="button"
                        onClick={() => setSelectedLiteratureToolId(tool.id)}
                        className={`rounded-xl border px-4 py-2 text-sm font-medium transition-colors ${
                          isSelected
                            ? 'border-slate-900 bg-slate-900 text-white'
                            : 'border-slate-200 bg-white text-slate-700 hover:border-slate-300 hover:bg-slate-50'
                        }`}
                      >
                        {toolName}
                      </button>
                    );
                  })}
                </div>

                {selectedLiteratureTool && (
                  <div className="mt-6">
                    <LiteratureSection toolId={selectedLiteratureTool.id} currentUser={user} />
                  </div>
                )}
              </>
            ) : (
              <div className="mt-6 rounded-2xl border border-dashed border-slate-200 bg-slate-50 px-6 py-10 text-center text-slate-500">
                暂无可展示的工具，文献工作台会在工具数据加载后显示。
              </div>
            )}
          </div>
        </section>

        <section className="mx-auto max-w-7xl px-4 py-8 sm:px-6 lg:px-8">
          <div className="mb-6 flex items-center justify-between">
            <h2 className="text-xl font-bold text-slate-900">工具列表</h2>

            <div className="flex gap-2">
              {sortOptions.map((option) => (
                <button
                  key={option.key}
                  onClick={() => setSortBy(option.key)}
                  className={`flex items-center gap-1.5 rounded-lg px-3 py-1.5 text-sm font-medium transition-colors ${
                    sortBy === option.key
                      ? 'bg-slate-900 text-white'
                      : 'border border-slate-200 bg-white text-slate-600 hover:bg-slate-100'
                  }`}
                >
                  {option.label}
                </button>
              ))}
            </div>
          </div>

          {isLoading ? (
            <div className="grid grid-cols-1 gap-6 sm:grid-cols-2 lg:grid-cols-4">
              {[...Array(8)].map((_, index) => (
                <div key={index} className="animate-pulse rounded-2xl border border-slate-100 bg-white p-5">
                  <div className="mb-4 flex items-start justify-between">
                    <div className="h-12 w-12 rounded-xl bg-slate-200" />
                    <div className="h-6 w-16 rounded-full bg-slate-200" />
                  </div>
                  <div className="mb-2 h-6 rounded bg-slate-200" />
                  <div className="mb-4 h-4 rounded bg-slate-200" />
                  <div className="flex gap-2">
                    <div className="h-5 w-12 rounded bg-slate-200" />
                    <div className="h-5 w-12 rounded bg-slate-200" />
                  </div>
                </div>
              ))}
            </div>
          ) : sortedTools.length > 0 ? (
            <div className="grid grid-cols-1 gap-6 sm:grid-cols-2 lg:grid-cols-4">
              {sortedTools.map((tool) => (
                <ToolCardV2 key={tool.id} tool={tool} />
              ))}
            </div>
          ) : (
            <div className="py-16 text-center">
              <div className="mx-auto mb-4 flex h-20 w-20 items-center justify-center rounded-full bg-slate-100">
                <span className="text-4xl">?</span>
              </div>
              <p className="text-slate-500">暂无工具</p>
            </div>
          )}
        </section>
      </main>

      <Footer />
      <AIChatV2 />
    </div>
  );
}
