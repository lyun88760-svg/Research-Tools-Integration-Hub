'use client';

import { useCallback, useEffect, useState } from 'react';
import { useRouter } from 'next/navigation';
import { Header } from '@/components/layout/Header';
import { Footer } from '@/components/layout/Footer';
import { Button } from '@/components/ui/Button';
import { Input } from '@/components/ui/Input';
import { submissionsApi, categoriesApi } from '@/lib/api';
import { useAuthStore } from '@/lib/store';
import type { Category, ToolSubmission } from '@/types';
import { Loader2, Send, CheckCircle, AlertCircle, Plus } from 'lucide-react';

export default function SubmitToolPage() {
  const router = useRouter();
  const { user, isAuthenticated } = useAuthStore();
  const [submitting, setSubmitting] = useState(false);
  const [error, setError] = useState('');
  const [success, setSuccess] = useState<ToolSubmission | null>(null);
  const [mySubmissions, setMySubmissions] = useState<ToolSubmission[]>([]);
  const [categories, setCategories] = useState<Category[]>([]);
  const [showSubmissions, setShowSubmissions] = useState(false);

  const [formData, setFormData] = useState({
    name: '',
    description: '',
    github_repo: '',
    official_url: '',
    logo_url: '',
    download_url: '',
    programming_language: '',
    license: '',
    tags: '',
    category_id: 0,
  });

  const fetchCategories = useCallback(async () => {
    try {
      const res = await categoriesApi.list();
      setCategories(res.data || []);
    } catch (err) {
      console.error('Failed to fetch categories:', err);
    }
  }, []);

  const fetchMySubmissions = useCallback(async () => {
    try {
      const res = await submissionsApi.list({ page: 1, limit: 10 });
      setMySubmissions(res.data || []);
    } catch (err) {
      console.error('Failed to fetch submissions:', err);
    }
  }, []);

  useEffect(() => {
    if (!isAuthenticated) {
      router.push('/login?redirect=/submit');
      return;
    }
    fetchCategories();
    fetchMySubmissions();
  }, [fetchCategories, fetchMySubmissions, isAuthenticated, router]);

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    setSubmitting(true);
    setError('');
    setSuccess(null);

    try {
      const data = {
        name: formData.name.trim(),
        description: formData.description.trim() || undefined,
        github_repo: formData.github_repo.trim() || undefined,
        official_url: formData.official_url.trim() || undefined,
        logo_url: formData.logo_url.trim() || undefined,
        download_url: formData.download_url.trim() || undefined,
        programming_language: formData.programming_language.trim() || undefined,
        license: formData.license.trim() || undefined,
        tags: formData.tags.trim() || undefined,
        category_id: formData.category_id || undefined,
      };

      const res = await submissionsApi.create(data);
      setSuccess(res.data);
      // Reset form
      setFormData({
        name: '',
        description: '',
        github_repo: '',
        official_url: '',
        logo_url: '',
        download_url: '',
        programming_language: '',
        license: '',
        tags: '',
        category_id: 0,
      });
      // Refresh submissions list
      fetchMySubmissions();
    } catch (err: unknown) {
      const detail = (err as { response?: { data?: { detail?: string } } })?.response?.data?.detail;
      setError(detail || '提交失败，请重试');
    } finally {
      setSubmitting(false);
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

  if (!user) return null;

  return (
    <div className="min-h-screen bg-slate-50">
      <Header />

      <main className="max-w-4xl mx-auto px-4 sm:px-6 lg:px-8 py-8">
        {/* Page Header */}
        <div className="mb-8">
          <h1 className="text-3xl font-bold text-slate-900">提交工具</h1>
          <p className="text-slate-500 mt-2">推荐你发现的优秀科研工具，分享给社区</p>
        </div>

        {/* Success Message */}
        {success && (
          <div className="mb-6 p-4 bg-green-50 border border-green-200 rounded-xl flex items-start gap-3">
            <CheckCircle className="w-5 h-5 text-green-500 mt-0.5 flex-shrink-0" />
            <div>
              <p className="font-medium text-green-800">提交成功！</p>
              <p className="text-sm text-green-700 mt-1">
                你的提交「{success.name}」已收到，正在等待管理员审核。
              </p>
            </div>
          </div>
        )}

        {/* Error Message */}
        {error && (
          <div className="mb-6 p-4 bg-red-50 border border-red-200 rounded-xl flex items-start gap-3">
            <AlertCircle className="w-5 h-5 text-red-500 mt-0.5 flex-shrink-0" />
            <div>
              <p className="font-medium text-red-800">提交失败</p>
              <p className="text-sm text-red-700 mt-1">{error}</p>
            </div>
          </div>
        )}

        <div className="grid grid-cols-1 lg:grid-cols-3 gap-8">
          {/* Submission Form */}
          <div className="lg:col-span-2">
            <div className="bg-white rounded-2xl border border-slate-100 p-6">
              <h2 className="text-lg font-semibold text-slate-900 mb-4 flex items-center gap-2">
                <Plus className="w-5 h-5" />
                工具信息
              </h2>
              <form onSubmit={handleSubmit} className="space-y-4">
                {/* Tool Name (Required) */}
                <div>
                  <label className="block text-sm font-medium text-slate-700 mb-1">
                    工具名称 <span className="text-red-500">*</span>
                  </label>
                  <Input
                    type="text"
                    value={formData.name}
                    onChange={(e) => setFormData({ ...formData, name: e.target.value })}
                    placeholder="例如：ResearchGPT"
                    required
                  />
                </div>

                {/* Description */}
                <div>
                  <label className="block text-sm font-medium text-slate-700 mb-1">
                    工具描述
                  </label>
                  <textarea
                    value={formData.description}
                    onChange={(e) => setFormData({ ...formData, description: e.target.value })}
                    placeholder="简要描述这个工具的功能和用途..."
                    className="w-full px-3 py-2 border border-slate-200 rounded-lg text-sm focus:outline-none focus:ring-2 focus:ring-blue-500"
                    rows={3}
                  />
                </div>

                {/* GitHub Repository */}
                <div>
                  <label className="block text-sm font-medium text-slate-700 mb-1">
                    GitHub 仓库
                  </label>
                  <Input
                    type="text"
                    value={formData.github_repo}
                    onChange={(e) => setFormData({ ...formData, github_repo: e.target.value })}
                    placeholder="owner/repo (例如: openai/research-gpt)"
                  />
                </div>

                {/* Official URL */}
                <div>
                  <label className="block text-sm font-medium text-slate-700 mb-1">
                    官网链接
                  </label>
                  <Input
                    type="url"
                    value={formData.official_url}
                    onChange={(e) => setFormData({ ...formData, official_url: e.target.value })}
                    placeholder="https://example.com"
                  />
                </div>

                {/* Logo URL */}
                <div>
                  <label className="block text-sm font-medium text-slate-700 mb-1">
                    Logo URL
                  </label>
                  <Input
                    type="url"
                    value={formData.logo_url}
                    onChange={(e) => setFormData({ ...formData, logo_url: e.target.value })}
                    placeholder="https://example.com/logo.png"
                  />
                </div>

                {/* Download URL */}
                <div>
                  <label className="block text-sm font-medium text-slate-700 mb-1">
                    下载链接
                  </label>
                  <Input
                    type="url"
                    value={formData.download_url}
                    onChange={(e) => setFormData({ ...formData, download_url: e.target.value })}
                    placeholder="https://example.com/download"
                  />
                </div>

                {/* Programming Language */}
                <div>
                  <label className="block text-sm font-medium text-slate-700 mb-1">
                    编程语言
                  </label>
                  <Input
                    type="text"
                    value={formData.programming_language}
                    onChange={(e) => setFormData({ ...formData, programming_language: e.target.value })}
                    placeholder="例如: Python, JavaScript, Go"
                  />
                </div>

                {/* License */}
                <div>
                  <label className="block text-sm font-medium text-slate-700 mb-1">
                    开源协议
                  </label>
                  <Input
                    type="text"
                    value={formData.license}
                    onChange={(e) => setFormData({ ...formData, license: e.target.value })}
                    placeholder="例如: MIT, Apache-2.0, GPL-3.0"
                  />
                </div>

                {/* Tags */}
                <div>
                  <label className="block text-sm font-medium text-slate-700 mb-1">
                    标签（逗号分隔）
                  </label>
                  <Input
                    type="text"
                    value={formData.tags}
                    onChange={(e) => setFormData({ ...formData, tags: e.target.value })}
                    placeholder="例如: AI, 机器学习, NLP"
                  />
                </div>

                {/* Category */}
                <div>
                  <label className="block text-sm font-medium text-slate-700 mb-1">
                    分类
                  </label>
                  <select
                    value={formData.category_id}
                    onChange={(e) => setFormData({ ...formData, category_id: Number(e.target.value) })}
                    className="w-full px-3 py-2 border border-slate-200 rounded-lg text-sm focus:outline-none focus:ring-2 focus:ring-blue-500"
                  >
                    <option value={0}>选择分类</option>
                    {categories.map((cat) => (
                      <option key={cat.id} value={cat.id}>
                        {cat.name_zh || cat.name_en}
                      </option>
                    ))}
                  </select>
                </div>

                <div className="pt-4">
                  <Button
                    type="submit"
                    className="w-full"
                    disabled={submitting}
                  >
                    {submitting ? (
                      <>
                        <Loader2 className="w-4 h-4 mr-2 animate-spin" />
                        提交中...
                      </>
                    ) : (
                      <>
                        <Send className="w-4 h-4 mr-2" />
                        提交工具
                      </>
                    )}
                  </Button>
                </div>
              </form>
            </div>
          </div>

          {/* Sidebar - My Submissions */}
          <div>
            <div className="bg-white rounded-2xl border border-slate-100 p-6">
              <div className="flex items-center justify-between mb-4">
                <h2 className="text-lg font-semibold text-slate-900">我的提交</h2>
                <button
                  onClick={() => setShowSubmissions(!showSubmissions)}
                  className="text-sm text-blue-600 hover:underline"
                >
                  {showSubmissions ? '收起' : '查看全部'}
                </button>
              </div>

              {mySubmissions.length === 0 ? (
                <p className="text-sm text-slate-500 text-center py-4">暂无提交记录</p>
              ) : (
                <div className="space-y-3">
                  {(showSubmissions ? mySubmissions : mySubmissions.slice(0, 3)).map((sub) => (
                    <div
                      key={sub.id}
                      className="p-3 bg-slate-50 rounded-lg border border-slate-100"
                    >
                      <div className="flex items-start justify-between gap-2">
                        <div className="flex-1 min-w-0">
                          <p className="font-medium text-slate-900 truncate">{sub.name}</p>
                          {sub.github_repo && (
                            <p className="text-xs text-slate-500 truncate mt-0.5">{sub.github_repo}</p>
                          )}
                          {sub.review_comment && (
                            <p className="text-xs text-slate-400 mt-1 italic">原因：{sub.review_comment}</p>
                          )}
                        </div>
                        {getStatusBadge(sub.status)}
                      </div>
                      <p className="text-xs text-slate-400 mt-2">
                        {new Date(sub.created_at).toLocaleDateString('zh-CN')}
                      </p>
                    </div>
                  ))}
                </div>
              )}
            </div>

            {/* Tips */}
            <div className="mt-6 bg-blue-50 rounded-2xl border border-blue-100 p-4">
              <h3 className="font-medium text-blue-900 mb-2">提交提示</h3>
              <ul className="text-sm text-blue-700 space-y-1.5">
                <li>• 工具名称为必填项</li>
                <li>• GitHub 仓库格式：owner/repo</li>
                <li>• 官网链接需以 http:// 或 https:// 开头</li>
                <li>• 提交后将进入审核队列</li>
                <li>• 审核结果会显示在「我的提交」中</li>
              </ul>
            </div>
          </div>
        </div>
      </main>

      <Footer />
    </div>
  );
}
