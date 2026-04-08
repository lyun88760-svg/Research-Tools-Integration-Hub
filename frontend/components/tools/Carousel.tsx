'use client';

import { useState, useEffect } from 'react';
import { ChevronLeft, ChevronRight, Sparkles } from 'lucide-react';
import Image from 'next/image';
import { Button } from '@/components/ui/Button';
import type { Tool } from '@/types';
import Link from 'next/link';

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

interface CarouselProps {
  tools: Tool[];
}

export function Carousel({ tools }: CarouselProps) {
  const [current, setCurrent] = useState(0);

  const featuredTools = tools.filter((t) => t.status === 'approved').slice(0, 5);

  useEffect(() => {
    if (featuredTools.length <= 1) return;
    const timer = setInterval(() => {
      setCurrent((prev) => (prev + 1) % featuredTools.length);
    }, 5000);
    return () => clearInterval(timer);
  }, [featuredTools.length]);

  if (featuredTools.length === 0) return null;

  const prev = () => setCurrent((current - 1 + featuredTools.length) % featuredTools.length);
  const next = () => setCurrent((current + 1) % featuredTools.length);

  return (
    <div className="relative overflow-hidden rounded-2xl bg-slate-900">
      <div
        className="flex transition-transform duration-500 ease-out"
        style={{ transform: `translateX(-${current * 100}%)` }}
      >
        {featuredTools.map((tool) => (
          <div key={tool.id} className="w-full flex-shrink-0">
            <div className="relative h-[400px] flex items-center">
              {/* Background Gradient */}
              <div className="absolute inset-0 bg-gradient-to-r from-slate-900 via-slate-900/80 to-transparent z-10" />

              {/* Background Image */}
              {tool.screenshots?.[0] && (
                <Image
                  src={tool.screenshots[0]}
                  alt={tool.name || tool.name_en || 'Tool'}
                  fill
                  sizes="100vw"
                  className="absolute inset-0 object-cover"
                />
              )}

              {/* Content */}
              <div className="relative z-20 max-w-7xl mx-auto px-4 sm:px-6 lg:px-8 w-full">
                <div className="max-w-xl">
                  <div className="flex items-center gap-2 mb-3">
                    <span className="inline-flex items-center gap-1 px-3 py-1 rounded-full bg-amber-500/20 text-amber-400 text-sm">
                      <Sparkles className="w-3 h-3" />
                      精选
                    </span>
                    {(() => {
                      const tagsStr = tool.tags || tool.tags_en || tool.tags_zh || '[]';
                      const tags = typeof tagsStr === 'string' ? parseTags(tagsStr) : tagsStr;
                      return tags.slice(0, 2).map((tag: string) => (
                        <span
                          key={tag}
                          className="px-2 py-1 rounded-full bg-slate-800 text-slate-300 text-xs"
                        >
                          {tag}
                        </span>
                      ));
                    })()}
                  </div>

                  <h2 className="text-3xl md:text-4xl font-bold text-white mb-3">{tool.name || tool.name_en || tool.name_zh || 'Tool'}</h2>

                  <p className="text-lg text-slate-300 mb-6 line-clamp-2">
                    {tool.description || tool.description_en || tool.description_zh || ''}
                  </p>

                  <div className="flex items-center gap-4 mb-6">
                    <span className="text-amber-400 font-semibold">⭐ {tool.github_stars || tool.stars || 0}</span>
                    <span className="text-slate-400">v{tool.current_version || tool.version || 'latest'}</span>
                    <span className="text-slate-400">{tool.view_count || 0} 次浏览</span>
                  </div>

                  <Link href={`/tools/${tool.id}`}>
                    <Button size="lg">查看详情</Button>
                  </Link>
                </div>
              </div>
            </div>
          </div>
        ))}
      </div>

      {/* Navigation Buttons */}
      {featuredTools.length > 1 && (
        <>
          <button
            onClick={prev}
            className="absolute left-4 top-1/2 -translate-y-1/2 z-30 w-10 h-10 rounded-full bg-white/10 backdrop-blur-sm flex items-center justify-center text-white hover:bg-white/20 transition-colors"
          >
            <ChevronLeft className="w-5 h-5" />
          </button>
          <button
            onClick={next}
            className="absolute right-4 top-1/2 -translate-y-1/2 z-30 w-10 h-10 rounded-full bg-white/10 backdrop-blur-sm flex items-center justify-center text-white hover:bg-white/20 transition-colors"
          >
            <ChevronRight className="w-5 h-5" />
          </button>

          {/* Dots */}
          <div className="absolute bottom-4 left-1/2 -translate-x-1/2 z-30 flex gap-2">
            {featuredTools.map((_, index) => (
              <button
                key={index}
                onClick={() => setCurrent(index)}
                className={`w-2 h-2 rounded-full transition-colors ${
                  index === current ? 'bg-white' : 'bg-white/40'
                }`}
              />
            ))}
          </div>
        </>
      )}
    </div>
  );
}
