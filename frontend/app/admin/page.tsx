'use client';

import { useEffect, useState } from 'react';
import Link from 'next/link';
import { useRouter } from 'next/navigation';
import {
  Wrench,
  Users,
  MessageSquare,
  Settings,
  BarChart3,
  Plus,
  Folder,
} from 'lucide-react';
import { Header } from '@/components/layout/Header';
import { useAuthStore } from '@/lib/store';

export default function AdminDashboard() {
  const router = useRouter();
  const { user, isAdmin } = useAuthStore();
  const [activeTab, setActiveTab] = useState('tools');

  useEffect(() => {
    // Check if user is admin
    if (!user || !isAdmin()) {
      router.push('/login');
    }
  }, [user, isAdmin, router]);

  if (!user || !isAdmin()) {
    return null;
  }

  const tabs = [
    { id: 'tools', label: '工具管理', icon: Wrench, href: '/admin/tools' },
    { id: 'users', label: '用户管理', icon: Users, href: '/admin/users' },
    { id: 'comments', label: '评论审核', icon: MessageSquare, href: '/admin/comments' },
    { id: 'settings', label: '系统设置', icon: Settings, href: '/admin/settings' },
  ];

  return (
    <div className="min-h-screen bg-slate-50">
      <Header />

      <main className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8 py-8">
        <div className="mb-8">
          <h1 className="text-3xl font-bold text-slate-900">管理后台</h1>
          <p className="text-slate-500 mt-2">管理平台工具、用户和内容</p>
        </div>

        <div className="grid grid-cols-1 md:grid-cols-4 gap-6">
          {/* Sidebar */}
          <div className="md:col-span-1">
            <div className="bg-white rounded-2xl border border-slate-100 p-4 space-y-2">
              {tabs.map((tab) => (
                <Link
                  key={tab.id}
                  href={tab.href}
                  className={`flex items-center gap-3 px-4 py-3 rounded-xl transition-colors ${
                    activeTab === tab.id
                      ? 'bg-blue-50 text-blue-600'
                      : 'text-slate-600 hover:bg-slate-50'
                  }`}
                >
                  <tab.icon className="w-5 h-5" />
                  <span className="font-medium">{tab.label}</span>
                </Link>
              ))}
            </div>
          </div>

          {/* Content */}
          <div className="md:col-span-3">
            <div className="bg-white rounded-2xl border border-slate-100 p-6">
              <div className="flex items-center justify-between mb-6">
                <h2 className="text-xl font-bold text-slate-900">{tabs.find(t => t.id === activeTab)?.label}</h2>
                <Link
                  href="/admin/tools"
                  className="flex items-center gap-2 px-4 py-2 bg-blue-500 text-white rounded-xl hover:bg-blue-600 transition-colors"
                >
                  <Plus className="w-4 h-4" />
                  管理工具
                </Link>
              </div>

              {/* Stats */}
              <div className="grid grid-cols-2 md:grid-cols-4 gap-4">
                <div className="p-4 bg-slate-50 rounded-xl">
                  <div className="flex items-center gap-2 text-slate-500 mb-1">
                    <Wrench className="w-4 h-4" />
                    <span className="text-sm">工具</span>
                  </div>
                  <p className="text-2xl font-bold text-slate-900">30</p>
                </div>
                <div className="p-4 bg-slate-50 rounded-xl">
                  <div className="flex items-center gap-2 text-slate-500 mb-1">
                    <Users className="w-4 h-4" />
                    <span className="text-sm">用户</span>
                  </div>
                  <p className="text-2xl font-bold text-slate-900">5</p>
                </div>
                <div className="p-4 bg-slate-50 rounded-xl">
                  <div className="flex items-center gap-2 text-slate-500 mb-1">
                    <MessageSquare className="w-4 h-4" />
                    <span className="text-sm">评论</span>
                  </div>
                  <p className="text-2xl font-bold text-slate-900">0</p>
                </div>
                <div className="p-4 bg-slate-50 rounded-xl">
                  <div className="flex items-center gap-2 text-slate-500 mb-1">
                    <BarChart3 className="w-4 h-4" />
                    <span className="text-sm">浏览量</span>
                  </div>
                  <p className="text-2xl font-bold text-slate-900">1.2K</p>
                </div>
              </div>

              {/* Quick Actions */}
              <div className="mt-8">
                <h3 className="font-semibold text-slate-900 mb-4">快捷操作</h3>
                <div className="grid grid-cols-2 md:grid-cols-4 gap-4">
                  <Link
                    href="/admin/tools"
                    className="flex flex-col items-center gap-2 p-4 bg-slate-50 rounded-xl hover:bg-slate-100 transition-colors"
                  >
                    <Wrench className="w-8 h-8 text-blue-500" />
                    <span className="text-sm font-medium">工具管理</span>
                  </Link>
                  <Link
                    href="/admin/tools"
                    className="flex flex-col items-center gap-2 p-4 bg-slate-50 rounded-xl hover:bg-slate-100 transition-colors"
                  >
                    <Plus className="w-8 h-8 text-green-500" />
                    <span className="text-sm font-medium">添加工具</span>
                  </Link>
                  <Link
                    href="/admin/tools"
                    className="flex flex-col items-center gap-2 p-4 bg-slate-50 rounded-xl hover:bg-slate-100 transition-colors"
                  >
                    <Settings className="w-8 h-8 text-purple-500" />
                    <span className="text-sm font-medium">爬虫设置</span>
                  </Link>
                  <Link
                    href="/"
                    className="flex flex-col items-center gap-2 p-4 bg-slate-50 rounded-xl hover:bg-slate-100 transition-colors"
                  >
                    <Folder className="w-8 h-8 text-orange-500" />
                    <span className="text-sm font-medium">返回首页</span>
                  </Link>
                </div>
              </div>
            </div>
          </div>
        </div>
      </main>
    </div>
  );
}
