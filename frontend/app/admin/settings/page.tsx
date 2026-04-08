'use client';

import { useCallback, useEffect, useState } from 'react';
import { useRouter } from 'next/navigation';
import { Header } from '@/components/layout/Header';
import { Footer } from '@/components/layout/Footer';
import { SearchModal } from '@/components/tools/SearchModal';
import { useAuthStore } from '@/lib/store';
import { Globe, Bell, Lock, Github, Bot, Eye, EyeOff, Save, Loader2 } from 'lucide-react';
import { Button } from '@/components/ui/Button';
import { cn } from '@/lib/utils';

interface SystemSetting {
  id: number;
  key: string;
  value: string | null;
  description: string | null;
  is_sensitive: boolean;
}

export default function SettingsPage() {
  const router = useRouter();
  const { user, isAdmin, token } = useAuthStore();
  const [loading, setLoading] = useState(true);
  const [saving, setSaving] = useState(false);
  const [showApiKey, setShowApiKey] = useState(false);
  const [message, setMessage] = useState<{ type: 'success' | 'error'; text: string } | null>(null);

  // Settings state
  const [settings, setSettings] = useState<Record<string, string>>({});

  const fetchSettings = useCallback(async () => {
    try {
      const res = await fetch('http://localhost:8001/api/admin/settings', {
        headers: {
          'Authorization': `Bearer ${token}`,
        },
      });
      if (res.ok) {
        const data: SystemSetting[] = await res.json();
        const settingsMap: Record<string, string> = {};
        data.forEach((s) => {
          settingsMap[s.key] = s.value || '';
        });
        setSettings(settingsMap);
      }
    } catch (error) {
      console.error('Failed to fetch settings:', error);
    } finally {
      setLoading(false);
    }
  }, [token]);

  useEffect(() => {
    if (!user || !isAdmin()) {
      router.push('/login');
      return;
    }

    fetchSettings();
  }, [fetchSettings, isAdmin, router, user]);

  const updateSetting = (key: string, value: string) => {
    setSettings((prev) => ({ ...prev, [key]: value }));
  };

  const saveSettings = async () => {
    setSaving(true);
    setMessage(null);

    try {
      for (const [key, value] of Object.entries(settings)) {
        const res = await fetch(`http://localhost:8001/api/admin/settings/${key}`, {
          method: 'PUT',
          headers: {
            'Authorization': `Bearer ${token}`,
            'Content-Type': 'application/json',
          },
          body: JSON.stringify({ value }),
        });

        if (!res.ok) {
          throw new Error(`Failed to save ${key}`);
        }
      }
      setMessage({ type: 'success', text: '设置保存成功' });
    } catch {
      setMessage({ type: 'error', text: '保存失败，请重试' });
    } finally {
      setSaving(false);
    }
  };

  if (!user || !isAdmin()) {
    return null;
  }

  if (loading) {
    return (
      <div className="min-h-screen bg-slate-50">
        <Header />
        <div className="flex items-center justify-center h-64">
          <Loader2 className="w-8 h-8 animate-spin text-blue-500" />
        </div>
      </div>
    );
  }

  return (
    <div className="min-h-screen bg-slate-50">
      <Header />
      <SearchModal />

      <main className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8 py-8">
        <div className="mb-8 flex items-center justify-between">
          <div>
            <h1 className="text-3xl font-bold text-slate-900">系统设置</h1>
            <p className="text-slate-500 mt-2">配置平台各项功能</p>
          </div>
          <Button onClick={saveSettings} disabled={saving}>
            {saving ? (
              <>
                <Loader2 className="w-4 h-4 mr-2 animate-spin" />
                保存中...
              </>
            ) : (
              <>
                <Save className="w-4 h-4 mr-2" />
                保存设置
              </>
            )}
          </Button>
        </div>

        {message && (
          <div
            className={cn(
              'mb-6 p-4 rounded-xl',
              message.type === 'success'
                ? 'bg-green-50 text-green-700 border border-green-200'
                : 'bg-red-50 text-red-700 border border-red-200'
            )}
          >
            {message.text}
          </div>
        )}

        <div className="grid grid-cols-1 md:grid-cols-2 gap-6">
          {/* AI Settings */}
          <div className="bg-white rounded-2xl border border-slate-100 p-6 md:col-span-2">
            <div className="flex items-center gap-3 mb-4">
              <div className="w-10 h-10 bg-gradient-to-r from-blue-500 to-purple-600 rounded-xl flex items-center justify-center">
                <Bot className="w-5 h-5 text-white" />
              </div>
              <div>
                <h3 className="font-semibold text-slate-900">AI 智能体设置</h3>
                <p className="text-sm text-slate-500">配置大模型 API</p>
              </div>
            </div>
            <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
              <div>
                <label className="block text-sm font-medium text-slate-700 mb-1">
                  OpenAI API Key
                </label>
                <div className="relative">
                  <input
                    type={showApiKey ? 'text' : 'password'}
                    value={settings['OPENAI_API_KEY'] || ''}
                    onChange={(e) => updateSetting('OPENAI_API_KEY', e.target.value)}
                    placeholder="sk-xxxxxxxxxxxx"
                    className="w-full px-3 py-2 pr-10 border border-slate-200 rounded-lg text-sm"
                  />
                  <button
                    type="button"
                    onClick={() => setShowApiKey(!showApiKey)}
                    className="absolute right-2 top-1/2 -translate-y-1/2 p-1 text-slate-400 hover:text-slate-600"
                  >
                    {showApiKey ? <EyeOff className="w-4 h-4" /> : <Eye className="w-4 h-4" />}
                  </button>
                </div>
                <p className="text-xs text-slate-500 mt-1">
                  用于 AI 智能推荐和工具对比功能
                </p>
              </div>
              <div>
                <label className="block text-sm font-medium text-slate-700 mb-1">
                  API Base URL (可选)
                </label>
                <input
                  type="text"
                  value={settings['OPENAI_API_BASE'] || ''}
                  onChange={(e) => updateSetting('OPENAI_API_BASE', e.target.value)}
                  placeholder="https://api.openai.com/v1"
                  className="w-full px-3 py-2 border border-slate-200 rounded-lg text-sm"
                />
                <p className="text-xs text-slate-500 mt-1">
                  支持 DeepSeek 等第三方 API
                </p>
              </div>
            </div>
          </div>

          {/* AI 模型设置 */}
          <div className="bg-white rounded-2xl border border-slate-100 p-6 md:col-span-2">
            <div className="flex items-center gap-3 mb-4">
              <div className="w-10 h-10 bg-gradient-to-r from-emerald-500 to-teal-600 rounded-xl flex items-center justify-center">
                <Bot className="w-5 h-5 text-white" />
              </div>
              <div>
                <h3 className="font-semibold text-slate-900">AI 模型设置</h3>
                <p className="text-sm text-slate-500">配置大模型提供商</p>
              </div>
            </div>
            <div className="grid gap-4">
              {/* Provider 选择 */}
              <div>
                <label className="block text-sm font-medium text-slate-700 mb-1">
                  AI 提供商
                </label>
                <select
                  value={settings['LLM_PROVIDER'] || 'deepseek'}
                  onChange={(e) => updateSetting('LLM_PROVIDER', e.target.value)}
                  className="w-full px-3 py-2 border border-slate-200 rounded-lg text-sm"
                >
                  <option value="deepseek">DeepSeek</option>
                  <option value="openai">OpenAI</option>
                  <option value="zhipu">智谱 (GLM)</option>
                </select>
              </div>

              {/* API Key */}
              <div>
                <label className="block text-sm font-medium text-slate-700 mb-1">
                  API Key
                </label>
                <div className="relative">
                  <input
                    type={showApiKey ? 'text' : 'password'}
                    value={settings['LLM_API_KEY'] || ''}
                    onChange={(e) => updateSetting('LLM_API_KEY', e.target.value)}
                    placeholder="输入 API Key"
                    className="w-full px-3 py-2 pr-10 border border-slate-200 rounded-lg text-sm"
                  />
                  <button
                    type="button"
                    onClick={() => setShowApiKey(!showApiKey)}
                    className="absolute right-2 top-1/2 -translate-y-1/2 p-1 text-slate-400 hover:text-slate-600"
                  >
                    {showApiKey ? <EyeOff className="w-4 h-4" /> : <Eye className="w-4 h-4" />}
                  </button>
                </div>
              </div>

              {/* Model */}
              <div>
                <label className="block text-sm font-medium text-slate-700 mb-1">
                  模型名称
                </label>
                <input
                  type="text"
                  value={settings['LLM_MODEL'] || ''}
                  onChange={(e) => updateSetting('LLM_MODEL', e.target.value)}
                  placeholder="如: deepseek-chat, gpt-4, glm-4"
                  className="w-full px-3 py-2 border border-slate-200 rounded-lg text-sm"
                />
                <p className="text-xs text-slate-500 mt-1">
                  DeepSeek: deepseek-chat / OpenAI: gpt-4 / 智谱: glm-4
                </p>
              </div>

              {/* API Base (optional) */}
              <div>
                <label className="block text-sm font-medium text-slate-700 mb-1">
                  API 地址 (可选)
                </label>
                <input
                  type="text"
                  value={settings['LLM_API_BASE'] || ''}
                  onChange={(e) => updateSetting('LLM_API_BASE', e.target.value)}
                  placeholder="如: https://api.deepseek.com/v1"
                  className="w-full px-3 py-2 border border-slate-200 rounded-lg text-sm"
                />
              </div>
            </div>
          </div>

          {/* Site Settings */}
          <div className="bg-white rounded-2xl border border-slate-100 p-6">
            <div className="flex items-center gap-3 mb-4">
              <div className="w-10 h-10 bg-blue-100 rounded-xl flex items-center justify-center">
                <Globe className="w-5 h-5 text-blue-600" />
              </div>
              <div>
                <h3 className="font-semibold text-slate-900">站点设置</h3>
                <p className="text-sm text-slate-500">网站基本信息</p>
              </div>
            </div>
            <div className="space-y-4">
              <div>
                <label className="block text-sm font-medium text-slate-700 mb-1">网站名称</label>
                <input
                  type="text"
                  value={settings['SITE_NAME'] || '科研工具平台'}
                  onChange={(e) => updateSetting('SITE_NAME', e.target.value)}
                  className="w-full px-3 py-2 border border-slate-200 rounded-lg text-sm"
                />
              </div>
              <div>
                <label className="block text-sm font-medium text-slate-700 mb-1">网站描述</label>
                <textarea
                  value={settings['SITE_DESCRIPTION'] || '计算机科学与技术科研工具分发与评价平台'}
                  onChange={(e) => updateSetting('SITE_DESCRIPTION', e.target.value)}
                  rows={3}
                  className="w-full px-3 py-2 border border-slate-200 rounded-lg text-sm"
                />
              </div>
            </div>
          </div>

          {/* GitHub Settings */}
          <div className="bg-white rounded-2xl border border-slate-100 p-6">
            <div className="flex items-center gap-3 mb-4">
              <div className="w-10 h-10 bg-slate-100 rounded-xl flex items-center justify-center">
                <Github className="w-5 h-5 text-slate-700" />
              </div>
              <div>
                <h3 className="font-semibold text-slate-900">GitHub 同步</h3>
                <p className="text-sm text-slate-500">自动同步工具信息</p>
              </div>
            </div>
            <div className="space-y-4">
              <div>
                <label className="block text-sm font-medium text-slate-700 mb-1">同步间隔</label>
                <select
                  value={settings['GITHUB_SYNC_INTERVAL'] || 'daily'}
                  onChange={(e) => updateSetting('GITHUB_SYNC_INTERVAL', e.target.value)}
                  className="w-full px-3 py-2 border border-slate-200 rounded-lg text-sm"
                >
                  <option value="daily">每日一次</option>
                  <option value="weekly">每周一次</option>
                  <option value="manual">手动同步</option>
                </select>
              </div>
              <div>
                <label className="block text-sm font-medium text-slate-700 mb-1">GitHub Token</label>
                <div className="relative">
                  <input
                    type={showApiKey ? 'text' : 'password'}
                    value={settings['GITHUB_TOKEN'] || ''}
                    onChange={(e) => updateSetting('GITHUB_TOKEN', e.target.value)}
                    placeholder="ghp_xxxxxxxxxxxx"
                    className="w-full px-3 py-2 pr-10 border border-slate-200 rounded-lg text-sm"
                  />
                  <button
                    type="button"
                    onClick={() => setShowApiKey(!showApiKey)}
                    className="absolute right-2 top-1/2 -translate-y-1/2 p-1 text-slate-400 hover:text-slate-600"
                  >
                    {showApiKey ? <EyeOff className="w-4 h-4" /> : <Eye className="w-4 h-4" />}
                  </button>
                </div>
                <p className="text-xs text-slate-500 mt-1">
                  用于增加 GitHub API 请求限制
                </p>
              </div>
            </div>
          </div>

          {/* Notification Settings */}
          <div className="bg-white rounded-2xl border border-slate-100 p-6">
            <div className="flex items-center gap-3 mb-4">
              <div className="w-10 h-10 bg-purple-100 rounded-xl flex items-center justify-center">
                <Bell className="w-5 h-5 text-purple-600" />
              </div>
              <div>
                <h3 className="font-semibold text-slate-900">通知设置</h3>
                <p className="text-sm text-slate-500">邮件和推送通知</p>
              </div>
            </div>
            <div className="space-y-3">
              <label className="flex items-center justify-between">
                <span className="text-sm text-slate-700">新工具审核通知</span>
                <input
                  type="checkbox"
                  checked={settings['NOTIFY_NEW_TOOL'] === 'true'}
                  onChange={(e) => updateSetting('NOTIFY_NEW_TOOL', e.target.checked ? 'true' : 'false')}
                  className="w-4 h-4"
                />
              </label>
              <label className="flex items-center justify-between">
                <span className="text-sm text-slate-700">评论审核通知</span>
                <input
                  type="checkbox"
                  checked={settings['NOTIFY_COMMENT'] === 'true'}
                  onChange={(e) => updateSetting('NOTIFY_COMMENT', e.target.checked ? 'true' : 'false')}
                  className="w-4 h-4"
                />
              </label>
              <label className="flex items-center justify-between">
                <span className="text-sm text-slate-700">GitHub 版本更新通知</span>
                <input
                  type="checkbox"
                  checked={settings['NOTIFY_GITHUB_UPDATE'] === 'true'}
                  onChange={(e) => updateSetting('NOTIFY_GITHUB_UPDATE', e.target.checked ? 'true' : 'false')}
                  className="w-4 h-4"
                />
              </label>
            </div>
          </div>

          {/* Security Settings */}
          <div className="bg-white rounded-2xl border border-slate-100 p-6">
            <div className="flex items-center gap-3 mb-4">
              <div className="w-10 h-10 bg-red-100 rounded-xl flex items-center justify-center">
                <Lock className="w-5 h-5 text-red-600" />
              </div>
              <div>
                <h3 className="font-semibold text-slate-900">安全设置</h3>
                <p className="text-sm text-slate-500">密码和权限</p>
              </div>
            </div>
            <div className="space-y-4">
              <div>
                <label className="block text-sm font-medium text-slate-700 mb-1">JWT Secret</label>
                <input
                  type="password"
                  value={settings['JWT_SECRET'] || ''}
                  onChange={(e) => updateSetting('JWT_SECRET', e.target.value)}
                  placeholder="********"
                  className="w-full px-3 py-2 border border-slate-200 rounded-lg text-sm"
                />
                <p className="text-xs text-slate-500 mt-1">
                  用于签发 JWT Token，建议定期更换
                </p>
              </div>
            </div>
          </div>
        </div>
      </main>

      <Footer />
    </div>
  );
}
