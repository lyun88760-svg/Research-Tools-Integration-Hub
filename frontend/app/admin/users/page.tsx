'use client';

import { useEffect, useState } from 'react';
import { useRouter } from 'next/navigation';
import { Header } from '@/components/layout/Header';
import { Footer } from '@/components/layout/Footer';
import { SearchModal } from '@/components/tools/SearchModal';
import { useAuthStore } from '@/lib/store';
import { adminToolsApi } from '@/lib/api';
import { User, Shield, ShieldCheck, UserCheck, UserX } from 'lucide-react';

interface UserItem {
  id: number;
  email: string;
  username: string;
  role: string;
  is_active: boolean;
  created_at: string;
}

export default function UsersPage() {
  const router = useRouter();
  const { user, isAdmin } = useAuthStore();
  const [users, setUsers] = useState<UserItem[]>([]);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    if (!user || !isAdmin()) {
      router.push('/login');
      return;
    }

    // Fetch users from admin API
    adminToolsApi.list().then((res) => {
      // Note: adminToolsApi returns tools, we need a separate users endpoint
      // For now, we'll show empty state
      setLoading(false);
    }).catch(() => {
      setLoading(false);
    });
  }, [user, isAdmin, router]);

  if (!user || !isAdmin()) {
    return null;
  }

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
              <div className="w-8 h-8 border-2 border-blue-500 border-t-transparent rounded-full animate-spin mx-auto"></div>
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
                        <select className="text-sm border border-slate-200 rounded-lg px-2 py-1">
                          <option value="">修改角色</option>
                          <option value="user">用户</option>
                          <option value="moderator">版主</option>
                          <option value="admin">管理员</option>
                        </select>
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
