'use client';

import Link from 'next/link';
import Image from 'next/image';
import { Star, GitFork, Eye, Heart, Share2 } from 'lucide-react';
import { Card, CardContent } from '@/components/ui/Card';
import { Badge } from '@/components/ui/Badge';
import { StarRating } from '@/components/ui/StarRating';
import { useFavoritesStore } from '@/lib/store';
import { formatNumber } from '@/lib/utils';
import type { Tool } from '@/types';

interface ToolCardProps {
  tool: Tool;
}

export function ToolCard({ tool }: ToolCardProps) {
  const { ids, toggle } = useFavoritesStore();
  const isFavorite = ids.includes(tool.id);

  const handleFavorite = (e: React.MouseEvent) => {
    e.preventDefault();
    e.stopPropagation();
    toggle(tool.id);
  };

  const handleShare = async (e: React.MouseEvent) => {
    e.preventDefault();
    e.stopPropagation();
    const url = `${window.location.origin}/tools/${tool.id}`;
    const title = tool.name || tool.name_en || tool.name_zh || 'Tool';
    const desc = tool.description || tool.description_en || tool.description_zh || '';
    if (navigator.share) {
      await navigator.share({
        title,
        text: desc,
        url,
      });
    } else {
      await navigator.clipboard.writeText(url);
    }
  };

  return (
    <Link href={`/tools/${tool.id}`}>
      <Card className="group cursor-pointer h-full flex flex-col">
        {/* Logo */}
        <div className="relative h-40 bg-slate-50 rounded-t-xl overflow-hidden">
          {tool.logo_url ? (
            <Image
              src={tool.logo_url}
              alt={tool.name || tool.name_en || 'Tool'}
              width={320}
              height={160}
              className="w-full h-full object-contain p-4"
            />
          ) : (
            <div className="w-full h-full flex items-center justify-center">
              <div className="w-20 h-20 rounded-2xl bg-gradient-to-br from-slate-200 to-slate-300 flex items-center justify-center">
                <span className="text-3xl font-bold text-slate-400">
                  {((tool.name || tool.name_en || tool.name_zh || 'T') as string).charAt(0).toUpperCase()}
                </span>
              </div>
            </div>
          )}

          {/* Overlay Actions */}
          <div className="absolute top-2 right-2 flex gap-1 opacity-0 group-hover:opacity-100 transition-opacity">
            <button
              onClick={handleFavorite}
              className={`p-2 rounded-lg backdrop-blur-sm transition-colors ${
                isFavorite
                  ? 'bg-red-500 text-white'
                  : 'bg-white/80 text-slate-600 hover:bg-white'
              }`}
            >
              <Heart className={`w-4 h-4 ${isFavorite ? 'fill-current' : ''}`} />
            </button>
            <button
              onClick={handleShare}
              className="p-2 rounded-lg bg-white/80 backdrop-blur-sm text-slate-600 hover:bg-white transition-colors"
            >
              <Share2 className="w-4 h-4" />
            </button>
          </div>

          {/* Version Badge */}
          {(tool.current_version || tool.version) && (
            <div className="absolute bottom-2 left-2">
              <Badge variant="secondary">v{tool.current_version || tool.version}</Badge>
            </div>
          )}
        </div>

        {/* Content */}
        <CardContent className="flex-1 p-4 flex flex-col">
          <h3 className="font-semibold text-lg text-slate-900 group-hover:text-blue-600 transition-colors line-clamp-1">
            {tool.name || tool.name_en || tool.name_zh || 'Tool'}
          </h3>

          <p className="mt-1 text-sm text-slate-500 line-clamp-2 flex-1">
            {tool.description || tool.description_en || tool.description_zh || ''}
          </p>

          {/* Tags */}
          {(() => {
            const tags = typeof tool.tags === 'string' ? JSON.parse(tool.tags) : tool.tags;
            return tags && tags.length > 0 && (
              <div className="mt-3 flex flex-wrap gap-1">
                {(tags as string[]).slice(0, 3).map((tag) => (
                  <Badge key={tag} variant="outline" className="text-xs">
                    {tag}
                  </Badge>
                ))}
              </div>
            );
          })()}

          {/* Stats */}
          <div className="mt-4 flex items-center justify-between text-sm">
            <div className="flex items-center gap-3">
              <span className="flex items-center gap-1 text-amber-500">
                <Star className="w-4 h-4 fill-current" />
                {formatNumber(tool.github_stars || 0)}
              </span>
              <span className="flex items-center gap-1 text-slate-400">
                <GitFork className="w-4 h-4" />
                {formatNumber(tool.github_forks || 0)}
              </span>
            </div>
            <span className="flex items-center gap-1 text-slate-400">
              <Eye className="w-4 h-4" />
              {formatNumber(tool.view_count || 0)}
            </span>
          </div>

          {/* Rating */}
          {(tool.rating_avg || 0) > 0 && (
            <div className="mt-3 pt-3 border-t border-slate-100">
              <StarRating rating={tool.rating_avg || 0} size="sm" />
            </div>
          )}
        </CardContent>
      </Card>
    </Link>
  );
}
