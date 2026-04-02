/**
 * Server Component示例
 * 遵循Next.js 14最佳实践
 */

import React from 'react';
import { notFound } from 'next/navigation';
import { toolsApi } from '@/lib/api-improved';
import { ToolCard } from '@/components/tools/ToolCard';
import { Pagination } from '@/components/ui/Pagination';
import { LoadingSkeleton } from '@/components/ui/LoadingSkeleton';

// TypeScript类型定义
interface Tool {
  id: number;
  name: string;
  description: string;
  logo_url: string;
  github_stars: number;
  view_count: number;
  rating_avg: number;
  programming_language: string;
}

interface ToolsPageProps {
  searchParams?: {
    page?: string;
    limit?: string;
    category?: string;
    sort?: string;
    q?: string;
  };
}

interface ToolsResponse {
  tools: Tool[];
  total: number;
  page: number;
  limit: number;
  pages: number;
}

/**
 * 工具列表页面 - Server Component
 *
 * 在服务器上获取数据，减少客户端JavaScript
 */
export default async function ToolsPage({ searchParams }: ToolsPageProps) {
  // 解析搜索参数
  const page = parseInt(searchParams.page || '1', 10);
  const limit = parseInt(searchParams.limit || '20', 10);
  const category = searchParams.category;
  const sort = searchParams.sort || 'created_at';
  const query = searchParams.q;

  // 在服务器上获取数据（使用并行请求优化）
  const [toolsData, starsRankingData] = await Promise.all([
    // 获取工具列表
    toolsApi.list({
      page,
      limit,
      category_id: category ? parseInt(category) : undefined,
      sort,
      q: query,
    }).catch((error) => {
      console.error('Failed to fetch tools:', error);
      return { tools: [], total: 0, page, limit, pages: 0 };
    }) as Promise<ToolsResponse>,

    // 并行获取热门工具（用于展示）
    toolsApi.list({
      page: 1,
      limit: 5,
      sort: 'github_stars',
      order: 'desc',
    }).catch(() => ({ tools: [], total: 0, page: 1, limit: 5, pages: 0 }))
      as Promise<ToolsResponse>,
  ]);

  const { tools, total, pages } = toolsData;

  // 如果没有找到结果
  if (tools.length === 0 && page > 1) {
    notFound();
  }

  return (
    <div className="min-h-screen bg-gray-50">
      {/* 页面头部 */}
      <div className="bg-white border-b border-gray-200">
        <div className="max-w-7xl mx-auto px-8 py-6">
          <h1 className="text-3xl font-bold text-gray-900">
            Research Tools
          </h1>
          <p className="mt-2 text-gray-600">
            Discover and explore the best tools for computer science research
          </p>
        </div>
      </div>

      {/* 工具列表 */}
      <div className="max-w-7xl mx-auto px-8 py-8">
        {query && (
          <div className="mb-6 bg-blue-50 border border-blue-200 rounded-lg p-4">
            <p className="text-blue-800">
              Search results for: <strong>&quot;{query}&quot;</strong>
              ({total} tools found)
            </p>
          </div>
        )}

        {tools.length === 0 ? (
          <div className="text-center py-12">
            <p className="text-gray-600 text-lg">
              {query
                ? `No tools found for "${query}"`
                : 'No tools available yet'}
            </p>
          </div>
        ) : (
          <>
            {/* 工具网格 */}
            <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-6">
              {tools.map((tool) => (
                <ToolCard key={tool.id} tool={tool} />
              ))}
            </div>

            {/* 分页 */}
            {pages > 1 && (
              <div className="mt-8 flex justify-center">
                <Pagination
                  currentPage={page}
                  totalPages={pages}
                  baseUrl="/tools"
                  searchParams={searchParams}
                />
              </div>
            )}
          </>
        )}
      </div>

      {/* 侧边栏 - 热门工具 */}
      {starsRankingData.tools.length > 0 && (
        <div className="fixed right-0 top-20 w-80 h-full overflow-y-auto bg-white border-l border-gray-200 p-6 hidden lg:block">
          <h2 className="text-lg font-semibold text-gray-900 mb-4">
            Popular Tools
          </h2>
          <div className="space-y-4">
            {starsRankingData.tools.map((tool) => (
              <div
                key={tool.id}
                className="flex items-center space-x-3 p-3 hover:bg-gray-50 rounded-lg transition"
              >
                <img
                  src={tool.logo_url || '/default-tool-icon.png'}
                  alt={tool.name}
                  className="w-12 h-12 rounded-lg object-cover"
                />
                <div className="flex-1 min-w-0">
                  <h3 className="text-sm font-medium text-gray-900 truncate">
                    {tool.name}
                  </h3>
                  <p className="text-xs text-gray-600 flex items-center mt-1">
                    <span className="mr-1">⭐</span>
                    {tool.github_stars} stars
                  </p>
                </div>
              </div>
            ))}
          </div>
        </div>
      )}
    </div>
  );
}

/**
 * 生成元数据（用于SEO）
 */
export async function generateMetadata({ searchParams }: ToolsPageProps) {
  const query = searchParams.q;
  const title = query
    ? `Search Results for "${query}" - Research Tools`
    : 'Research Tools - Computer Science';

  return {
    title,
    description: query
      ? `Search results for ${query} in research tools`
      : 'Discover computer science research tools and software',
  };
}

/**
 * 生成静态参数（用于静态生成）
 */
export async function generateStaticParams() {
  // 为前10页生成静态路径
  return Array.from({ length: 10 }, (_, i) => ({
    page: (i + 1).toString(),
  }));
}
