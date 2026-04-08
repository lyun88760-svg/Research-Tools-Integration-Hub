'use client';

import { useCallback, useEffect, useState } from 'react';
import { useRouter } from 'next/navigation';
import { Header } from '@/components/layout/Header';
import { Footer } from '@/components/layout/Footer';
import { SearchModal } from '@/components/tools/SearchModal';
import { useAuthStore } from '@/lib/store';
import { User, Shield, ShieldCheck, UserCheck, UserX, Loader2 } from 'lucide-react';
import { Button } from '@/components/ui/Button';
import api from '@/lib/api';

interface UserItem {
  id: number;
  email: string;
  username: string;
  role: string;
  is_active: boolean;
  avatar_url: string | null;
  created_at: string;
}

export default function UsersPage() {
  const router = useRouter();
  const { user, isAdmin, token } = useAuthStore();
  const [users, setUsers] = useState<UserItem[]>([]);
  const [loading, setLoading] = useState(true);
  const [updating, setUpdating] = useState<number | null>(null);

  const fetchUsers = useCallback(async () => {
    try {
      const res = await api.get('/api/admin/users', {
        headers: { Authorization: `Bearer ${token}` },
        params: { limit: 100 }
      });
      setUsers(res.data.users || []);
    } catch (err) {
      console.error('Failed to fetch users:', err);
    } finally {
      setLoading(false);
    }
  }, [token]);

  useEffect(() => {
    if (!user || !isAdmin()) {
      router.push('/login');
      return;
    }

    fetchUsers();
  }, [fetchUsers, isAdmin, router, user]);

  const updateUserRole = async (userId: number, newRole: string) => {
    setUpdating(userId);
    try {
      await api.patch(`/api/admin/users/${userId}/role`, 
        { role: newRole },
        { headers: { Authorization: `Bearer ${token}` } }
      );
      // Refresh list
      await fetchUsers();
    } catch (err) {
      console.error('Failed to update role:', err);
      alert('更新角色失败');
    } finally {
      setUpdating(null);
    }
  };

  const toggleUserStatus = async (userId: number, isActive: boolean) => {
    setUpdating(userId);
    try {
      await api.patch(`/api/admin/users/${userId}/status`,
        { is_active: !isActive },
        { headers: { Authorization: `Bearer ${token}` } }
      );
      // Refresh list
      await fetchUsers();
    } catch (err) {
      console.error('Failed to update status:', err);
      alert('更新状态失败');
    } finally {
      setUpdating(null);
    }
  };

  const getRoleBadge = (role: string) => {
    switch (role) {
      case 'admin':
        return (
          <span className="inline-flex items-center gap-1 px-2 py-1 bg-red-100 text-red-700 rounded-full text-xs">
            <Shield className="w-3 h-3" /> 管理员
          </span>
        );
      case 'moderator':
        return (
          <span className="inline-flex items-center gap-1 px-2 py-1 bg-purple-100 text-purple-700 rounded-full text-xs">
            <ShieldCheck className="w-3 h-3" /> 版主
          </span>
        );
      default:
        return (
          <span className="inline-flex items-center gap-1 px-2 py-1 bg-slate-100 text-slate-700 rounded-full text-xs">
            <UserCheck className="w-3 h-3" /> 用户
          </span>
        );
    }
  };

  return (
    <div className="min-h-screen bg-slate-50">
      <Header />
      <SearchModal />

      <main className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8 py-8">
        <div className="mb-8">
          <h1 className="text-3xl font-bold text-slate-900">用户管理</h1>
          <p className="text-slate-500 mt-2">管理平台用户和权限</p>
        </div>

        <div className="bg-white rounded-2xl border border-slate-100 p-6">
          {loading ? (
            <div className="text-center py-12">
              <Loader2 className="w-8 h-8 animate-spin text-blue-500 mx-auto" />
              <p className="text-slate-500 mt-4">加载中...</p>
            </div>
          ) : users.length === 0 ? (
            <div className="text-center py-12">
              <User className="w-12 h-12 text-slate-300 mx-auto" />
              <p className="text-slate-500 mt-4">暂无用户数据</p>
            </div>
          ) : (
            <div className="overflow-x-auto">
              <table className="w-full">
                <thead>
                  <tr className="border-b border-slate-100">
                    <th className="text-left py-3 px-4 text-sm font-semibold text-slate-600">用户</th>
                    <th className="text-left py-3 px-4 text-sm font-semibold text-slate-600">邮箱</th>
                    <th className="text-left py-3 px-4 text-sm font-semibold text-slate-600">角色</th>
                    <th className="text-left py-3 px-4 text-sm font-semibold text-slate-600">状态</th>
                    <th className="text-left py-3 px-4 text-sm font-semibold text-slate-600">注册时间</th>
                    <th className="text-left py-3 px-4 text-sm font-semibold text-slate-600">操作</th>
                  </tr>
                </thead>
                <tbody>
                  {users.map((u) => (
                    <tr key={u.id} className="border-b border-slate-50 hover:bg-slate-50">
                      <td className="py-3 px-4">
                        <div className="flex items-center gap-3">
                          <div className="w-8 h-8 bg-slate-200 rounded-full flex items-center justify-center">
                            <span className="text-sm font-medium text-slate-600">
                              {u.username.charAt(0).toUpperCase()}
                            </span>
                          </div>
                          <span className="font-medium text-slate-900">{u.username}</span>
                        </div>
                      </td>
                      <td className="py-3 px-4 text-slate-600">{u.email}</td>
                      <td className="py-3 px-4">{getRoleBadge(u.role)}</td>
                      <td className="py-3 px-4">
                        {u.is_active ? (
                          <span className="inline-flex items-center gap-1 text-green-600 text-sm">
                            <UserCheck className="w-4 h-4" /> 正常
                          </span>
                        ) : (
                          <span className="inline-flex items-center gap-1 text-red-600 text-sm">
                            <UserX className="w-4 h-4" /> 禁用
                          </span>
                        )}
                      </td>
                      <td className="py-3 px-4 text-slate-600 text-sm">
                        {new Date(u.created_at).toLocaleDateString('zh-CN')}
                      </td>
                      <td className="py-3 px-4">
                        <div className="flex items-center gap-2">
                          <select
                            className="text-sm border border-slate-200 rounded-lg px-2 py-1"
                            value={u.role}
                            onChange={(e) => updateUserRole(u.id, e.target.value)}
                            disabled={updating === u.id}
                          >
                            <option value="user">用户</option>
                            <option value="moderator">版主</option>
                            <option value="admin">管理员</option>
                          </select>
                          <Button
                            variant={u.is_active ? "danger" : "success"}
                            size="sm"
                            onClick={() => toggleUserStatus(u.id, u.is_active)}
                            disabled={updating === u.id}
                          >
                            {updating === u.id ? (
                              <Loader2 className="w-3 h-3 animate-spin" />
                            ) : u.is_active ? (
                              <>
                                <UserX className="w-3 h-3 mr-1" /> 禁用
                              </>
                            ) : (
                              <>
                                <UserCheck className="w-3 h-3 mr-1" /> 启用
                              </>
                            )}
                          </Button>
                        </div>
                      </td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          )}
        </div>
      </main>

      <Footer />
    </div>
  );
}
