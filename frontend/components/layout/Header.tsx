'use client';

import Link from 'next/link';
import { usePathname } from 'next/navigation';
import { User, Menu, X, Heart, Github } from 'lucide-react';
import { useState } from 'react';
import { Button } from '@/components/ui/Button';
import { useAuthStore, useUIStore } from '@/lib/store';
import { cn } from '@/lib/utils';

const navItems = [
  { key: 'home', href: '/' },
  { key: 'tools', href: '/tools' },
  { key: 'categories', href: '/categories' },
  { key: 'chat', href: '/chat' },
  { key: 'history', href: '/history' },
  { key: 'submit', href: '/submit' },
];

export function Header() {
  const [mobileMenuOpen, setMobileMenuOpen] = useState(false);
  const pathname = usePathname();
  const { user, isAdmin } = useAuthStore();
  const { locale, setLocale } = useUIStore();

  const toggleLocale = () => {
    setLocale(locale === 'en' ? 'zh' : 'en');
  };

  const navLabels: Record<string, Record<string, string>> = {
    home: { zh: '首页', en: 'Home' },
    tools: { zh: '工具', en: 'Tools' },
    categories: { zh: '分类', en: 'Categories' },
    chat: { zh: 'AI 助手', en: 'AI Chat' },
    history: { zh: '浏览历史', en: 'History' },
    submit: { zh: '提交工具', en: 'Submit Tool' },
    login: { zh: '登录', en: 'Login' },
    register: { zh: '注册', en: 'Register' },
    admin: { zh: '管理', en: 'Admin' },
    search: { zh: '搜索...', en: 'Search...' },
  };

  const getNavLabel = (key: string) => navLabels[key]?.[locale] || key;

  return (
    <header className="sticky top-0 z-50 w-full border-b border-slate-100 bg-white/80 backdrop-blur-md">
      <div className="mx-auto flex h-16 max-w-7xl items-center justify-between px-4 sm:px-6 lg:px-8">
        <div className="flex items-center gap-8">
          {/* Logo */}
          <Link href="/" className="flex items-center gap-2">
            <div className="flex h-8 w-8 items-center justify-center rounded-lg bg-slate-900">
              <span className="text-lg font-bold text-white">T</span>
            </div>
            <span className="text-xl font-bold tracking-tight shrink-0">科研工具</span>
          </Link>

          {/* Desktop Navigation */}
          <nav className="hidden lg:flex items-center gap-6">
            {navItems.map((item) => (
              <Link
                key={item.key}
                href={item.href}
                className={cn(
                  'text-sm font-medium transition-colors hover:text-slate-900',
                  pathname === item.href ? 'text-slate-900' : 'text-slate-500'
                )}
              >
                {getNavLabel(item.key)}
              </Link>
            ))}
          </nav>
        </div>

        {/* Right Side */}
        <div className="flex items-center gap-3">
          {/* Language Toggle */}
          <Button variant="ghost" size="sm" onClick={toggleLocale}>
            {locale === 'en' ? '中' : 'EN'}
          </Button>

          {/* GitHub Link */}
          <a
            href="https://github.com"
            target="_blank"
            rel="noopener noreferrer"
            className="hidden sm:flex"
          >
            <Button variant="ghost" size="sm">
              <Github className="h-4 w-4" />
            </Button>
          </a>

          {/* Favorites */}
          <Link href="/favorites">
            <Button variant="ghost" size="sm">
              <Heart className="h-4 w-4" />
            </Button>
          </Link>

          {/* User Menu */}
          {user ? (
            <div className="flex items-center gap-2">
              {isAdmin() && (
                <Link href="/admin">
                  <Button variant="ghost" size="sm">
                    {getNavLabel('admin')}
                  </Button>
                </Link>
              )}
              <Link href="/profile">
                <Button variant="secondary" size="sm">
                  <User className="h-4 w-4 mr-1" />
                  {user.username}
                </Button>
              </Link>
            </div>
          ) : (
            <div className="hidden sm:flex items-center gap-2">
              <Link href="/login">
                <Button variant="ghost" size="sm">
                  {getNavLabel('login')}
                </Button>
              </Link>
              <Link href="/register">
                <Button variant="default" size="sm">
                  {getNavLabel('register')}
                </Button>
              </Link>
            </div>
          )}

          {/* Mobile Menu Toggle */}
          <Button
            variant="ghost"
            size="sm"
            className="md:hidden"
            onClick={() => setMobileMenuOpen(!mobileMenuOpen)}
          >
            {mobileMenuOpen ? <X className="h-5 w-5" /> : <Menu className="h-5 w-5" />}
          </Button>
        </div>
      </div>

      {/* Mobile Menu */}
      {mobileMenuOpen && (
        <div className="md:hidden border-t border-slate-100 bg-white">
          <div className="px-4 py-4 space-y-4">
            {/* Mobile Nav */}
            <nav className="flex flex-col gap-2">
              {navItems.map((item) => (
                <Link
                  key={item.key}
                  href={item.href}
                  className={cn(
                    'px-3 py-2 text-sm font-medium rounded-lg transition-colors',
                    pathname === item.href
                      ? 'bg-slate-100 text-slate-900'
                      : 'text-slate-500 hover:bg-slate-50'
                  )}
                  onClick={() => setMobileMenuOpen(false)}
                >
                  {getNavLabel(item.key)}
                </Link>
              ))}
            </nav>
          </div>
        </div>
      )}
    </header>
  );
}
