'use client';

import Link from 'next/link';
import { ArrowRight, Server, Cpu, Network, Database, Shield, Terminal, Code2, Languages, Wrench, Brain, Globe } from 'lucide-react';
import { Card, CardContent } from '@/components/ui/Card';
import type { Category } from '@/types';

const categoryIcons: Record<string, React.ElementType> = {
  systems: Server,
  os: Server,
  distributed: Network,
  algorithms: Cpu,
  ai: Brain,
  security: Shield,
  networking: Globe,
  network: Globe,
  databases: Database,
  database: Database,
  languages: Languages,
  compiler: Terminal,
  tools: Wrench,
};

const categoryColors: Record<string, string> = {
  systems: 'from-blue-500 to-cyan-500',
  os: 'from-blue-500 to-cyan-500',
  distributed: 'from-purple-500 to-pink-500',
  algorithms: 'from-green-500 to-emerald-500',
  ai: 'from-orange-500 to-red-500',
  security: 'from-red-500 to-rose-500',
  networking: 'from-indigo-500 to-blue-500',
  network: 'from-indigo-500 to-blue-500',
  databases: 'from-teal-500 to-cyan-500',
  database: 'from-teal-500 to-cyan-500',
  languages: 'from-pink-500 to-rose-500',
  compiler: 'from-slate-500 to-zinc-500',
  tools: 'from-amber-500 to-yellow-500',
};

interface CategoryCardProps {
  category: Category;
  toolCount?: number;
}

export function CategoryCard({ category, toolCount }: CategoryCardProps) {
  const Icon = categoryIcons[category.slug] || Code2;
  const colorClass = categoryColors[category.slug] || 'from-slate-500 to-slate-600';
  const count = toolCount ?? (category as Category & { tool_count?: number }).tool_count ?? 0;

  return (
    <Link href={`/categories/${category.slug}`}>
      <Card className="group cursor-pointer h-full">
        <CardContent className="p-6">
          <div className="flex items-start justify-between">
            <div
              className={`w-12 h-12 rounded-xl bg-gradient-to-br ${colorClass} flex items-center justify-center`}
            >
              <Icon className="w-6 h-6 text-white" />
            </div>
            <ArrowRight className="w-5 h-5 text-slate-300 group-hover:text-slate-600 group-hover:translate-x-1 transition-all" />
          </div>

          <h3 className="mt-4 text-lg font-semibold text-slate-900 group-hover:text-slate-700">
            {category.name_zh}
          </h3>

          <p className="mt-2 text-sm text-slate-500 line-clamp-2">
            {category.name_en}
          </p>

          <div className="mt-4 flex items-center text-sm text-slate-400">
            <span>{count} 个工具</span>
          </div>
        </CardContent>
      </Card>
    </Link>
  );
}

// Default categories for demo
export const defaultCategories: Category[] = [
  { id: 1, name_en: 'Operating Systems', name_zh: '操作系统', slug: 'os' },
  { id: 2, name_en: 'Distributed Systems', name_zh: '分布式系统', slug: 'distributed' },
  { id: 3, name_en: 'Algorithms', name_zh: '算法', slug: 'algorithms' },
  { id: 4, name_en: 'Artificial Intelligence', name_zh: '人工智能', slug: 'ai' },
  { id: 5, name_en: 'Security', name_zh: '安全', slug: 'security' },
  { id: 6, name_en: 'Computer Networks', name_zh: '计算机网络', slug: 'network' },
  { id: 7, name_en: 'Databases', name_zh: '数据库', slug: 'database' },
  { id: 8, name_en: 'Compilers', name_zh: '编译器', slug: 'compiler' },
];
