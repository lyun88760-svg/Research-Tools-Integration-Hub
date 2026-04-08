'use client';

import { useCallback, useEffect, useState } from 'react';
import { useRouter } from 'next/navigation';
import { Header } from '@/components/layout/Header';
import { Footer } from '@/components/layout/Footer';
import { SearchModal } from '@/components/tools/SearchModal';
import { AIChatV2 } from '@/components/tools/AIChatV2';
import { Button } from '@/components/ui/Button';
import { adminSubmissionsApi } from '@/lib/api';
import { useAuthStore } from '@/lib/store';
import type { ToolSubmission } from '@/types';
import { Loader2, Check, X, ChevronLeft, ChevronRight, RefreshCw } from 'lucide-react';

export default function AdminSubmissionsPage() {
  const router = useRouter();
  const { user, isAdmin } = useAuthStore();
  const [submissions, setSubmissions] = useState<ToolSubmission[]>([]);
  const [loading, setLoading] = useState(true);
  const [page, setPage] = useState(1);
  const [totalPages, setTotalPages] = useState(1);
  const [total, setTotal] = useState(0);
  const [processingIds, setProcessingIds] = useState<Set<number>>(new Set());
  const [actionType, setActionType] = useState<'pending' | 'all'>('pending');
  const [statusFilter, setStatusFilter] = useState<string>('');

  const fetchSubmissions = useCallback(async () => {
    setLoading(true);
    try {
      const params = { page, limit: 20 };
      let res;
      if (actionType === 'pending') {
        res = await adminSubmissionsApi.listPending(params);
      } else {
        res = await adminSubmissionsApi.listAll({ ...params, status_filter: statusFilter || undefined });
      }
      setSubmissions(res.data || []);
      setTotal(res.total || 0);
      setTotalPages(res.pages || 1);
    } catch (error) {
      console.error('Failed to fetch submissions:', error);
    } finally {
      setLoading(false);
    }
  }, [actionType, page, statusFilter]);

  useEffect(() => {
    if (!user || !isAdmin()) {
      router.push('/login');
      return;
    }
    fetchSubmissions();
  }, [fetchSubmissions, isAdmin, router, user]);

  const handleApprove = async (id: number) => {
    if (!confirm('确定要通过这个提交吗？')) return;
    setProcessingIds(prev => new Set([...prev, id]));
    try {
      await adminSubmissionsApi.approve(id);
      fetchSubmissions();
    } catch (error) {
      console.error('Failed to approve:', error);
      alert('操作失败');
    } finally {
      setProcessingIds(prev => {
        const next = new Set(prev);
        next.delete(id);
        return next;
      });
    }
  };

  const handleReject = async (id: number) => {
    const reason = prompt('请输入拒绝原因（可选）：');
    setProcessingIds(prev => new Set([...prev, id]));
    try {
      await adminSubmissionsApi.reject(id, reason || undefined);
      fetchSubmissions();
    } catch (error) {
      console.error('Failed to reject:', error);
      alert('操作失败');
    } finally {
      setProcessingIds(prev => {
        const next = new Set(prev);
        next.delete(id);
        return next;
      });
    }
  };

  const getStatusBadge = (status: string) => {
    switch (status) {
      case 'pending':
        return <span className="px-2 py-1 text-xs rounded-full bg-yellow-100 text-yellow-700">待审核</span>;
      case 'approved':
        return <span className="px-2 py-1 text-xs rounded-full bg-green-100 text-green-700">已通过</span>;
      case 'rejected':
        return <span className="px-2 py-1 text-xs rounded-full bg-red-100 text-red-700">已拒绝</span>;
      default:
        return <span className="px-2 py-1 text-xs rounded-full bg-gray-100 text-gray-700">{status}</span>;
    }
  };

  if (!user || !isAdmin()) return null;

  return (
    <div className="min-h-screen bg-slate-50">
      <Header />
      <div className="fixed top-3 right-32 z-50">
        <SearchModal />
      </div>

      <main className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8 py-8">
        {/* Page Header */}
        <div className="flex items-center justify-between mb-8">
          <div>
            <h1 className="text-3xl font-bold text-slate-900">提交审核</h1>
            <p className="text-slate-500 mt-1">审核用户提交的科研工具</p>
          </div>
          <div className="flex items-center gap-3">
            {/* Tab Toggle */}
            <div className="flex bg-white border border-slate-200 rounded-lg p-1">
              <button
                onClick={() => { setActionType('pending'); setPage(1); }}
                className={`px-3 py-1.5 text-sm rounded-md transition-colors ${
                  actionType === 'pending' ? 'bg-slate-900 text-white' : 'text-slate-600 hover:bg-slate-100'
                }`}
              >
                待审核
              </button>
              <button
                onClick={() => { setActionType('all'); setPage(1); }}
                className={`px-3 py-1.5 text-sm rounded-md transition-colors ${
                  actionType === 'all' ? 'bg-slate-900 text-white' : 'text-slate-600 hover:bg-slate-100'
                }`}
              >
                全部
              </button>
            </div>
            <Button variant="outline" size="sm" onClick={fetchSubmissions}>
              <RefreshCw className="w-4 h-4 mr-2" />
              刷新
            </Button>
          </div>
        </div>

        {/* Status Filter (only when showing all) */}
        {actionType === 'all' && (
          <div className="flex items-center gap-2 mb-4">
            <span className="text-sm text-slate-500">状态筛选：</span>
            <select
              value={statusFilter}
              onChange={(e) => { setStatusFilter(e.target.value); setPage(1); }}
              className="px-3 py-1.5 text-sm border border-slate-200 rounded-lg focus:outline-none focus:ring-2 focus:ring-blue-500"
            >
              <option value="">全部</option>
              <option value="pending">待审核</option>
              <option value="approved">已通过</option>
              <option value="rejected">已拒绝</option>
            </select>
          </div>
        )}

        {/* Stats */}
        <div className="bg-white rounded-2xl border border-slate-100 p-4 mb-6 flex items-center justify-between">
          <div className="text-sm text-slate-500">
            共 {total} 条提交记录
          </div>
          <div className="flex items-center gap-2">
            <button
              onClick={() => setPage(p => Math.max(1, p - 1))}
              disabled={page <= 1}
              className="p-1.5 rounded-lg border border-slate-200 disabled:opacity-50 disabled:cursor-not-allowed hover:bg-slate-50"
            >
              <ChevronLeft className="w-4 h-4" />
            </button>
            <span className="text-sm text-slate-600">
              第 {page} / {totalPages} 页
            </span>
            <button
              onClick={() => setPage(p => Math.min(totalPages, p + 1))}
              disabled={page >= totalPages}
              className="p-1.5 rounded-lg border border-slate-200 disabled:opacity-50 disabled:cursor-not-allowed hover:bg-slate-50"
            >
              <ChevronRight className="w-4 h-4" />
            </button>
          </div>
        </div>

        {/* Submissions Table */}
        <div className="bg-white rounded-2xl border border-slate-100 overflow-hidden">
          <table className="w-full">
            <thead className="bg-slate-50 border-b border-slate-100">
              <tr>
                <th className="text-left px-6 py-3 text-sm font-medium text-slate-500">工具信息</th>
                <th className="text-left px-6 py-3 text-sm font-medium text-slate-500">提交者</th>
                <th className="text-left px-6 py-3 text-sm font-medium text-slate-500">分类/语言</th>
                <th className="text-left px-6 py-3 text-sm font-medium text-slate-500">状态</th>
                <th className="text-left px-6 py-3 text-sm font-medium text-slate-500">提交时间</th>
                <th className="text-right px-6 py-3 text-sm font-medium text-slate-500">操作</th>
              </tr>
            </thead>
            <tbody>
              {loading ? (
                <tr>
                  <td colSpan={6} className="px-6 py-12 text-center">
                    <Loader2 className="w-6 h-6 animate-spin text-slate-400 mx-auto" />
                    <p className="text-sm text-slate-500 mt-2">加载中...</p>
                  </td>
                </tr>
              ) : submissions.length === 0 ? (
                <tr>
                  <td colSpan={6} className="px-6 py-12 text-center text-slate-400">
                    暂无提交记录
                  </td>
                </tr>
              ) : (
                submissions.map((sub) => (
                  <tr key={sub.id} className="border-b border-slate-100 hover:bg-slate-50">
                    <td className="px-6 py-4">
                      <div className="font-medium text-slate-900">{sub.name}</div>
                      {sub.description && (
                        <p className="text-sm text-slate-500 line-clamp-1 mt-0.5">{sub.description}</p>
                      )}
                      {sub.github_repo && (
                        <p className="text-xs text-slate-400 mt-1">{sub.github_repo}</p>
                      )}
                      {sub.official_url && (
                        <a
                          href={sub.official_url}
                          target="_blank"
                          rel="noopener noreferrer"
                          className="text-xs text-blue-600 hover:underline mt-1 block"
                        >
                          {sub.official_url}
                        </a>
                      )}
                      {sub.review_comment && (
                        <p className="text-xs text-red-500 mt-1 italic">拒绝原因：{sub.review_comment}</p>
                      )}
                    </td>
                    <td className="px-6 py-4">
                      <div className="text-sm text-slate-900">{sub.submitter_username || '-'}</div>
                      <div className="text-xs text-slate-400">{sub.submitter_email || ''}</div>
                    </td>
                    <td className="px-6 py-4">
                      <div className="text-sm text-slate-600">
                        {sub.category_id ? `分类${sub.category_id}` : '-'}
                      </div>
                      {sub.programming_language && (
                        <div className="text-xs text-slate-400">{sub.programming_language}</div>
                      )}
                    </td>
                    <td className="px-6 py-4">
                      {getStatusBadge(sub.status)}
                    </td>
                    <td className="px-6 py-4">
                      <div className="text-sm text-slate-500">
                        {new Date(sub.created_at).toLocaleDateString('zh-CN')}
                      </div>
                      <div className="text-xs text-slate-400">
                        {new Date(sub.created_at).toLocaleTimeString('zh-CN')}
                      </div>
                    </td>
                    <td className="px-6 py-4">
                      <div className="flex items-center justify-end gap-2">
                        {sub.status === 'pending' && (
                          <>
                            <Button
                              size="sm"
                              variant="ghost"
                              onClick={() => handleApprove(sub.id)}
                              disabled={processingIds.has(sub.id)}
                              title="通过"
                            >
                              {processingIds.has(sub.id) ? (
                                <Loader2 className="w-4 h-4 animate-spin text-green-500" />
                              ) : (
                                <Check className="w-4 h-4 text-green-500" />
                              )}
                            </Button>
                            <Button
                              size="sm"
                              variant="ghost"
                              onClick={() => handleReject(sub.id)}
                              disabled={processingIds.has(sub.id)}
                              title="拒绝"
                            >
                              <X className="w-4 h-4 text-red-500" />
                            </Button>
                          </>
                        )}
                      </div>
                    </td>
                  </tr>
                ))
              )}
            </tbody>
          </table>
        </div>

        {/* Pagination */}
        {totalPages > 1 && (
          <div className="mt-6 flex items-center justify-center gap-2">
            <Button
              variant="outline"
              size="sm"
              onClick={() => setPage(p => Math.max(1, p - 1))}
              disabled={page <= 1}
            >
              上一页
            </Button>
            <span className="text-sm text-slate-600 px-4">
              第 {page} / {totalPages} 页
            </span>
            <Button
              variant="outline"
              size="sm"
              onClick={() => setPage(p => Math.min(totalPages, p + 1))}
              disabled={page >= totalPages}
            >
              下一页
            </Button>
          </div>
        )}
      </main>

      <Footer />
      <AIChatV2 />
    </div>
  );
}
