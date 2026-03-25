'use client';

import { Header } from '@/components/layout/Header';
import { Footer } from '@/components/layout/Footer';
import { SearchModal } from '@/components/tools/SearchModal';
import { Shield } from 'lucide-react';

export default function PrivacyPage() {
  return (
    <div className="min-h-screen bg-slate-50">
      <Header />
      <div className="fixed top-3 right-32 z-50">
        <SearchModal />
      </div>

      <main className="flex-1">
        <div className="bg-white border-b border-slate-100">
          <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8 py-12">
            <div className="flex items-center gap-3">
              <Shield className="w-8 h-8 text-green-500" />
              <h1 className="text-3xl font-bold text-slate-900">隐私政策</h1>
            </div>
            <p className="text-slate-500 mt-2">最后更新：2024年1月1日</p>
          </div>
        </div>

        <div className="max-w-3xl mx-auto px-4 sm:px-6 lg:px-8 py-12">
          <div className="bg-white rounded-2xl border border-slate-100 p-8 space-y-6">
            <section>
              <h2 className="text-xl font-bold text-slate-900 mb-3">信息收集</h2>
              <p className="text-slate-600">
                我们收集您主动提供的个人信息，如邮箱地址、用户名等，用于账户管理和平台功能实现。
              </p>
            </section>

            <section>
              <h2 className="text-xl font-bold text-slate-900 mb-3">信息使用</h2>
              <p className="text-slate-600">
                您的信息仅用于：提供平台服务、改进用户体验、处理账户相关事务。我们不会将您的个人信息出售给第三方。
              </p>
            </section>

            <section>
              <h2 className="text-xl font-bold text-slate-900 mb-3">数据安全</h2>
              <p className="text-slate-600">
                我们采用行业标准的安全措施保护您的数据，包括加密存储、访问控制等。
              </p>
            </section>

            <section>
              <h2 className="text-xl font-bold text-slate-900 mb-3">Cookie 使用</h2>
              <p className="text-slate-600">
                我们使用 Cookie 来维护登录状态和记住您的偏好设置。您可以在浏览器中禁用 Cookie，但这可能影响部分功能。
              </p>
            </section>

            <section>
              <h2 className="text-xl font-bold text-slate-900 mb-3">联系我们</h2>
              <p className="text-slate-600">
                如对我们的隐私政策有任何疑问，请通过 contact@example.com 联系我们。
              </p>
            </section>
          </div>
        </div>
      </main>

      <Footer />
    </div>
  );
}
