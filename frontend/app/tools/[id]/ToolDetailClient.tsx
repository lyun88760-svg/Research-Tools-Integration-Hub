'use client';

import { useEffect, useState } from 'react';
import Link from 'next/link';
import {
  Calendar,
  ChevronLeft,
  Download,
  ExternalLink,
  Eye,
  GitFork,
  Github,
  Heart,
  Star,
  Tag,
  User,
} from 'lucide-react';
import { Header } from '@/components/layout/Header';
import { Footer } from '@/components/layout/Footer';
import { CommentsSection } from '@/components/tools/CommentsSection';
import { LiteratureSection } from '@/components/tools/LiteratureSection';
import { ShareButton } from '@/components/tools/ShareButton';
import { Badge } from '@/components/ui/Badge';
import { Button } from '@/components/ui/Button';
import { MarkdownContent } from '@/components/ui/MarkdownContent';
import { StarRating } from '@/components/ui/StarRating';
import { toolsApi, historyApi } from '@/lib/api';
import { useAuthStore, useFavoritesStore } from '@/lib/store';
import { cn, formatDate, formatNumber } from '@/lib/utils';
import type { Tool } from '@/types';

function parseToolTags(tagsValue: unknown): string[] {
  if (Array.isArray(tagsValue)) {
    return tagsValue.map((tag) => String(tag)).filter(Boolean);
  }

  if (typeof tagsValue !== 'string' || !tagsValue.trim()) {
    return [];
  }

  try {
    const parsed = JSON.parse(tagsValue);
    return Array.isArray(parsed) ? parsed.map((tag) => String(tag)).filter(Boolean) : [];
  } catch {
    return tagsValue
      .split(',')
      .map((tag) => tag.trim())
      .filter(Boolean);
  }
}

interface ToolDetailClientProps {
  toolId: number;
}

export function ToolDetailClient({ toolId }: ToolDetailClientProps) {
  const [tool, setTool] = useState<Tool | null>(null);
  const [isLoading, setIsLoading] = useState(true);
  const { ids, toggle, fetchFromBackend } = useFavoritesStore();
  const { user } = useAuthStore();
  const isFavorite = tool ? ids.includes(tool.id) : false;

  useEffect(() => {
    fetchFromBackend();
  }, [fetchFromBackend]);

  useEffect(() => {
    if (!toolId || Number.isNaN(toolId)) {
      return;
    }

    const fetchTool = async () => {
      setIsLoading(true);
      try {
        const response = await toolsApi.get(toolId);
        setTool(response.data);
        try {
          await historyApi.add(toolId);
        } catch {
          // 忽略浏览历史记录失败，避免影响详情页正常渲染。
        }
      } catch (error) {
        console.error('Failed to fetch tool:', error);
      } finally {
        setIsLoading(false);
      }
    };

    void fetchTool();
  }, [toolId]);

  if (isLoading) {
    return (
      <div className="min-h-screen bg-slate-50">
        <Header />
        <div className="mx-auto max-w-7xl px-4 py-8">
          <div className="animate-pulse">
            <div className="mb-4 h-8 w-32 rounded bg-slate-200" />
            <div className="mb-2 h-12 w-96 rounded bg-slate-200" />
            <div className="h-6 w-64 rounded bg-slate-200" />
          </div>
        </div>
      </div>
    );
  }

  if (!tool) {
    return (
      <div className="min-h-screen bg-slate-50">
        <Header />
        <div className="mx-auto max-w-7xl px-4 py-8 text-center">
          <p className="text-slate-500">工具不存在</p>
          <Link href="/" className="mt-4 inline-block text-blue-600 hover:underline">
            返回首页
          </Link>
        </div>
      </div>
    );
  }

  const toolName = tool.name || tool.name_en || tool.name_zh || '未命名工具';
  const toolDescription = tool.description || tool.description_en || tool.description_zh || '';
  const tutorialContent = tool.tutorial_markdown_en || tool.tutorial_markdown_zh || tool.tutorial_markdown || '';
  const tagList = parseToolTags(tool.tags || tool.tags_en || tool.tags_zh || '[]');

  return (
    <div className="min-h-screen bg-slate-50">
      <Header />

      <main className="mx-auto max-w-7xl px-4 py-8 sm:px-6 lg:px-8">
        <Link href="/" className="mb-6 inline-flex items-center gap-1 text-sm text-slate-500 hover:text-slate-700">
          <ChevronLeft className="h-4 w-4" />
          返回首页
        </Link>

        <div className="mb-8 rounded-2xl border border-slate-100 bg-white p-6 sm:p-8">
          <div className="flex flex-col gap-6 lg:flex-row lg:items-start">
            <div className="flex h-20 w-20 shrink-0 items-center justify-center rounded-2xl bg-gradient-to-br from-blue-500 to-purple-600">
              <span className="text-3xl font-bold text-white">{toolName.charAt(0)}</span>
            </div>

            <div className="flex-1">
              <h1 className="mb-2 text-3xl font-bold text-slate-900">{toolName}</h1>
              <p className="mb-4 text-lg text-slate-500">{toolDescription}</p>

              <div className="mb-6 flex flex-wrap items-center gap-4">
                <div className="flex items-center gap-1.5">
                  <Star className="h-5 w-5 fill-current text-amber-500" />
                  <span className="font-semibold">{formatNumber(tool.github_stars || tool.stars || 0)}</span>
                </div>
                <div className="flex items-center gap-1.5">
                  <GitFork className="h-5 w-5 text-slate-400" />
                  <span className="text-slate-600">{formatNumber(tool.github_forks || tool.forks || 0)}</span>
                </div>
                <div className="flex items-center gap-1.5">
                  <Eye className="h-5 w-5 text-slate-400" />
                  <span className="text-slate-600">{formatNumber(tool.view_count ?? 0)} 次浏览</span>
                </div>
                {tool.rating_avg !== undefined && tool.rating_avg > 0 && (
                  <div className="flex items-center gap-1.5">
                    <StarRating rating={tool.rating_avg} size="sm" />
                  </div>
                )}
                <Badge variant="outline">v{tool.current_version || tool.version || 'latest'}</Badge>
              </div>

              <div className="flex flex-wrap gap-3">
                {tool.official_url && (
                  <a href={tool.official_url} target="_blank" rel="noopener noreferrer">
                    <Button>
                      <ExternalLink className="mr-2 h-4 w-4" />官网
                    </Button>
                  </a>
                )}
                <a href={`https://github.com/${tool.github_repo}`} target="_blank" rel="noopener noreferrer">
                  <Button variant={tool.official_url ? 'secondary' : 'default'}>
                    <Github className="mr-2 h-4 w-4" />GitHub
                  </Button>
                </a>
                {tool.download_url && (
                  <a href={tool.download_url} target="_blank" rel="noopener noreferrer">
                    <Button variant="secondary">
                      <Download className="mr-2 h-4 w-4" />下载
                    </Button>
                  </a>
                )}
                <Button variant={isFavorite ? 'default' : 'outline'} onClick={() => toggle(tool.id)}>
                  <Heart className={cn('mr-2 h-4 w-4', isFavorite && 'fill-current')} />
                  {isFavorite ? '已收藏' : '收藏'}
                </Button>
                <ShareButton
                  url={tool.share_url || (typeof window !== 'undefined' ? window.location.href : `/tools/${tool.id}`)}
                  title={toolName}
                  description={toolDescription}
                />
              </div>
            </div>
          </div>
        </div>

        <div className="grid grid-cols-1 gap-8 lg:grid-cols-3">
          <div className="lg:col-span-2">
            <div className="rounded-2xl border border-slate-100 bg-white p-6 sm:p-8">
              <h2 className="mb-6 text-xl font-bold text-slate-900">使用教程</h2>

              {tutorialContent ? (
                <MarkdownContent content={tutorialContent} />
              ) : (
                <div className="py-8 text-center text-slate-400">
                  <p>暂无本地教程内容</p>
                </div>
              )}

              <div className="mt-8 border-t border-slate-100 pt-6">
                <h3 className="mb-4 font-semibold text-slate-900">相关链接</h3>
                <div className="grid grid-cols-1 gap-4 sm:grid-cols-2 lg:grid-cols-3">
                  {tool.official_url && (
                    <a
                      href={tool.official_url}
                      target="_blank"
                      rel="noopener noreferrer"
                      className="flex items-center gap-3 rounded-xl border border-slate-200 p-4 transition-colors hover:border-blue-300 hover:bg-blue-50"
                    >
                      <div className="flex h-10 w-10 items-center justify-center rounded-lg bg-blue-100">
                        <ExternalLink className="h-5 w-5 text-blue-600" />
                      </div>
                      <div className="min-w-0 flex-1">
                        <p className="truncate font-medium text-slate-900">官网</p>
                        <p className="truncate text-sm text-slate-500">官方文档</p>
                      </div>
                    </a>
                  )}

                  {tool.github_repo && (
                    <a
                      href={`https://github.com/${tool.github_repo}`}
                      target="_blank"
                      rel="noopener noreferrer"
                      className="flex items-center gap-3 rounded-xl border border-slate-200 p-4 transition-colors hover:border-blue-300 hover:bg-blue-50"
                    >
                      <div className="flex h-10 w-10 items-center justify-center rounded-lg bg-slate-100">
                        <Github className="h-5 w-5 text-slate-600" />
                      </div>
                      <div className="min-w-0 flex-1">
                        <p className="truncate font-medium text-slate-900">GitHub</p>
                        <p className="truncate text-sm text-slate-500">源代码</p>
                      </div>
                    </a>
                  )}

                  {tool.csdn_install_url && (
                    <a
                      href={tool.csdn_install_url}
                      target="_blank"
                      rel="noopener noreferrer"
                      className="flex items-center gap-3 rounded-xl border border-slate-200 p-4 transition-colors hover:border-blue-300 hover:bg-blue-50"
                    >
                      <div className="flex h-10 w-10 items-center justify-center rounded-lg bg-orange-100">
                        <span className="text-sm font-bold text-orange-600">安装</span>
                      </div>
                      <div className="min-w-0 flex-1">
                        <p className="truncate font-medium text-slate-900">{tool.csdn_install_title || 'CSDN 安装教程'}</p>
                        <p className="truncate text-sm text-slate-500">点击查看</p>
                      </div>
                    </a>
                  )}

                  {tool.csdn_usage_url && (
                    <a
                      href={tool.csdn_usage_url}
                      target="_blank"
                      rel="noopener noreferrer"
                      className="flex items-center gap-3 rounded-xl border border-slate-200 p-4 transition-colors hover:border-blue-300 hover:bg-blue-50"
                    >
                      <div className="flex h-10 w-10 items-center justify-center rounded-lg bg-green-100">
                        <span className="text-sm font-bold text-green-600">使用</span>
                      </div>
                      <div className="min-w-0 flex-1">
                        <p className="truncate font-medium text-slate-900">{tool.csdn_usage_title || 'CSDN 使用教程'}</p>
                        <p className="truncate text-sm text-slate-500">点击查看</p>
                      </div>
                    </a>
                  )}
                </div>
              </div>
            </div>

            <LiteratureSection toolId={toolId} currentUser={user} />
            <CommentsSection toolId={toolId} currentUser={user} />
          </div>

          <div className="lg:col-span-1">
            <div className="sticky top-24 space-y-6">
              <div className="rounded-2xl border border-slate-100 bg-white p-6">
                <h3 className="mb-4 font-semibold text-slate-900">基本信息</h3>
                <div className="space-y-4">
                  {tool.official_url && (
                    <div className="flex items-center justify-between gap-4">
                      <span className="flex items-center gap-2 text-slate-500">
                        <ExternalLink className="h-4 w-4" />官网
                      </span>
                      <a
                        href={tool.official_url}
                        target="_blank"
                        rel="noopener noreferrer"
                        className="max-w-[150px] truncate text-sm text-blue-600 hover:underline"
                      >
                        {tool.official_url.replace(/^https?:\/\//, '')}
                      </a>
                    </div>
                  )}
                  <div className="flex items-center justify-between gap-4">
                    <span className="flex items-center gap-2 text-slate-500">
                      <Calendar className="h-4 w-4" />更新时间
                    </span>
                    <span className="text-slate-900">{formatDate(tool.updated_at)}</span>
                  </div>
                  <div className="flex items-center justify-between gap-4">
                    <span className="flex items-center gap-2 text-slate-500">
                      <User className="h-4 w-4" />作者
                    </span>
                    <span className="text-slate-900">{tool.github_repo?.split('/')[0]}</span>
                  </div>
                  <div className="flex items-center justify-between gap-4">
                    <span className="flex items-center gap-2 text-slate-500">
                      <Tag className="h-4 w-4" />版本
                    </span>
                    <Badge variant="outline">{tool.current_version || tool.version || 'latest'}</Badge>
                  </div>
                </div>
              </div>

              <div className="rounded-2xl border border-slate-100 bg-white p-6">
                <h3 className="mb-4 font-semibold text-slate-900">标签</h3>
                <div className="flex flex-wrap gap-2">
                  {tagList.length > 0 ? (
                    tagList.map((tag) => (
                      <Badge key={tag} variant="secondary">{tag}</Badge>
                    ))
                  ) : (
                    <p className="text-sm text-slate-400">暂无标签</p>
                  )}
                </div>
              </div>
            </div>
          </div>
        </div>
      </main>

      <Footer />
    </div>
  );
}
