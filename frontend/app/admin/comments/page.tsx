'use client';

import { useCallback, useEffect, useState } from 'react';
import { useRouter } from 'next/navigation';
import { Header } from '@/components/layout/Header';
import { Footer } from '@/components/layout/Footer';
import { SearchModal } from '@/components/tools/SearchModal';
import { useAuthStore } from '@/lib/store';
import { MessageSquare, Pin, Trash2, Loader2 } from 'lucide-react';
import { Button } from '@/components/ui/Button';
import { cn } from '@/lib/utils';
import api from '@/lib/api';

interface CommentItem {
  id: number;
  tool_id: number;
  user_id: number;
  content: string;
  rating: number | null;
  is_pinned: boolean;
  is_deleted: boolean;
  is_edited: boolean;
  created_at: string;
  username: string;
  tool_name: string | null;
}

export default function CommentsPage() {
  const router = useRouter();
  const { user, isAdmin, token } = useAuthStore();
  const [comments, setComments] = useState<CommentItem[]>([]);
  const [loading, setLoading] = useState(true);
  const [actionLoading, setActionLoading] = useState<number | null>(null);
  const [filter, setFilter] = useState<'all' | 'deleted'>('all');

  const fetchComments = useCallback(async () => {
    setLoading(true);
    try {
      const params: Record<string, string | number | boolean> = { limit: 100 };
      if (filter === 'deleted') {
        params.is_deleted = true;
      }
      const res = await api.get('/api/admin/comments', {
        headers: { Authorization: `Bearer ${token}` },
        params,
      });
      setComments(res.data.comments || []);
    } catch (err) {
      console.error('Failed to fetch comments:', err);
    } finally {
      setLoading(false);
    }
  }, [filter, token]);

  useEffect(() => {
    if (!user || !isAdmin()) {
      router.push('/login');
      return;
    }

    fetchComments();
  }, [fetchComments, isAdmin, router, user]);

  const handlePin = async (commentId: number) => {
    setActionLoading(commentId);
    try {
      await api.patch(`/api/admin/comments/${commentId}/pin`, {}, {
        headers: { Authorization: `Bearer ${token}` },
      });
      await fetchComments();
    } catch (err) {
      console.error('Failed to pin comment:', err);
      alert('操作失败');
    } finally {
      setActionLoading(null);
    }
  };

  const handleDelete = async (commentId: number) => {
    if (!confirm('确定要删除这条评论吗？此操作不可恢复。')) {
      return;
    }
    setActionLoading(commentId);
    try {
      await api.delete(`/api/admin/comments/${commentId}`, {
        headers: { Authorization: `Bearer ${token}` },
      });
      await fetchComments();
    } catch (err) {
      console.error('Failed to delete comment:', err);
      alert('删除失败');
    } finally {
      setActionLoading(null);
    }
  };

  const getRatingStars = (rating: number | null) => {
    if (!rating) return null;
    return (
      <span className="text-yellow-500 text-sm">
        {'★'.repeat(rating)}{'☆'.repeat(5 - rating)}
      </span>
    );
  };

  return (
    <div className="min-h-screen bg-slate-50">
      <Header />
      <SearchModal />

      <main className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8 py-8">
        <div className="mb-8 flex items-center justify-between">
          <div>
            <h1 className="text-3xl font-bold text-slate-900">评论审核</h1>
            <p className="text-slate-500 mt-2">管理和审核用户评论</p>
          </div>
          <div className="flex gap-2">
            <Button
              variant={filter === 'all' ? 'default' : 'secondary'}
              size="sm"
              onClick={() => setFilter('all')}
            >
              全部评论
            </Button>
            <Button
              variant={filter === 'deleted' ? 'default' : 'secondary'}
              size="sm"
              onClick={() => setFilter('deleted')}
            >
              已删除
            </Button>
          </div>
        </div>

        <div className="bg-white rounded-2xl border border-slate-100 p-6">
          {loading ? (
            <div className="text-center py-12">
              <Loader2 className="w-8 h-8 animate-spin text-blue-500 mx-auto" />
              <p className="text-slate-500 mt-4">加载中...</p>
            </div>
          ) : comments.length === 0 ? (
            <div className="text-center py-12">
              <MessageSquare className="w-12 h-12 text-slate-300 mx-auto" />
              <p className="text-slate-500 mt-4">暂无评论</p>
            </div>
          ) : (
            <div className="space-y-4">
              {comments.map((comment) => (
                <div
                  key={comment.id}
                  className={cn(
                    "border border-slate-100 rounded-xl p-4",
                    comment.is_deleted && "bg-red-50 border-red-100"
                  )}
                >
                  <div className="flex items-start justify-between">
                    <div className="flex items-center gap-3">
                      <div className="w-8 h-8 bg-slate-200 rounded-full flex items-center justify-center">
                        <span className="text-sm font-medium text-slate-600">
                          {comment.username?.charAt(0).toUpperCase() || 'U'}
                        </span>
                      </div>
                      <div>
                        <p className="font-medium text-slate-900">
                          {comment.username || '未知用户'}
                          {comment.is_deleted && (
                            <span className="ml-2 text-xs text-red-500">(已删除)</span>
                          )}
                        </p>
                        <p className="text-sm text-slate-500">
                          工具: {comment.tool_name || `#${comment.tool_id}`} · 
                          {new Date(comment.created_at).toLocaleDateString('zh-CN')}
                          {comment.is_edited && ' · 已编辑'}
                        </p>
                      </div>
                    </div>
                    <div className="flex items-center gap-2">
                      {getRatingStars(comment.rating)}
                      {comment.is_pinned && (
                        <span className="inline-flex items-center gap-1 px-2 py-1 bg-yellow-100 text-yellow-700 rounded-full text-xs">
                          <Pin className="w-3 h-3" /> 已置顶
                        </span>
                      )}
                    </div>
                  </div>
                  <p className={cn(
                    "mt-3 text-slate-700",
                    comment.is_deleted && "text-red-400 line-through"
                  )}>
                    {comment.content}
                  </p>
                  {!comment.is_deleted && (
                    <div className="mt-4 flex items-center gap-2">
                      <Button
                        variant="secondary"
                        size="sm"
                        onClick={() => handlePin(comment.id)}
                        disabled={actionLoading === comment.id}
                      >
                        {actionLoading === comment.id ? (
                          <Loader2 className="w-3 h-3 animate-spin" />
                        ) : comment.is_pinned ? (
                          <>
                            <Pin className="w-3 h-3 mr-1" /> 取消置顶
                          </>
                        ) : (
                          <>
                            <Pin className="w-3 h-3 mr-1" /> 置顶
                          </>
                        )}
                      </Button>
                      <Button
                        variant="danger"
                        size="sm"
                        onClick={() => handleDelete(comment.id)}
                        disabled={actionLoading === comment.id}
                      >
                        {actionLoading === comment.id ? (
                          <Loader2 className="w-3 h-3 animate-spin" />
                        ) : (
                          <>
                            <Trash2 className="w-3 h-3 mr-1" /> 删除
                          </>
                        )}
                      </Button>
                    </div>
                  )}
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
