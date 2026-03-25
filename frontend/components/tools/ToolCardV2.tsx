'use client';

import Link from 'next/link';
import { Star, Github } from 'lucide-react';
import { Badge } from '@/components/ui/Badge';
import { cn } from '@/lib/utils';
import type { Tool } from '@/types';

interface ToolCardV2Props {
  tool: Tool;
}

// Parse tags from JSON string
function parseTags(tags: string | undefined | null): string[] {
  if (!tags) return [];
  try {
    const parsed = JSON.parse(tags);
    return Array.isArray(parsed) ? parsed : [];
  } catch {
    return [];
  }
}

// Category icon mapping
const categoryIcons: Record<string, string> = {
  os: 'Server',
  distributed: 'Network',
  algorithms: 'Cpu',
  ai: 'Bot',
  security: 'Shield',
  network: 'Globe',
  database: 'Database',
  compiler: 'Terminal',
  tools: 'Wrench',
};

const categoryColors: Record<string, string> = {
  os: 'from-blue-500 to-cyan-400',
  distributed: 'from-purple-500 to-pink-400',
  algorithms: 'from-green-500 to-emerald-400',
  ai: 'from-orange-500 to-red-400',
  security: 'from-red-500 to-rose-400',
  network: 'from-indigo-500 to-blue-400',
  database: 'from-teal-500 to-cyan-400',
  compiler: 'from-slate-500 to zinc-400',
  tools: 'from-amber-500 to-yellow-400',
};

export function ToolCardV2({ tool }: ToolCardV2Props) {
  const tagsStr = tool.tags || tool.tags_en || tool.tags_zh || '[]';
  const tags = parseTags(tagsStr);
  const slug = tool.categories?.[0]?.slug || 'tools';
  const colorClass = categoryColors[slug] || 'from-slate-500 to-slate-400';
  const iconName = categoryIcons[slug] || 'Wrench';

  // Dynamic icon component
  const IconComponent = getIcon(iconName);

  return (
    <Link href={`/tools/${tool.id}`} className="block">
      <div
        className={cn(
          'group relative bg-white rounded-2xl border border-slate-100',
          'transition-all duration-300 ease-out',
          'hover:-translate-y-1 hover:shadow-lg hover:shadow-slate-200/50'
        )}
      >
        {/* Content */}
        <div className="p-5">
          {/* Top Row: Icon + Stars */}
          <div className="flex items-start justify-between mb-4">
            {/* Icon */}
            <div
              className={cn(
                'w-12 h-12 rounded-xl bg-gradient-to-br flex items-center justify-center',
                colorClass
              )}
            >
              <IconComponent className="w-6 h-6 text-white" />
            </div>

            {/* GitHub Stars */}
            <div className="flex items-center gap-1 px-2 py-1 rounded-full bg-amber-50">
              <Star className="w-3.5 h-3.5 text-amber-500 fill-current" />
              <span className="text-xs font-medium text-amber-600">
                {formatStars(tool.github_stars || tool.stars || 0)}
              </span>
            </div>
          </div>

          {/* Title */}
          <h3 className="font-semibold text-lg text-slate-900 mb-1 truncate group-hover:text-blue-600 transition-colors">
            {tool.name || tool.name_en || tool.name_zh || 'Tool'}
          </h3>

          {/* Description */}
          <p className="text-sm text-slate-500 line-clamp-2 mb-4 min-h-[2.5rem]">
            {tool.description || tool.description_en || tool.description_zh || ''}
          </p>

          {/* Bottom: Tags + Version */}
          <div className="flex items-center justify-between">
            <div className="flex gap-1.5 overflow-hidden">
              {tags.slice(0, 2).map((tag) => (
                <span
                  key={tag}
                  className="px-2 py-0.5 text-xs bg-slate-100 text-slate-600 rounded-md truncate"
                >
                  {tag}
                </span>
              ))}
            </div>
            {(tool.current_version || tool.version) && (
              <Badge variant="outline" className="text-xs">
                v{tool.current_version || tool.version}
              </Badge>
            )}
          </div>
        </div>
      </div>
    </Link>
  );
}

function formatStars(num: number): string {
  if (num >= 1000) {
    return (num / 1000).toFixed(1) + 'k';
  }
  return num.toString();
}

// Simple icon mapper
function getIcon(name: string) {
  const icons: Record<string, any> = {
    Server: 'Server',
    Network: 'Network',
    Cpu: 'Cpu',
    Bot: 'Bot',
    Shield: 'Shield',
    Globe: 'Globe',
    Database: 'Database',
    Terminal: 'Terminal',
    Wrench: 'Wrench',
  };

  // Return a default icon component
  return ({ className }: { className?: string }) => (
    <svg
      xmlns="http://www.w3.org/2000/svg"
      className={className}
      viewBox="0 0 24 24"
      fill="none"
      stroke="currentColor"
      strokeWidth="2"
      strokeLinecap="round"
      strokeLinejoin="round"
    >
      <path d="M14.7 6.3a1 1 0 0 0 0 1.4l1.6 1.6a1 1 0 0 0 1.4 0l3.77-3.77a6 6 0 0 1-7.94 7.94l-6.91 6.91a2.12 2.12 0 0 1-3-3l6.91-6.91a6 6 0 0 1 7.94-7.94l-3.76 3.76z" />
    </svg>
  );
}
