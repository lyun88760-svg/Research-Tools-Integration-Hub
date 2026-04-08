'use client';

import { useCallback, useEffect, useState } from 'react';
import { useRouter } from 'next/navigation';
import { Header } from '@/components/layout/Header';
import { Footer } from '@/components/layout/Footer';
import { SearchModal } from '@/components/tools/SearchModal';
import { AIChatV2 } from '@/components/tools/AIChatV2';
import { Button } from '@/components/ui/Button';
import { Badge } from '@/components/ui/Badge';
import { adminToolsApi, categoriesApi } from '@/lib/api';
import { useAuthStore } from '@/lib/store';
import type { Tool, Category } from '@/types';
import { Plus, Edit, Trash2, Check, Star, Eye, GitFork } from 'lucide-react';

export default function AdminToolsPage() {
  const router = useRouter();
  const { user, isAdmin } = useAuthStore();
  const [tools, setTools] = useState<Tool[]>([]);
  const [categories, setCategories] = useState<Category[]>([]);
  const [loading, setLoading] = useState(true);
  const [showForm, setShowForm] = useState(false);
  const [editingTool, setEditingTool] = useState<Tool | null>(null);

  // Form state
  const [formData, setFormData] = useState({
    name: '',
    description: '',
    github_repo: '',
    official_url: '',
    version: '',
    category_id: 0,
    tags: '',
  });

  const fetchData = useCallback(async () => {
    setLoading(true);
    try {
      const [toolsRes, categoriesRes] = await Promise.all([
        adminToolsApi.list({ page_size: 100 }),
        categoriesApi.list(),
      ]);
      setTools(toolsRes.data || []);
      setCategories(categoriesRes.data || []);
    } catch (error) {
      console.error('Failed to fetch data:', error);
    } finally {
      setLoading(false);
    }
  }, []);

  useEffect(() => {
    if (!user || !isAdmin()) {
      router.push('/login');
      return;
    }
    fetchData();
  }, [fetchData, isAdmin, router, user]);

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    try {
      const data = {
        github_repo: formData.github_repo,
        official_url: formData.official_url,
        current_version: formData.version,
        category_id: formData.category_id,
        translations: {
          zh: {
            name: formData.name,
            description: formData.description,
            tags: formData.tags.split(',').map(t => t.trim()),
          },
        },
      };

      if (editingTool) {
        await adminToolsApi.update(editingTool.id, data);
      } else {
        await adminToolsApi.create(data);
      }

      setShowForm(false);
      setEditingTool(null);
      setFormData({ name: '', description: '', github_repo: '', official_url: '', version: '', category_id: 0, tags: '' });
      fetchData();
    } catch (error) {
      console.error('Failed to save tool:', error);
      alert('保存失败');
    }
  };

  const handleDelete = async (id: number) => {
    if (!confirm('确定要删除这个工具吗？')) return;
    try {
      await adminToolsApi.delete(id);
      fetchData();
    } catch (error) {
      console.error('Failed to delete:', error);
    }
  };

  const handleApprove = async (id: number) => {
    try {
      await adminToolsApi.approve(id);
      fetchData();
    } catch (error) {
      console.error('Failed to approve:', error);
    }
  };

  const handleEdit = (tool: Tool) => {
    const rawTags = tool.tags as unknown;
    const resolvedTags =
      typeof rawTags === 'string'
        ? rawTags
        : Array.isArray(rawTags)
          ? rawTags.join(', ')
          : '';

    setEditingTool(tool);
    setFormData({
      name: tool.name || '',
      description: tool.description || '',
      github_repo: tool.github_repo || '',
      official_url: tool.official_url || '',
      version: tool.current_version || '',
      category_id: tool.category_id || 0,
      tags: resolvedTags,
    });
    setShowForm(true);
  };

  if (!user || !isAdmin()) return null;

  return (
    <div className="min-h-screen bg-slate-50">
      <Header />
      <div className="fixed top-3 right-32 z-50">
        <SearchModal />
      </div>

      <main className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8 py-8">
        <div className="flex items-center justify-between mb-8">
          <div>
            <h1 className="text-3xl font-bold text-slate-900">工具管理</h1>
            <p className="text-slate-500 mt-1">管理科研工具库</p>
          </div>
          <Button onClick={() => { setShowForm(true); setEditingTool(null); setFormData({ name: '', description: '', github_repo: '', official_url: '', version: '', category_id: 0, tags: '' }); }}>
            <Plus className="w-4 h-4 mr-2" />
            添加工具
          </Button>
        </div>

        {/* Tool Form Modal */}
        {showForm && (
          <div className="fixed inset-0 z-50 flex items-center justify-center bg-black/50">
            <div className="bg-white rounded-2xl p-6 w-full max-w-lg max-h-[90vh] overflow-y-auto">
              <h2 className="text-xl font-bold mb-4">{editingTool ? '编辑工具' : '添加工具'}</h2>
              <form onSubmit={handleSubmit} className="space-y-4">
                <div>
                  <label className="block text-sm font-medium text-slate-700 mb-1">工具名称</label>
                  <input
                    type="text"
                    value={formData.name}
                    onChange={(e) => setFormData({ ...formData, name: e.target.value })}
                    className="w-full px-3 py-2 border border-slate-200 rounded-lg"
                    required
                  />
                </div>
                <div>
                  <label className="block text-sm font-medium text-slate-700 mb-1">描述</label>
                  <textarea
                    value={formData.description}
                    onChange={(e) => setFormData({ ...formData, description: e.target.value })}
                    className="w-full px-3 py-2 border border-slate-200 rounded-lg"
                    rows={3}
                  />
                </div>
                <div>
                  <label className="block text-sm font-medium text-slate-700 mb-1">GitHub 仓库</label>
                  <input
                    type="text"
                    value={formData.github_repo}
                    onChange={(e) => setFormData({ ...formData, github_repo: e.target.value })}
                    placeholder="owner/repo"
                    className="w-full px-3 py-2 border border-slate-200 rounded-lg"
                    required
                  />
                </div>
                <div>
                  <label className="block text-sm font-medium text-slate-700 mb-1">
                    官网链接 <span className="text-red-500">*</span>
                  </label>
                  <input
                    type="url"
                    value={formData.official_url}
                    onChange={(e) => setFormData({ ...formData, official_url: e.target.value })}
                    placeholder="https://example.com"
                    className="w-full px-3 py-2 border border-slate-200 rounded-lg"
                    required
                  />
                </div>
                <div>
                  <label className="block text-sm font-medium text-slate-700 mb-1">版本号</label>
                  <input
                    type="text"
                    value={formData.version}
                    onChange={(e) => setFormData({ ...formData, version: e.target.value })}
                    placeholder="1.0.0"
                    className="w-full px-3 py-2 border border-slate-200 rounded-lg"
                  />
                </div>
                <div>
                  <label className="block text-sm font-medium text-slate-700 mb-1">分类</label>
                  <select
                    value={formData.category_id}
                    onChange={(e) => setFormData({ ...formData, category_id: Number(e.target.value) })}
                    className="w-full px-3 py-2 border border-slate-200 rounded-lg"
                  >
                    <option value={0}>选择分类</option>
                    {categories.map((cat) => (
                      <option key={cat.id} value={cat.id}>{cat.name_zh}</option>
                    ))}
                  </select>
                </div>
                <div>
                  <label className="block text-sm font-medium text-slate-700 mb-1">标签（逗号分隔）</label>
                  <input
                    type="text"
                    value={formData.tags}
                    onChange={(e) => setFormData({ ...formData, tags: e.target.value })}
                    placeholder="图计算, 高性能, GPU"
                    className="w-full px-3 py-2 border border-slate-200 rounded-lg"
                  />
                </div>
                <div className="flex gap-3 pt-4">
                  <Button type="submit" className="flex-1">保存</Button>
                  <Button type="button" variant="outline" onClick={() => setShowForm(false)}>取消</Button>
                </div>
              </form>
            </div>
          </div>
        )}

        {/* Tools Table */}
        <div className="bg-white rounded-2xl border border-slate-100 overflow-hidden">
          <table className="w-full">
            <thead className="bg-slate-50 border-b border-slate-100">
              <tr>
                <th className="text-left px-6 py-3 text-sm font-medium text-slate-500">工具</th>
                <th className="text-left px-6 py-3 text-sm font-medium text-slate-500">分类</th>
                <th className="text-left px-6 py-3 text-sm font-medium text-slate-500">数据</th>
                <th className="text-left px-6 py-3 text-sm font-medium text-slate-500">状态</th>
                <th className="text-right px-6 py-3 text-sm font-medium text-slate-500">操作</th>
              </tr>
            </thead>
            <tbody>
              {loading ? (
                <tr>
                  <td colSpan={5} className="px-6 py-8 text-center text-slate-400">加载中...</td>
                </tr>
              ) : tools.length === 0 ? (
                <tr>
                  <td colSpan={5} className="px-6 py-8 text-center text-slate-400">暂无工具</td>
                </tr>
              ) : (
                tools.map((tool) => (
                  <tr key={tool.id} className="border-b border-slate-100 hover:bg-slate-50">
                    <td className="px-6 py-4">
                      <div className="font-medium text-slate-900">{tool.name || tool.github_repo || '未命名'}</div>
                      <div className="text-sm text-slate-500">{tool.github_repo}</div>
                    </td>
                    <td className="px-6 py-4">
                      <Badge variant="secondary">
                        {tool.category_id ? `分类${tool.category_id}` : '未分类'}
                      </Badge>
                    </td>
                    <td className="px-6 py-4">
                      <div className="flex items-center gap-3 text-sm text-slate-500">
                        <span className="flex items-center gap-1"><Star className="w-3.5 h-3.5 text-amber-500" /> {tool.github_stars || 0}</span>
                        <span className="flex items-center gap-1"><GitFork className="w-3.5 h-3.5" /> {tool.github_forks || 0}</span>
                        <span className="flex items-center gap-1"><Eye className="w-3.5 h-3.5" /> {tool.view_count || 0}</span>
                      </div>
                    </td>
                    <td className="px-6 py-4">
                      {tool.status === 'approved' ? (
                        <Badge variant="success">已批准</Badge>
                      ) : tool.status === 'pending' ? (
                        <Badge variant="warning">待审核</Badge>
                      ) : (
                        <Badge variant="danger">已拒绝</Badge>
                      )}
                    </td>
                    <td className="px-6 py-4">
                      <div className="flex items-center justify-end gap-2">
                        {tool.status === 'pending' && (
                          <Button size="sm" variant="ghost" onClick={() => handleApprove(tool.id)}>
                            <Check className="w-4 h-4 text-green-500" />
                          </Button>
                        )}
                        <Button size="sm" variant="ghost" onClick={() => handleEdit(tool)}>
                          <Edit className="w-4 h-4" />
                        </Button>
                        <Button size="sm" variant="ghost" onClick={() => handleDelete(tool.id)}>
                          <Trash2 className="w-4 h-4 text-red-500" />
                        </Button>
                      </div>
                    </td>
                  </tr>
                ))
              )}
            </tbody>
          </table>
        </div>
      </main>

      <Footer />
      <AIChatV2 />
    </div>
  );
}
