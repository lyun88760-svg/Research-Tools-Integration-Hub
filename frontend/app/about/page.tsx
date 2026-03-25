'use client';

import { Header } from '@/components/layout/Header';
import { Footer } from '@/components/layout/Footer';
import { SearchModal } from '@/components/tools/SearchModal';
import { Github, Users, BookOpen, Award } from 'lucide-react';

export default function AboutPage() {
  return (
    <div className="min-h-screen bg-slate-50">
      <Header />
      <div className="fixed top-3 right-32 z-50">
        <SearchModal />
      </div>

      <main className="flex-1">
        <div className="bg-white border-b border-slate-100">
          <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8 py-12">
            <h1 className="text-3xl font-bold text-slate-900 mb-2">关于我们</h1>
            <p className="text-slate-500">科研工具平台 - 发现优质科研工具</p>
          </div>
        </div>

        <div className="max-w-4xl mx-auto px-4 sm:px-6 lg:px-8 py-12">
          <div className="bg-white rounded-2xl border border-slate-100 p-8 mb-8">
            <h2 className="text-xl font-bold text-slate-900 mb-4">平台介绍</h2>
            <p className="text-slate-600 mb-4">
              科研工具平台是一个专注于计算机科学与技术领域的科研工具分发与评价平台。
              我们致力于帮助研究人员和学生发现优质的科研工具，提升科研效率。
            </p>
            <p className="text-slate-600">
              平台提供丰富的工具分类、智能搜索、用户评价等功能，帮助用户找到最适合自己需求的工具。
            </p>
          </div>

          <div className="grid grid-cols-1 md:grid-cols-3 gap-6 mb-8">
            <div className="bg-white rounded-2xl border border-slate-100 p-6 text-center">
              <Users className="w-12 h-12 text-blue-500 mx-auto mb-4" />
              <h3 className="font-bold text-slate-900 mb-2">开放共享</h3>
              <p className="text-sm text-slate-500">汇聚优质开源科研工具</p>
            </div>
            <div className="bg-white rounded-2xl border border-slate-100 p-6 text-center">
              <BookOpen className="w-12 h-12 text-green-500 mx-auto mb-4" />
              <h3 className="font-bold text-slate-900 mb-2">知识积累</h3>
              <p className="text-sm text-slate-500">详细的工具使用教程</p>
            </div>
            <div className="bg-white rounded-2xl border border-slate-100 p-6 text-center">
              <Award className="w-12 h-12 text-yellow-500 mx-auto mb-4" />
              <h3 className="font-bold text-slate-900 mb-2">客观评价</h3>
              <p className="text-sm text-slate-500">用户真实评分与评论</p>
            </div>
          </div>

          <div className="bg-white rounded-2xl border border-slate-100 p-8">
            <h2 className="text-xl font-bold text-slate-900 mb-4">联系我们</h2>
            <p className="text-slate-600 mb-4">
              如有问题或建议，欢迎通过以下方式联系我们：
            </p>
            <div className="flex items-center gap-2 text-slate-600">
              <Github className="w-5 h-5" />
              <span>GitHub: github.com/your-org</span>
            </div>
          </div>
        </div>
      </main>

      <Footer />
    </div>
  );
}
