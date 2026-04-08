'use client';

import React, { useState, useEffect, useCallback } from 'react';
import Link from 'next/link';
import Image from 'next/image';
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
  Heart,
  MessageSquare,
  Edit2,
  Trash2,
  Send,
  X,
  Loader2,
} from 'lucide-react';
import { Header } from '@/components/layout/Header';
import { Footer } from '@/components/layout/Footer';
import { Button } from '@/components/ui/Button';
import { Badge } from '@/components/ui/Badge';
import { StarRating } from '@/components/ui/StarRating';
import { toolsApi, commentsApi, historyApi } from '@/lib/api';
import { useAuthStore, useFavoritesStore } from '@/lib/store';
import { formatNumber, formatDate, cn } from '@/lib/utils';
import type { Tool, User as UserType } from '@/types';
import { ShareButton } from '@/components/tools/ShareButton';

// Types matching backend API response
interface CommentResponse {
  id: number;
  tool_id: number;
  user_id: number;
  parent_id?: number;
  rating?: number;
  content: string;
  is_edited?: boolean;
  is_pinned?: boolean;
  is_deleted?: boolean;
  created_at: string;
  updated_at?: string;
  user?: {
    id: number;
    username: string;
    avatar_url: string | null;
  };
  replies?: CommentResponse[];
}

// Simple Markdown renderer
function MarkdownContent({ content }: { content: string }) {
  const [copied, setCopied] = useState<string | null>(null);

  const copyCode = async (code: string, id: string) => {
    await navigator.clipboard.writeText(code);
    setCopied(id);
    setTimeout(() => setCopied(null), 2000);
  };

  const renderContent = (text: string) => {
    const lines = text.split('\n');
    const elements: React.ReactElement[] = [];
    let inCodeBlock = false;
    let codeContent = '';
    let codeId = 0;

    lines.forEach((line, i) => {
      if (line.startsWith('```')) {
        if (inCodeBlock) {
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
                  <><Check className="w-3 h-3" />已复制</>
                ) : (
                  <><Copy className="w-3 h-3" />复制</>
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
          inCodeBlock = true;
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
        elements.push(<li key={i} className="ml-4 list-disc text-slate-600">{renderInline(line.slice(2))}</li>);
      } else if (line.match(/^\d+\. /)) {
        const num = line.match(/^(\d+)\. /)?.[1];
        elements.push(<li key={i} className="ml-4 list-decimal text-slate-600">{renderInline(line.slice((num?.length || 0) + 2))}</li>);
      } else if (line.trim()) {
        elements.push(<p key={i} className="text-slate-600 leading-relaxed my-2">{renderInline(line)}</p>);
      }
    });

    return elements;
  };

  const renderInline = (text: string) => {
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

// Comment Item Component
function CommentItem({
  comment,
  currentUser,
  onEdit,
  onDelete,
  onLike,
  likedComments,
}: {
  comment: CommentResponse;
  currentUser: UserType | null;
  onEdit: (comment: CommentResponse) => void;
  onDelete: (commentId: number) => void;
  onLike: (commentId: number) => void;
  likedComments: Set<number>;
}) {
  const isOwner = currentUser?.id === comment.user_id;
  const [showReplies, setShowReplies] = useState(true);

  return (
    <div className="border-b border-slate-100 pb-6 last:border-0 last:pb-0">
      <div className="flex items-start gap-3">
        {/* Avatar */}
        <div className="w-10 h-10 rounded-full bg-gradient-to-br from-blue-500 to-purple-600 flex items-center justify-center flex-shrink-0">
          {comment.user?.avatar_url ? (
            <Image
              src={comment.user.avatar_url}
              alt=""
              width={40}
              height={40}
              className="w-full h-full rounded-full object-cover"
            />
          ) : (
            <span className="text-white font-semibold text-sm">
              {comment.user?.username?.charAt(0).toUpperCase() || 'U'}
            </span>
          )}
        </div>

        <div className="flex-1 min-w-0">
          {/* Header */}
          <div className="flex items-center justify-between mb-2">
            <div className="flex items-center gap-2">
              <span className="font-medium text-slate-900">{comment.user?.username || 'Anonymous'}</span>
              {comment.is_edited && (
                <span className="text-xs text-slate-400">(已编辑)</span>
              )}
            </div>
            <div className="flex items-center gap-2">
              {comment.rating && comment.rating > 0 && (
                <StarRating rating={comment.rating} size="sm" />
              )}
              {/* Actions for owner */}
              {isOwner && (
                <div className="flex items-center gap-1">
                  <button
                    onClick={() => onEdit(comment)}
                    className="p-1 text-slate-400 hover:text-blue-600 transition-colors"
                    title="编辑"
                  >
                    <Edit2 className="w-4 h-4" />
                  </button>
                  <button
                    onClick={() => onDelete(comment.id)}
                    className="p-1 text-slate-400 hover:text-red-600 transition-colors"
                    title="删除"
                  >
                    <Trash2 className="w-4 h-4" />
                  </button>
                </div>
              )}
            </div>
          </div>

          {/* Content */}
          <p className="text-slate-600 whitespace-pre-wrap">{comment.content}</p>

          {/* Footer */}
          <div className="flex items-center gap-4 mt-3">
            <span className="text-sm text-slate-400">{formatDate(comment.created_at)}</span>
            <button
              onClick={() => onLike(comment.id)}
              className={cn(
                'flex items-center gap-1 text-sm transition-colors',
                likedComments.has(comment.id) ? 'text-red-500' : 'text-slate-400 hover:text-red-500'
              )}
            >
              <Heart className={cn('w-4 h-4', likedComments.has(comment.id) && 'fill-current')} />
              <span>赞</span>
            </button>
            {/* Replies toggle */}
            {comment.replies && comment.replies.length > 0 && (
              <button
                onClick={() => setShowReplies(!showReplies)}
                className="flex items-center gap-1 text-sm text-slate-400 hover:text-slate-600"
              >
                <MessageSquare className="w-4 h-4" />
                <span>{showReplies ? '隐藏' : '查看'} {comment.replies.length} 条回复</span>
              </button>
            )}
          </div>

          {/* Replies */}
          {comment.replies && comment.replies.length > 0 && showReplies && (
            <div className="mt-4 ml-4 pl-4 border-l-2 border-slate-100 space-y-4">
              {comment.replies.map((reply) => (
                <div key={reply.id} className="flex items-start gap-2">
                  <div className="w-8 h-8 rounded-full bg-slate-200 flex items-center justify-center flex-shrink-0">
                    {reply.user?.avatar_url ? (
                      <Image
                        src={reply.user.avatar_url}
                        alt=""
                        width={32}
                        height={32}
                        className="w-full h-full rounded-full object-cover"
                      />
                    ) : (
                      <span className="text-slate-600 font-semibold text-xs">
                        {reply.user?.username?.charAt(0).toUpperCase() || 'U'}
                      </span>
                    )}
                  </div>
                  <div className="flex-1 min-w-0">
                    <div className="flex items-center gap-2 mb-1">
                      <span className="font-medium text-slate-800 text-sm">{reply.user?.username || 'Anonymous'}</span>
                      {reply.is_edited && <span className="text-xs text-slate-400">(已编辑)</span>}
                    </div>
                    <p className="text-slate-600 text-sm">{reply.content}</p>
                    <span className="text-xs text-slate-400 mt-1 block">{formatDate(reply.created_at)}</span>
                  </div>
                </div>
              ))}
            </div>
          )}
        </div>
      </div>
    </div>
  );
}

// Comment Form Component
function CommentForm({
  onSubmit,
  onCancel,
  initialValues,
  isSubmitting,
}: {
  onSubmit: (content: string, rating: number) => void;
  onCancel?: () => void;
  initialValues?: { content: string; rating: number };
  isSubmitting: boolean;
}) {
  const [content, setContent] = useState(initialValues?.content || '');
  const [rating, setRating] = useState(initialValues?.rating || 0);

  const handleSubmit = (e: React.FormEvent) => {
    e.preventDefault();
    if (content.trim()) {
      onSubmit(content.trim(), rating);
    }
  };

  return (
    <form onSubmit={handleSubmit} className="space-y-4">
      <div>
        <label className="block text-sm font-medium text-slate-700 mb-2">评分</label>
        <StarRating rating={rating} size="lg" interactive onChange={setRating} />
      </div>
      <div>
        <label className="block text-sm font-medium text-slate-700 mb-2">评论内容</label>
        <textarea
          value={content}
          onChange={(e) => setContent(e.target.value)}
          placeholder="分享你的使用体验..."
          className="w-full px-4 py-3 rounded-xl border border-slate-200 focus:border-blue-500 focus:ring-2 focus:ring-blue-100 outline-none transition-all resize-none"
          rows={4}
        />
      </div>
      <div className="flex justify-end gap-3">
        {onCancel && (
          <Button type="button" variant="outline" onClick={onCancel} disabled={isSubmitting}>
            取消
          </Button>
        )}
        <Button type="submit" disabled={isSubmitting || !content.trim()}>
          {isSubmitting ? (
            <><Loader2 className="w-4 h-4 mr-2 animate-spin" />提交中...</>
          ) : (
            <><Send className="w-4 h-4 mr-2" />发表</>
          )}
        </Button>
      </div>
    </form>
  );
}

interface ToolDetailClientProps {
  toolId: number;
}

export function ToolDetailClient({ toolId }: ToolDetailClientProps) {
  const [tool, setTool] = useState<Tool | null>(null);
  const [comments, setComments] = useState<CommentResponse[]>([]);
  const [totalComments, setTotalComments] = useState(0);
  const [isLoading, setIsLoading] = useState(true);
  const [isCommentsLoading, setIsCommentsLoading] = useState(false);
  const { ids, toggle, fetchFromBackend } = useFavoritesStore();
  const { user } = useAuthStore();
  const isFavorite = tool ? ids.includes(tool.id) : false;

  // Like state (local only - no backend endpoint)
  const [likedComments, setLikedComments] = useState<Set<number>>(new Set());

  // Comment form state
  const [showCommentForm, setShowCommentForm] = useState(false);
  const [editingComment, setEditingComment] = useState<CommentResponse | null>(null);
  const [isSubmitting, setIsSubmitting] = useState(false);

  // Sync favorites from backend on mount
  useEffect(() => {
    fetchFromBackend();
  }, [fetchFromBackend]);

  useEffect(() => {
    if (!toolId || isNaN(toolId)) return;

    const fetchTool = async () => {
      setIsLoading(true);
      try {
        const toolRes = await toolsApi.get(toolId);
        setTool(toolRes.data);
        // 记录浏览历史
        try {
          await historyApi.add(toolId);
        } catch {
          // 忽略浏览历史记录失败
        }
      } catch (error) {
        console.error('Failed to fetch tool:', error);
      } finally {
        setIsLoading(false);
      }
    };

    fetchTool();
  }, [toolId]);

  // Fetch comments
  const fetchComments = useCallback(async () => {
    setIsCommentsLoading(true);
    try {
      const commentsRes = await commentsApi.list(toolId);
      setComments(commentsRes.data?.comments || []);
      setTotalComments(commentsRes.data?.total || 0);
    } catch (error) {
      console.error('Failed to fetch comments:', error);
    } finally {
      setIsCommentsLoading(false);
    }
  }, [toolId]);

  useEffect(() => {
    if (toolId) {
      fetchComments();
    }
  }, [fetchComments, toolId]);

  // Handle new comment submit
  const handleNewComment = async (content: string, rating: number) => {
    if (!user) {
      alert('请先登录');
      return;
    }

    setIsSubmitting(true);
    try {
      await commentsApi.create(toolId, { content, rating, parent_id: undefined });
      setShowCommentForm(false);
      await fetchComments();
    } catch (error: unknown) {
      console.error('Failed to create comment:', error);
      const detail = (error as { response?: { data?: { detail?: string } } })?.response?.data?.detail;
      alert(detail || '发表评论失败');
    } finally {
      setIsSubmitting(false);
    }
  };

  // Handle edit comment
  const handleEditComment = async (content: string, rating: number) => {
    if (!editingComment) return;

    setIsSubmitting(true);
    try {
      const api = (await import('@/lib/api')).default;
      await api.put(`/api/tools/comments/${editingComment.id}`, { content, rating });
      setEditingComment(null);
      await fetchComments();
    } catch (error: unknown) {
      console.error('Failed to update comment:', error);
      const detail = (error as { response?: { data?: { detail?: string } } })?.response?.data?.detail;
      alert(detail || '更新评论失败');
    } finally {
      setIsSubmitting(false);
    }
  };

  // Handle delete comment
  const handleDeleteComment = async (commentId: number) => {
    if (!confirm('确定要删除这条评论吗？')) return;

    try {
      const api = (await import('@/lib/api')).default;
      await api.delete(`/api/tools/comments/${commentId}`);
      await fetchComments();
    } catch (error: unknown) {
      console.error('Failed to delete comment:', error);
      const detail = (error as { response?: { data?: { detail?: string } } })?.response?.data?.detail;
      alert(detail || '删除评论失败');
    }
  };

  // Handle like comment
  const handleLikeComment = (commentId: number) => {
    setLikedComments((prev) => {
      const newSet = new Set(prev);
      if (newSet.has(commentId)) {
        newSet.delete(commentId);
      } else {
        newSet.add(commentId);
      }
      return newSet;
    });
  };

  if (isLoading) {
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

  if (!tool) {
    return (
      <div className="min-h-screen bg-slate-50">
        <Header />
        <div className="max-w-7xl mx-auto px-4 py-8 text-center">
          <p className="text-slate-500">工具不存在</p>
          <Link href="/" className="text-blue-600 hover:underline mt-4 inline-block">
            返回首页
          </Link>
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
              <span className="text-3xl font-bold text-white">
                {((tool.name || tool.name_en || tool.name_zh || 'T') as string).charAt(0)}
              </span>
            </div>

            {/* Info */}
            <div className="flex-1">
              <h1 className="text-3xl font-bold text-slate-900 mb-2">
                {tool.name || tool.name_en || tool.name_zh || '未命名'}
              </h1>
              <p className="text-lg text-slate-500 mb-4">
                {tool.description || tool.description_en || tool.description_zh || ''}
              </p>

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
                {tool.rating_avg !== undefined && tool.rating_avg > 0 && (
                  <div className="flex items-center gap-1.5">
                    <StarRating rating={tool.rating_avg} size="sm" />
                  </div>
                )}
                <Badge variant="outline">v{tool.current_version || tool.version || 'latest'}</Badge>
              </div>

              {/* Actions */}
              <div className="flex flex-wrap gap-3">
                {tool.official_url && (
                  <a href={tool.official_url} target="_blank" rel="noopener noreferrer">
                    <Button><ExternalLink className="w-4 h-4 mr-2" />官网</Button>
                  </a>
                )}
                <a href={`https://github.com/${tool.github_repo}`} target="_blank" rel="noopener noreferrer">
                  <Button variant={tool.official_url ? "secondary" : "default"}>
                    <Github className="w-4 h-4 mr-2" />GitHub
                  </Button>
                </a>
                {tool.download_url && (
                  <a href={tool.download_url} target="_blank" rel="noopener noreferrer">
                    <Button variant="secondary"><Download className="w-4 h-4 mr-2" />下载</Button>
                  </a>
                )}
                <Button
                  variant={isFavorite ? 'default' : 'outline'}
                  onClick={() => toggle(tool.id)}
                >
                  <Heart className={cn('w-4 h-4 mr-2', isFavorite && 'fill-current')} />
                  {isFavorite ? '已收藏' : '收藏'}
                </Button>
                <ShareButton
                  url={tool.share_url || (typeof window !== 'undefined' ? window.location.href : `/tools/${tool.id}`)}
                  title={tool.name || tool.name_en || tool.name_zh || ''}
                  description={tool.description || tool.description_en || tool.description_zh || ''}
                />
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

              {(tool.tutorial_markdown_en || tool.tutorial_markdown_zh || tool.tutorial_markdown) ? (
                <MarkdownContent content={tool.tutorial_markdown_en || tool.tutorial_markdown_zh || tool.tutorial_markdown || ''} />
              ) : (
                <div className="text-center py-8 text-slate-400">
                  <p>暂无本地教程内容</p>
                </div>
              )}

              {/* Links Section */}
              <div className="mt-8 pt-6 border-t border-slate-100">
                <h3 className="font-semibold text-slate-900 mb-4">相关链接</h3>
                <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-3 gap-4">
                  {tool.official_url && (
                    <a href={tool.official_url} target="_blank" rel="noopener noreferrer"
                      className="flex items-center gap-3 p-4 rounded-xl border border-slate-200 hover:border-blue-300 hover:bg-blue-50 transition-colors">
                      <div className="w-10 h-10 rounded-lg bg-blue-100 flex items-center justify-center">
                        <ExternalLink className="w-5 h-5 text-blue-600" />
                      </div>
                      <div className="flex-1 min-w-0">
                        <p className="font-medium text-slate-900 truncate">官网</p>
                        <p className="text-sm text-slate-500 truncate">官方文档</p>
                      </div>
                    </a>
                  )}

                  {tool.github_repo && (
                    <a href={`https://github.com/${tool.github_repo}`} target="_blank" rel="noopener noreferrer"
                      className="flex items-center gap-3 p-4 rounded-xl border border-slate-200 hover:border-blue-300 hover:bg-blue-50 transition-colors">
                      <div className="w-10 h-10 rounded-lg bg-slate-100 flex items-center justify-center">
                        <Github className="w-5 h-5 text-slate-600" />
                      </div>
                      <div className="flex-1 min-w-0">
                        <p className="font-medium text-slate-900 truncate">GitHub</p>
                        <p className="text-sm text-slate-500 truncate">源代码</p>
                      </div>
                    </a>
                  )}

                  {tool.csdn_install_url && (
                    <a href={tool.csdn_install_url} target="_blank" rel="noopener noreferrer"
                      className="flex items-center gap-3 p-4 rounded-xl border border-slate-200 hover:border-blue-300 hover:bg-blue-50 transition-colors">
                      <div className="w-10 h-10 rounded-lg bg-orange-100 flex items-center justify-center">
                        <span className="text-orange-600 font-bold text-sm">安装</span>
                      </div>
                      <div className="flex-1 min-w-0">
                        <p className="font-medium text-slate-900 truncate">{tool.csdn_install_title || 'CSDN 安装教程'}</p>
                        <p className="text-sm text-slate-500 truncate">点击查看</p>
                      </div>
                    </a>
                  )}

                  {tool.csdn_usage_url && (
                    <a href={tool.csdn_usage_url} target="_blank" rel="noopener noreferrer"
                      className="flex items-center gap-3 p-4 rounded-xl border border-slate-200 hover:border-blue-300 hover:bg-blue-50 transition-colors">
                      <div className="w-10 h-10 rounded-lg bg-green-100 flex items-center justify-center">
                        <span className="text-green-600 font-bold text-sm">使用</span>
                      </div>
                      <div className="flex-1 min-w-0">
                        <p className="font-medium text-slate-900 truncate">{tool.csdn_usage_title || 'CSDN 使用教程'}</p>
                        <p className="text-sm text-slate-500 truncate">点击查看</p>
                      </div>
                    </a>
                  )}
                </div>
              </div>
            </div>

            {/* Comments Section */}
            <div className="bg-white rounded-2xl border border-slate-100 p-6 sm:p-8 mt-8">
              <div className="flex items-center justify-between mb-6">
                <h2 className="text-xl font-bold text-slate-900">用户评价 ({totalComments})</h2>
                {!showCommentForm && !editingComment && (
                  <Button onClick={() => setShowCommentForm(true)}>
                    <MessageSquare className="w-4 h-4 mr-2" />
                    发表评价
                  </Button>
                )}
              </div>

              {/* Comment Form */}
              {showCommentForm && (
                <div className="mb-8 p-6 bg-slate-50 rounded-xl">
                  <CommentForm
                    onSubmit={handleNewComment}
                    onCancel={() => setShowCommentForm(false)}
                    isSubmitting={isSubmitting}
                  />
                </div>
              )}

              {/* Edit Form */}
              {editingComment && (
                <div className="mb-8 p-6 bg-slate-50 rounded-xl">
                  <div className="flex items-center justify-between mb-4">
                    <h3 className="font-semibold text-slate-900">编辑评论</h3>
                    <button onClick={() => setEditingComment(null)} className="text-slate-400 hover:text-slate-600">
                      <X className="w-5 h-5" />
                    </button>
                  </div>
                  <CommentForm
                    onSubmit={handleEditComment}
                    onCancel={() => setEditingComment(null)}
                    initialValues={{ content: editingComment.content, rating: editingComment.rating || 0 }}
                    isSubmitting={isSubmitting}
                  />
                </div>
              )}

              {/* Comments List */}
              {isCommentsLoading ? (
                <div className="flex items-center justify-center py-8">
                  <Loader2 className="w-6 h-6 animate-spin text-slate-400" />
                </div>
              ) : comments.length > 0 ? (
                <div className="space-y-6">
                  {comments.map((comment) => (
                    <CommentItem
                      key={comment.id}
                      comment={comment}
                      currentUser={user}
                      onEdit={setEditingComment}
                      onDelete={handleDeleteComment}
                      onLike={handleLikeComment}
                      likedComments={likedComments}
                    />
                  ))}
                </div>
              ) : (
                <p className="text-slate-400 text-center py-8">暂无评论，快来发表第一条评价吧！</p>
              )}

              {/* Not logged in prompt */}
              {!user && !showCommentForm && (
                <div className="mt-6 p-4 bg-slate-50 rounded-xl text-center">
                  <p className="text-slate-500 mb-2">登录后可以发表评价</p>
                  <Link href="/login" className="text-blue-600 hover:underline text-sm">
                    前往登录 →
                  </Link>
                </div>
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
                        <ExternalLink className="w-4 h-4" />官网
                      </span>
                      <a href={tool.official_url} target="_blank" rel="noopener noreferrer"
                        className="text-blue-600 hover:underline text-sm max-w-[150px] truncate">
                        {tool.official_url.replace(/^https?:\/\//, '')}
                      </a>
                    </div>
                  )}
                  <div className="flex items-center justify-between">
                    <span className="text-slate-500 flex items-center gap-2">
                      <Calendar className="w-4 h-4" />更新时间
                    </span>
                    <span className="text-slate-900">{formatDate(tool.updated_at)}</span>
                  </div>
                  <div className="flex items-center justify-between">
                    <span className="text-slate-500 flex items-center gap-2">
                      <User className="w-4 h-4" />作者
                    </span>
                    <span className="text-slate-900">{tool.github_repo?.split('/')[0]}</span>
                  </div>
                  <div className="flex items-center justify-between">
                    <span className="text-slate-500 flex items-center gap-2">
                      <Tag className="w-4 h-4" />版本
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
