'use client';

import Link from 'next/link';
import { Github, Mail } from 'lucide-react';

export function Footer() {
  return (
    <footer className="border-t border-slate-100 bg-white">
      <div className="mx-auto max-w-7xl px-4 py-12 sm:px-6 lg:px-8">
        <div className="grid grid-cols-1 md:grid-cols-4 gap-8">
          {/* Brand */}
          <div className="col-span-1 md:col-span-2">
            <div className="flex items-center gap-2">
              <div className="flex h-8 w-8 items-center justify-center rounded-lg bg-slate-900">
                <span className="text-lg font-bold text-white">T</span>
              </div>
              <span className="text-xl font-bold tracking-tight">科研工具</span>
            </div>
            <p className="mt-4 text-sm text-slate-500 max-w-md">
              计算机科学与技术科研工具分发与评价平台。发现优质科研工具，提升科研效率。
            </p>
            <div className="mt-4 flex gap-4">
              <a
                href="https://github.com"
                target="_blank"
                rel="noopener noreferrer"
                className="text-slate-400 hover:text-slate-600"
              >
                <Github className="h-5 w-5" />
              </a>
              <a href="mailto:contact@example.com" className="text-slate-400 hover:text-slate-600">
                <Mail className="h-5 w-5" />
              </a>
            </div>
          </div>

          {/* Links */}
          <div>
            <h3 className="text-sm font-semibold text-slate-900">导航</h3>
            <ul className="mt-4 space-y-2">
              <li>
                <Link href="/tools" className="text-sm text-slate-500 hover:text-slate-900">
                  全部工具
                </Link>
              </li>
              <li>
                <Link href="/categories" className="text-sm text-slate-500 hover:text-slate-900">
                  分类浏览
                </Link>
              </li>
              <li>
                <Link href="/hot" className="text-sm text-slate-500 hover:text-slate-900">
                  热门榜单
                </Link>
              </li>
            </ul>
          </div>

          <div>
            <h3 className="text-sm font-semibold text-slate-900">其他</h3>
            <ul className="mt-4 space-y-2">
              <li>
                <Link href="/about" className="text-sm text-slate-500 hover:text-slate-900">
                  关于我们
                </Link>
              </li>
              <li>
                <Link href="/contact" className="text-sm text-slate-500 hover:text-slate-900">
                  联系我们
                </Link>
              </li>
              <li>
                <Link href="/privacy" className="text-sm text-slate-500 hover:text-slate-900">
                  隐私政策
                </Link>
              </li>
            </ul>
          </div>
        </div>

        <div className="mt-12 border-t border-slate-100 pt-8">
          <p className="text-center text-sm text-slate-400">
            © {new Date().getFullYear()} 科研工具平台. All rights reserved.
          </p>
        </div>
      </div>
    </footer>
  );
}
