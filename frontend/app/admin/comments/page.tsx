'use client';

import { useEffect, useState } from 'react';
import { useRouter } from 'next/navigation';
import { Header } from '@/components/layout/Header';
import { Footer } from '@/components/layout/Footer';
import { SearchModal } from '@/components/tools/SearchModal';
import { useAuthStore } from '@/lib/store';
import { MessageSquare, CheckCircle, XCircle, Pin, Trash2 } from 'lucide-react';

interface Comment {
  id: number;
  tool_id: number;
  user_id: number;
  content: string;
  rating: number;
  is_pinned: boolean;
  is_deleted: boolean;
  created_at: string;
  user: {
    id: number;
    username: string;
    avatar_url: string | null;
  };
}

export default function CommentsPage() {
  const router = useRouter();
  const { user, isAdmin } = useAuthStore();
  const [comments, setComments] = useState<Comment[]>([]);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    if (!user || !isAdmin()) {
      router.push('/login');
    }
  }, [user, isAdmin, router]);

  useEffect(() => {
    setLoading(false);
  }, []);

  if (!user || !isAdmin()) {
    return null;
  }

  return (
    <div className="min-h-screen bg-slate-50">
      <Header />
      <SearchModal />

      <main className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8 py-8">
        <div className="mb-8">
          <h1 className="text-3xl font-bold text-slate-900">评论审核</h1>
          <p className="text-slate-500 mt-2">管理和审核用户评论</p>
        </div>

        <div className="bg-white rounded-2xl border border-slate-100 p-6">
          {loading ? (
            <div className="text-center py-12">
              <div className="w-8 h-8 border-2 border-blue-500 border-t-transparent rounded-full animate-spin mx-auto"></div>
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
                <div key={comment.id} className="border border-slate-100 rounded-xl p-4">
                  <div className="flex items-start justify-between">
                    <div className="flex items-center gap-3">
                      <div className="w-8 h-8 bg-slate-200 rounded-full flex items-center justify-center">
                        <span className="text-sm font-medium text-slate-600">
                          {comment.user?.username?.charAt(0).toUpperCase() || 'U'}
                        </span>
                      </div>
                      <div>
                        <p className="font-medium text-slate-900">
                          {comment.user?.username || '未知用户'}
                        </p>
                        <p className="text-sm text-slate-500">
                          工具 #{comment.tool_id} · {new Date(comment.created_at).toLocaleDateString('zh-CN')}
                        </p>
                      </div>
                    </div>
                    <div className="flex items-center gap-2">
                      {comment.rating && (
                        <span className="text-yellow-500 text-sm">
                          {'★'.repeat(comment.rating)}
                        </span>
                      )}
                      {comment.is_pinned && (
                        <span className="inline-flex items-center gap-1 px-2 py-1 bg-yellow-100 text-yellow-700 rounded-full text-xs">
                          <Pin className="w-3 h-3" /> 已置顶
                        </span>
                      )}
                    </div>
                  </div>
                  <p className="mt-3 text-slate-700">{comment.content}</p>
                  <div className="mt-4 flex items-center gap-2">
                    <button className="inline-flex items-center gap-1 px-3 py-1 text-green-600 hover:bg-green-50 rounded-lg text-sm">
                      <CheckCircle className="w-4 h-4" /> 通过
                    </button>
                    <button className="inline-flex items-center gap-1 px-3 py-1 text-red-600 hover:bg-red-50 rounded-lg text-sm">
                      <XCircle className="w-4 h-4" /> 删除
                    </button>
                    <button className="inline-flex items-center gap-1 px-3 py-1 text-blue-600 hover:bg-blue-50 rounded-lg text-sm">
                      <Pin className="w-4 h-4" /> 置顶
                    </button>
                  </div>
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
