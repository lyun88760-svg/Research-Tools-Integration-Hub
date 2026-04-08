'use client';

import { useState, useEffect } from 'react';
import { Header } from '@/components/layout/Header';
import { Footer } from '@/components/layout/Footer';
import { ToolCardV2 } from '@/components/tools/ToolCardV2';
import { SearchModal } from '@/components/tools/SearchModal';
import { AdvancedSearch } from '@/components/tools/AdvancedSearch';
import { AIChatV2 } from '@/components/tools/AIChatV2';
import { toolsApi, categoriesApi } from '@/lib/api';
import { Star, Clock } from 'lucide-react';
import type { Tool, Category } from '@/types';
import { defaultCategories } from '@/components/tools/CategoryCard';
import Link from 'next/link';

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

  // Sort tools locally when API fails
  const sortedTools = [...tools].sort((a, b) => {
    if (sortBy === 'stars') return (b.github_stars || 0) - (a.github_stars || 0);
    if (sortBy === 'rating') return (b.rating_avg || 0) - (a.rating_avg || 0);
    if (sortBy === 'created_at') return new Date(b.created_at || 0).getTime() - new Date(a.created_at || 0).getTime();
    return 0;
  });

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

    fetchData();
  }, [sortBy]);

  return (
    <div className="min-h-screen bg-slate-50">
      <Header />

      {/* Replace Header search with Cmd+K Modal */}
      <div className="fixed top-3 right-32 z-50 flex items-center gap-2">
        <SearchModal />
        <AdvancedSearch />
      </div>

      <main className="flex-1">
        {/* Hero Section */}
        <div className="bg-white border-b border-slate-100">
          <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8 py-16">
            <div className="max-w-3xl">
              <h1 className="text-4xl sm:text-5xl font-bold text-slate-900 tracking-tight mb-4">
                发现优质科研工具
              </h1>
              <p className="text-xl text-slate-500 mb-8">
                计算机科学与技术科研工具分发与评价平台
              </p>
              <SearchModal />
            </div>
          </div>
        </div>

        {/* Categories Section */}
        <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8 py-12">
          <div className="flex items-center justify-between mb-6">
            <h2 className="text-xl font-bold text-slate-900">分类浏览</h2>
            <Link
              href="/categories"
              className="text-sm text-blue-600 hover:text-blue-700 font-medium"
            >
              查看全部 →
            </Link>
          </div>
          <div className="grid grid-cols-2 sm:grid-cols-4 gap-4">
            {(categories.length > 0 ? categories : defaultCategories)
              .slice(0, 8)
              .map((category) => (
                <Link
                  key={category.id}
                  href={`/categories/${category.slug}`}
                  className="group p-4 bg-white rounded-xl border border-slate-100 hover:border-slate-200 hover:shadow-md transition-all"
                >
                  <div className="flex items-center gap-3">
                    <div className="w-10 h-10 rounded-lg bg-gradient-to-br from-blue-500 to-cyan-400 flex items-center justify-center">
                      <span className="text-white text-lg">📁</span>
                    </div>
                    <div>
                      <h3 className="font-medium text-slate-900 group-hover:text-blue-600">
                        {category.name_zh}
                      </h3>
                      <p className="text-xs text-slate-400">{category.name_en}</p>
                    </div>
                  </div>
                </Link>
              ))}
          </div>
        </div>

        {/* Tools Section */}
        <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8 py-8">
          <div className="flex items-center justify-between mb-6">
            <h2 className="text-xl font-bold text-slate-900">工具列表</h2>

            {/* Sort Options */}
            <div className="flex gap-2">
              {sortOptions.map((option) => (
                <button
                  key={option.key}
                  onClick={() => setSortBy(option.key)}
                  className={`flex items-center gap-1.5 px-3 py-1.5 rounded-lg text-sm font-medium transition-colors ${
                    sortBy === option.key
                      ? 'bg-slate-900 text-white'
                      : 'bg-white text-slate-600 hover:bg-slate-100 border border-slate-200'
                  }`}
                >
                  {option.label}
                </button>
              ))}
            </div>
          </div>

          {/* Grid */}
          {isLoading ? (
            <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-6">
              {[...Array(8)].map((_, i) => (
                <div
                  key={i}
                  className="bg-white rounded-2xl border border-slate-100 p-5 animate-pulse"
                >
                  <div className="flex items-start justify-between mb-4">
                    <div className="w-12 h-12 bg-slate-200 rounded-xl" />
                    <div className="w-16 h-6 bg-slate-200 rounded-full" />
                  </div>
                  <div className="h-6 bg-slate-200 rounded mb-2" />
                  <div className="h-4 bg-slate-200 rounded mb-4" />
                  <div className="flex gap-2">
                    <div className="w-12 h-5 bg-slate-200 rounded" />
                    <div className="w-12 h-5 bg-slate-200 rounded" />
                  </div>
                </div>
              ))}
            </div>
          ) : sortedTools.length > 0 ? (
            <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-6">
              {sortedTools.map((tool) => (
                <ToolCardV2 key={tool.id} tool={tool} />
              ))}
            </div>
          ) : (
            <div className="text-center py-16">
              <div className="w-20 h-20 mx-auto mb-4 rounded-full bg-slate-100 flex items-center justify-center">
                <span className="text-4xl">🔍</span>
              </div>
              <p className="text-slate-500">暂无工具</p>
            </div>
          )}
        </div>
      </main>

      <Footer />
      <AIChatV2 />
    </div>
  );
}

// Demo tools
const demoTools = [
  {
    id: 1,
    name: 'GraphBLAS',
    description: '高性能图计算标准库，基于稀疏矩阵运算',
    github_repo: 'NVIDIA/GraphBLAS',
    stars: 1234,
    forks: 234,
    version: '3.0.0',
    view_count: 5678,
    rating: 4.8,
    status: 'approved',
    created_at: '2024-01-01',
    updated_at: '2024-01-01',
    tags: ['图计算', '高性能', 'GPU'],
  },
  {
    id: 2,
    name: 'Redis',
    description: '开源内存数据结构存储',
    github_repo: 'redis/redis',
    stars: 99000,
    forks: 19000,
    version: '7.2.0',
    view_count: 100000,
    rating: 4.9,
    status: 'approved',
    created_at: '2024-01-01',
    updated_at: '2024-01-01',
    tags: ['数据库', '缓存', '分布式'],
  },
  {
    id: 3,
    name: 'TensorFlow',
    description: '端到端开源机器学习平台',
    github_repo: 'tensorflow/tensorflow',
    stars: 180000,
    forks: 89000,
    version: '2.15.0',
    view_count: 500000,
    rating: 4.7,
    status: 'approved',
    created_at: '2024-01-01',
    updated_at: '2024-01-01',
    tags: ['机器学习', '深度学习', 'AI'],
  },
  {
    id: 4,
    name: 'Kubernetes',
    description: '容器编排平台',
    github_repo: 'kubernetes/kubernetes',
    stars: 99000,
    forks: 36000,
    version: '1.28',
    view_count: 200000,
    rating: 4.8,
    status: 'approved',
    created_at: '2024-01-01',
    updated_at: '2024-01-01',
    tags: ['容器', '编排', '分布式'],
  },
  {
    id: 5,
    name: 'Rust',
    description: '系统编程语言',
    github_repo: 'rust-lang/rust',
    stars: 88000,
    forks: 11600,
    version: '1.75.0',
    view_count: 150000,
    rating: 4.9,
    status: 'approved',
    created_at: '2024-01-01',
    updated_at: '2024-01-01',
    tags: ['编程语言', '系统编程', '安全'],
  },
  {
    id: 6,
    name: 'ClickHouse',
    description: '列式数据库管理系统',
    github_repo: 'ClickHouse/ClickHouse',
    stars: 30000,
    forks: 6000,
    version: '23.12',
    view_count: 80000,
    rating: 4.6,
    status: 'approved',
    created_at: '2024-01-01',
    updated_at: '2024-01-01',
    tags: ['数据库', 'OLAP', '列式存储'],
  },
  {
    id: 7,
    name: 'etcd',
    description: '分布式键值存储',
    github_repo: 'etcd-io/etcd',
    stars: 44000,
    forks: 12000,
    version: '3.5.10',
    view_count: 90000,
    rating: 4.5,
    status: 'approved',
    created_at: '2024-01-01',
    updated_at: '2024-01-01',
    tags: ['分布式', '一致性', 'KV存储'],
  },
  {
    id: 8,
    name: 'gRPC',
    description: '高性能RPC框架',
    github_repo: 'grpc/grpc',
    stars: 39000,
    forks: 10000,
    version: '1.60.0',
    view_count: 75000,
    rating: 4.7,
    status: 'approved',
    created_at: '2024-01-01',
    updated_at: '2024-01-01',
    tags: ['RPC', '微服务', '高性能'],
  },
];

void demoTools;
