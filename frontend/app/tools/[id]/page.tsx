'use client';

import React, { useState, useEffect } from 'react';
import { useParams } from 'next/navigation';
import Link from 'next/link';
import {
  Star,
  GitFork,
  Eye,
  ExternalLink,
  Download,
  Github,
  Calendar,
  User,
  Tag,
  Copy,
  Check,
  ChevronLeft,
} from 'lucide-react';
import { Header } from '@/components/layout/Header';
import { Footer } from '@/components/layout/Footer';
import { Button } from '@/components/ui/Button';
import { Badge } from '@/components/ui/Badge';
import { StarRating } from '@/components/ui/StarRating';
import { toolsApi } from '@/lib/api';
import { useFavoritesStore } from '@/lib/store';
import { formatNumber, formatDate, cn } from '@/lib/utils';
import type { Tool, Comment } from '@/types';

// Simple Markdown renderer
function MarkdownContent({ content }: { content: string }) {
  const [copied, setCopied] = useState<string | null>(null);

  const copyCode = async (code: string, id: string) => {
    await navigator.clipboard.writeText(code);
    setCopied(id);
    setTimeout(() => setCopied(null), 2000);
  };

  // Parse markdown to HTML-like structure
  const renderContent = (text: string) => {
    const lines = text.split('\n');
    const elements: React.ReactElement[] = [];
    let inCodeBlock = false;
    let codeContent = '';
    let codeLang = '';
    let codeId = 0;

    lines.forEach((line, i) => {
      if (line.startsWith('```')) {
        if (inCodeBlock) {
          // End code block
          elements.push(
            <div key={`code-${i}`} className="relative group my-4">
              <button
                onClick={() => copyCode(codeContent, `code-${codeId}`)}
                className={cn(
                  'absolute top-2 right-2 px-2 py-1 text-xs rounded-md',
                  'bg-slate-700 text-slate-300 opacity-0 group-hover:opacity-100',
                  'transition-opacity flex items-center gap-1'
                )}
              >
                {copied === `code-${codeId}` ? (
                  <>
                    <Check className="w-3 h-3" />
                    已复制
                  </>
                ) : (
                  <>
                    <Copy className="w-3 h-3" />
                    复制
                  </>
                )}
              </button>
              <pre className="bg-slate-900 text-slate-100 p-4 rounded-xl overflow-x-auto">
                <code>{codeContent}</code>
              </pre>
            </div>
          );
          codeContent = '';
          inCodeBlock = false;
        } else {
          // Start code block
          inCodeBlock = true;
          codeLang = line.slice(3);
          codeId++;
        }
      } else if (inCodeBlock) {
        codeContent += (codeContent ? '\n' : '') + line;
      } else if (line.startsWith('# ')) {
        elements.push(<h1 key={i} className="text-2xl font-bold mt-8 mb-4">{line.slice(2)}</h1>);
      } else if (line.startsWith('## ')) {
        elements.push(<h2 key={i} className="text-xl font-bold mt-6 mb-3">{line.slice(3)}</h2>);
      } else if (line.startsWith('### ')) {
        elements.push(<h3 key={i} className="text-lg font-semibold mt-4 mb-2">{line.slice(4)}</h3>);
      } else if (line.startsWith('- ')) {
        elements.push(
          <li key={i} className="ml-4 list-disc text-slate-600">
            {renderInline(line.slice(2))}
          </li>
        );
      } else if (line.match(/^\d+\. /)) {
        const num = line.match(/^(\d+)\. /)?.[1];
        elements.push(
          <li key={i} className="ml-4 list-decimal text-slate-600">
            {renderInline(line.slice(num!.length + 2))}
          </li>
        );
      } else if (line.trim()) {
        elements.push(
          <p key={i} className="text-slate-600 leading-relaxed my-2">
            {renderInline(line)}
          </p>
        );
      }
    });

    return elements;
  };

  const renderInline = (text: string) => {
    // Simple inline rendering
    const parts = text.split(/(\*\*[^*]+\*\*|`[^`]+`|\[[^\]]+\]\([^)]+\))/g);
    return parts.map((part, i) => {
      if (part.startsWith('**') && part.endsWith('**')) {
        return <strong key={i} className="font-semibold">{part.slice(2, -2)}</strong>;
      }
      if (part.startsWith('`') && part.endsWith('`')) {
        return <code key={i} className="px-1.5 py-0.5 bg-slate-100 text-slate-800 rounded text-sm">{part.slice(1, -1)}</code>;
      }
      if (part.startsWith('[') && part.includes('](')) {
        const match = part.match(/\[([^\]]+)\]\(([^)]+)\)/);
        if (match) {
          return <a key={i} href={match[2]} className="text-blue-600 hover:underline">{match[1]}</a>;
        }
      }
      return part;
    });
  };

  return <div className="prose prose-slate max-w-none">{renderContent(content)}</div>;
}

export default function ToolDetailPage() {
  const params = useParams();
  const toolId = Number(params.id);
  const [tool, setTool] = useState<Tool | null>(null);
  const [comments, setComments] = useState<Comment[]>([]);
  const [isLoading, setIsLoading] = useState(true);
  const { ids, toggle } = useFavoritesStore();
  const isFavorite = tool ? ids.includes(tool.id) : false;

  useEffect(() => {
    if (!toolId || isNaN(toolId)) return;

    const fetchTool = async () => {
      setIsLoading(true);
      try {
        const [toolRes, commentsRes] = await Promise.all([
          toolsApi.get(toolId),
          commentsApi.list(toolId),
        ]);
        setTool(toolRes.data);
        setComments(commentsRes.data || []);
      } catch (error) {
        console.error('Failed to fetch tool:', error);
      } finally {
        setIsLoading(false);
      }
    };

    fetchTool();
  }, [toolId]);

  if (isLoading || !tool) {
    return (
      <div className="min-h-screen bg-slate-50">
        <Header />
        <div className="max-w-7xl mx-auto px-4 py-8">
          <div className="animate-pulse">
            <div className="h-8 w-32 bg-slate-200 rounded mb-4" />
            <div className="h-12 w-96 bg-slate-200 rounded mb-2" />
            <div className="h-6 w-64 bg-slate-200 rounded" />
          </div>
        </div>
      </div>
    );
  }

  return (
    <div className="min-h-screen bg-slate-50">
      <Header />

      <main className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8 py-8">
        {/* Back Link */}
        <Link
          href="/"
          className="inline-flex items-center gap-1 text-sm text-slate-500 hover:text-slate-700 mb-6"
        >
          <ChevronLeft className="w-4 h-4" />
          返回首页
        </Link>

        {/* Hero Header */}
        <div className="bg-white rounded-2xl border border-slate-100 p-6 sm:p-8 mb-8">
          <div className="flex flex-col lg:flex-row lg:items-start gap-6">
            {/* Logo */}
            <div className="w-20 h-20 rounded-2xl bg-gradient-to-br from-blue-500 to-purple-600 flex items-center justify-center flex-shrink-0">
              <span className="text-3xl font-bold text-white">{((tool.name || tool.name_en || tool.name_zh || 'T') as string).charAt(0)}</span>
            </div>

            {/* Info */}
            <div className="flex-1">
              <h1 className="text-3xl font-bold text-slate-900 mb-2">{tool.name || tool.name_en || tool.name_zh || '未命名'}</h1>
              <p className="text-lg text-slate-500 mb-4">{tool.description || tool.description_en || tool.description_zh || ''}</p>

              {/* Stats */}
              <div className="flex flex-wrap items-center gap-4 mb-6">
                <div className="flex items-center gap-1.5">
                  <Star className="w-5 h-5 text-amber-500 fill-current" />
                  <span className="font-semibold">{formatNumber(tool.github_stars || tool.stars || 0)}</span>
                </div>
                <div className="flex items-center gap-1.5">
                  <GitFork className="w-5 h-5 text-slate-400" />
                  <span className="text-slate-600">{formatNumber(tool.github_forks || tool.forks || 0)}</span>
                </div>
                <div className="flex items-center gap-1.5">
                  <Eye className="w-5 h-5 text-slate-400" />
                  <span className="text-slate-600">{formatNumber(tool.view_count)} 次浏览</span>
                </div>
                <Badge variant="outline">v{tool.current_version || tool.version || 'latest'}</Badge>
              </div>

              {/* Actions */}
              <div className="flex flex-wrap gap-3">
                {tool.official_url && (
                  <a
                    href={tool.official_url}
                    target="_blank"
                    rel="noopener noreferrer"
                  >
                    <Button>
                      <ExternalLink className="w-4 h-4 mr-2" />
                      官网
                    </Button>
                  </a>
                )}
                <a
                  href={`https://github.com/${tool.github_repo}`}
                  target="_blank"
                  rel="noopener noreferrer"
                >
                  <Button variant={tool.official_url ? "secondary" : "default"}>
                    <Github className="w-4 h-4 mr-2" />
                    GitHub
                  </Button>
                </a>
                {tool.download_url && (
                  <a href={tool.download_url} target="_blank" rel="noopener noreferrer">
                    <Button variant="secondary">
                      <Download className="w-4 h-4 mr-2" />
                      下载
                    </Button>
                  </a>
                )}
                <Button
                  variant={isFavorite ? 'default' : 'outline'}
                  onClick={() => toggle(tool.id)}
                >
                  {isFavorite ? '已收藏' : '收藏'}
                </Button>
              </div>
            </div>
          </div>
        </div>

        {/* Content Grid */}
        <div className="grid grid-cols-1 lg:grid-cols-3 gap-8">
          {/* Main Content */}
          <div className="lg:col-span-2">
            <div className="bg-white rounded-2xl border border-slate-100 p-6 sm:p-8">
              <h2 className="text-xl font-bold text-slate-900 mb-6">使用教程</h2>

              {/* Tutorial Content or Links */}
              {(tool.tutorial_markdown_en || tool.tutorial_markdown_zh || tool.tutorial_markdown) ? (
                <MarkdownContent content={tool.tutorial_markdown_en || tool.tutorial_markdown_zh || tool.tutorial_markdown || ''} />
              ) : (
                <div className="text-center py-8 text-slate-400">
                  <p>暂无本地教程内容</p>
                </div>
              )}

              {/* Links Section - Always show */}
              <div className="mt-8 pt-6 border-t border-slate-100">
                <h3 className="font-semibold text-slate-900 mb-4">相关链接</h3>
                <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-3 gap-4">
                  {/* Official Website */}
                  {tool.official_url && (
                    <a
                      href={tool.official_url}
                      target="_blank"
                      rel="noopener noreferrer"
                      className="flex items-center gap-3 p-4 rounded-xl border border-slate-200 hover:border-blue-300 hover:bg-blue-50 transition-colors"
                    >
                      <div className="w-10 h-10 rounded-lg bg-blue-100 flex items-center justify-center">
                        <ExternalLink className="w-5 h-5 text-blue-600" />
                      </div>
                      <div className="flex-1 min-w-0">
                        <p className="font-medium text-slate-900 truncate">官网</p>
                        <p className="text-sm text-slate-500 truncate">官方文档</p>
                      </div>
                    </a>
                  )}

                  {/* GitHub */}
                  {tool.github_repo && (
                    <a
                      href={`https://github.com/${tool.github_repo}`}
                      target="_blank"
                      rel="noopener noreferrer"
                      className="flex items-center gap-3 p-4 rounded-xl border border-slate-200 hover:border-blue-300 hover:bg-blue-50 transition-colors"
                    >
                      <div className="w-10 h-10 rounded-lg bg-slate-100 flex items-center justify-center">
                        <Github className="w-5 h-5 text-slate-600" />
                      </div>
                      <div className="flex-1 min-w-0">
                        <p className="font-medium text-slate-900 truncate">GitHub</p>
                        <p className="text-sm text-slate-500 truncate">源代码</p>
                      </div>
                    </a>
                  )}

                  {/* CSDN Installation Tutorial */}
                  {tool.csdn_install_url && (
                    <a
                      href={tool.csdn_install_url}
                      target="_blank"
                      rel="noopener noreferrer"
                      className="flex items-center gap-3 p-4 rounded-xl border border-slate-200 hover:border-blue-300 hover:bg-blue-50 transition-colors"
                    >
                      <div className="w-10 h-10 rounded-lg bg-orange-100 flex items-center justify-center">
                        <span className="text-orange-600 font-bold text-sm">安装</span>
                      </div>
                      <div className="flex-1 min-w-0">
                        <p className="font-medium text-slate-900 truncate">
                          {tool.csdn_install_title || 'CSDN 安装教程'}
                        </p>
                        <p className="text-sm text-slate-500 truncate">点击查看</p>
                      </div>
                    </a>
                  )}

                  {/* CSDN Usage Tutorial */}
                  {tool.csdn_usage_url && (
                    <a
                      href={tool.csdn_usage_url}
                      target="_blank"
                      rel="noopener noreferrer"
                      className="flex items-center gap-3 p-4 rounded-xl border border-slate-200 hover:border-blue-300 hover:bg-blue-50 transition-colors"
                    >
                      <div className="w-10 h-10 rounded-lg bg-green-100 flex items-center justify-center">
                        <span className="text-green-600 font-bold text-sm">使用</span>
                      </div>
                      <div className="flex-1 min-w-0">
                        <p className="font-medium text-slate-900 truncate">
                          {tool.csdn_usage_title || 'CSDN 使用教程'}
                        </p>
                        <p className="text-sm text-slate-500 truncate">点击查看</p>
                      </div>
                    </a>
                  )}
                </div>
              </div>
            </div>

            {/* Comments Section */}
            <div className="bg-white rounded-2xl border border-slate-100 p-6 sm:p-8 mt-8">
              <h2 className="text-xl font-bold text-slate-900 mb-6">
                用户评价 ({comments.length})
              </h2>

              {comments.length > 0 ? (
                <div className="space-y-6">
                  {comments.map((comment) => (
                    <div key={comment.id} className="border-b border-slate-100 pb-6 last:border-0">
                      <div className="flex items-center justify-between mb-2">
                        <div className="flex items-center gap-2">
                          <div className="w-8 h-8 rounded-full bg-slate-200" />
                          <span className="font-medium text-slate-900">{comment.username}</span>
                        </div>
                        <StarRating rating={comment.rating} size="sm" />
                      </div>
                      <p className="text-slate-600">{comment.content}</p>
                      <p className="text-sm text-slate-400 mt-2">{formatDate(comment.created_at)}</p>
                    </div>
                  ))}
                </div>
              ) : (
                <p className="text-slate-400 text-center py-8">暂无评论，快来发表第一条评价吧！</p>
              )}
            </div>
          </div>

          {/* Sidebar */}
          <div className="lg:col-span-1">
            <div className="sticky top-24 space-y-6">
              {/* Meta Info */}
              <div className="bg-white rounded-2xl border border-slate-100 p-6">
                <h3 className="font-semibold text-slate-900 mb-4">基本信息</h3>
                <div className="space-y-4">
                  {tool.official_url && (
                    <div className="flex items-center justify-between">
                      <span className="text-slate-500 flex items-center gap-2">
                        <ExternalLink className="w-4 h-4" />
                        官网
                      </span>
                      <a
                        href={tool.official_url}
                        target="_blank"
                        rel="noopener noreferrer"
                        className="text-blue-600 hover:underline text-sm max-w-[150px] truncate"
                      >
                        {tool.official_url.replace(/^https?:\/\//, '')}
                      </a>
                    </div>
                  )}
                  <div className="flex items-center justify-between">
                    <span className="text-slate-500 flex items-center gap-2">
                      <Calendar className="w-4 h-4" />
                      更新时间
                    </span>
                    <span className="text-slate-900">{formatDate(tool.updated_at)}</span>
                  </div>
                  <div className="flex items-center justify-between">
                    <span className="text-slate-500 flex items-center gap-2">
                      <User className="w-4 h-4" />
                      作者
                    </span>
                    <span className="text-slate-900">{tool.github_repo.split('/')[0]}</span>
                  </div>
                  <div className="flex items-center justify-between">
                    <span className="text-slate-500 flex items-center gap-2">
                      <Tag className="w-4 h-4" />
                      版本
                    </span>
                    <Badge variant="outline">{tool.current_version || tool.version || 'latest'}</Badge>
                  </div>
                </div>
              </div>

              {/* Tags */}
              <div className="bg-white rounded-2xl border border-slate-100 p-6">
                <h3 className="font-semibold text-slate-900 mb-4">标签</h3>
                <div className="flex flex-wrap gap-2">
                  {(() => {
                    const tagsStr = tool.tags || tool.tags_en || tool.tags_zh || '[]';
                    const tags = typeof tagsStr === 'string' ? JSON.parse(tagsStr) : tagsStr;
                    return (tags || []).map((tag: string) => (
                      <Badge key={tag} variant="secondary">{tag}</Badge>
                    ));
                  })()}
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

// Comments API (inline for simplicity)
const commentsApi = {
  list: (toolId: number) => Promise.resolve({ data: [] as Comment[] }),
};
