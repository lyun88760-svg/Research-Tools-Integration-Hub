'use client';

import { useState, useEffect, useCallback, useRef, useMemo } from 'react';
import { useRouter } from 'next/navigation';
import { Search, X, Clock, Filter, ChevronDown, Star, Loader2, Sparkles, ArrowRight, History, Tag, Zap } from 'lucide-react';
import { Input } from '@/components/ui/Input';
import { categoriesApi } from '@/lib/api';
import type { Tool, Category } from '@/types';
import Link from 'next/link';
import { cn } from '@/lib/utils';

const SEARCH_HISTORY_KEY = 'tool_search_history';
const MAX_HISTORY = 10;
const MAX_SUGGESTIONS = 8;

interface HighlightedTextProps {
  text: string;
  highlight: string;
}

function HighlightedText({ text, highlight }: HighlightedTextProps) {
  if (!highlight || !text) return <>{text}</>;
  const regex = new RegExp(`(${highlight.replace(/[.*+?^${}()|[\]\\]/g, '\\$&')})`, 'gi');
  const parts = text.split(regex);
  return (
    <>
      {parts.map((part, i) =>
        regex.test(part) ? (
          <mark key={i} className="bg-yellow-200 text-yellow-900 rounded px-0.5">{part}</mark>
        ) : (
          part
        )
      )}
    </>
  );
}

function parseTags(tagsStr: string | undefined): string[] {
  if (!tagsStr) return [];
  try {
    const parsed = JSON.parse(tagsStr);
    return Array.isArray(parsed) ? parsed : [];
  } catch {
    return [];
  }
}

export function AdvancedSearch() {
  const router = useRouter();
  const [isOpen, setIsOpen] = useState(false);
  const [query, setQuery] = useState('');
  const [results, setResults] = useState<Tool[]>([]);
  const [suggestions, setSuggestions] = useState<string[]>([]);
  const [categories, setCategories] = useState<Category[]>([]);
  const [history, setHistory] = useState<string[]>([]);
  const [selectedIndex, setSelectedIndex] = useState(-1);
  const [isLoading, setIsLoading] = useState(false);
  const [showSuggestions, setShowSuggestions] = useState(false);
  const [highlightMap, setHighlightMap] = useState<Record<number, { name?: string; description?: string }>>({});

  // Filters
  const [selectedCategory, setSelectedCategory] = useState<number | null>(null);
  const [selectedTags, setSelectedTags] = useState<string[]>([]);
  const [selectedLanguage, setSelectedLanguage] = useState<string>('');
  const [sortBy, setSortBy] = useState<string>('relevance');
  const [showFilters, setShowFilters] = useState(false);

  const inputRef = useRef<HTMLInputElement>(null);
  const dropdownRef = useRef<HTMLDivElement>(null);

  // Load search history from localStorage
  useEffect(() => {
    try {
      const saved = localStorage.getItem(SEARCH_HISTORY_KEY);
      if (saved) setHistory(JSON.parse(saved));
    } catch {}
  }, []);

  // Load categories
  useEffect(() => {
    categoriesApi.list().then(res => {
      if (res.data) setCategories(res.data as Category[]);
    }).catch(() => {});
  }, []);

  // Open modal
  useEffect(() => {
    const handleKeyDown = (e: KeyboardEvent) => {
      if ((e.metaKey || e.ctrlKey) && e.shiftKey && e.key === 'k') {
        e.preventDefault();
        setIsOpen(true);
      }
    };
    window.addEventListener('keydown', handleKeyDown);
    return () => window.removeEventListener('keydown', handleKeyDown);
  }, []);

  // Focus input when opened
  useEffect(() => {
    if (isOpen) {
      setTimeout(() => inputRef.current?.focus(), 100);
    }
  }, [isOpen]);

  // Close dropdown on outside click
  useEffect(() => {
    const handleClick = (e: MouseEvent) => {
      if (dropdownRef.current && !dropdownRef.current.contains(e.target as Node)) {
        setShowSuggestions(false);
      }
    };
    document.addEventListener('mousedown', handleClick);
    return () => document.removeEventListener('mousedown', handleClick);
  }, []);

  // Fetch suggestions (autocomplete)
  const fetchSuggestions = useCallback(async (q: string) => {
    if (!q.trim()) {
      setSuggestions([]);
      return;
    }
    try {
      const res = await fetch(`/api/tools/search/suggestions?q=${encodeURIComponent(q)}`);
      const data = await res.json();
      setSuggestions(data.suggestions || []);
    } catch {
      setSuggestions([]);
    }
  }, []);

  // Debounced suggestion fetch
  useEffect(() => {
    const timer = setTimeout(() => {
      if (query.trim()) {
        fetchSuggestions(query);
      } else {
        setSuggestions([]);
      }
    }, 200);
    return () => clearTimeout(timer);
  }, [query, fetchSuggestions]);

  // Advanced search
  const performSearch = useCallback(async () => {
    setIsLoading(true);
    setSelectedIndex(-1);
    try {
      const body: Record<string, any> = {
        query,
        page: 1,
        limit: 20,
        sort: sortBy,
      };
      if (selectedCategory) body.category_id = selectedCategory;
      if (selectedTags.length) body.tags = selectedTags;
      if (selectedLanguage) body.programming_language = selectedLanguage;

      // Use Meilisearch advanced search endpoint
      const res = await fetch('/api/tools/search/advanced', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify(body),
      });
      const data = await res.json();

      // Map backend advanced search results to Tool-compatible format
      const mapped: Tool[] = (data.results || []).map((r: any) => ({
        id: r.id,
        name: r.name,
        name_en: r.name,
        name_zh: r.name_zh,
        description: r.description,
        description_en: r.description,
        description_zh: r.description_zh,
        tags: r.tags,
        tags_en: r.tags,
        tags_zh: r.tags_zh,
        category_id: r.category_id,
        logo_url: r.logo_url,
        github_repo: r.github_repo,
        official_url: r.official_url,
        programming_language: r.programming_language,
        current_version: r.current_version,
        github_stars: r.github_stars,
        view_count: r.view_count,
        rating_avg: r.rating_avg,
        is_featured: r.is_featured,
        is_verified: r.is_verified,
      }));
      setResults(mapped);

      // Build highlight map from backend response (_highlighted contains Meilisearch HTML-highlighted fields)
      const hmap: Record<number, { name?: string; description?: string }> = {};
      (data.results || []).forEach((r: any) => {
        const hl = r._highlighted || {};
        // Meilisearch returns HTML with <em> tags for highlighted terms
        // We'll use the plain name/description if no highlight, or parse <em> later
        hmap[r.id] = {
          name: hl.name || r.name,
          description: hl.description || r.description,
        };
      });
      setHighlightMap(hmap);

      // Update suggestions from backend response
      if (data.suggestions) setSuggestions(data.suggestions);
    } catch {
      setResults([]);
    } finally {
      setIsLoading(false);
    }
  }, [query, selectedCategory, selectedTags, selectedLanguage, sortBy]);

  // Search on filter/query change
  useEffect(() => {
    if (isOpen && (query || selectedCategory || selectedTags.length || selectedLanguage)) {
      performSearch();
    } else if (isOpen && !query && !selectedCategory && !selectedTags.length && !selectedLanguage) {
      setResults([]);
    }
  }, [isOpen, query, selectedCategory, selectedTags, selectedLanguage, sortBy, performSearch]);

  const saveHistory = (q: string) => {
    if (!q.trim()) return;
    const updated = [q, ...history.filter(h => h !== q)].slice(0, MAX_HISTORY);
    setHistory(updated);
    try { localStorage.setItem(SEARCH_HISTORY_KEY, JSON.stringify(updated)); } catch {}
  };

  const clearHistory = () => {
    setHistory([]);
    try { localStorage.removeItem(SEARCH_HISTORY_KEY); } catch {}
  };

  const handleSubmit = (e: React.FormEvent) => {
    e.preventDefault();
    if (selectedIndex >= 0 && results[selectedIndex]) {
      router.push(`/tools/${results[selectedIndex].id}`);
      setIsOpen(false);
      return;
    }
    if (query.trim()) {
      saveHistory(query.trim());
      performSearch();
      setShowSuggestions(false);
    }
  };

  const handleSuggestionClick = (suggestion: string) => {
    setQuery(suggestion);
    saveHistory(suggestion);
    setShowSuggestions(false);
    performSearch();
  };

  const handleHistoryClick = (h: string) => {
    setQuery(h);
    performSearch();
  };

  const handleResultClick = (tool: Tool) => {
    saveHistory(query.trim());
    router.push(`/tools/${tool.id}`);
    setIsOpen(false);
  };

  const handleTagToggle = (tag: string) => {
    setSelectedTags(prev =>
      prev.includes(tag) ? prev.filter(t => t !== tag) : [...prev, tag]
    );
  };

  const allTags = useMemo(() => {
    const tagSet = new Set<string>();
    results.forEach((tool: Tool) => {
      parseTags(tool.tags).forEach(t => tagSet.add(t));
      parseTags(tool.tags_en).forEach(t => tagSet.add(t));
      parseTags(tool.tags_zh).forEach(t => tagSet.add(t));
    });
    return Array.from(tagSet).slice(0, 30);
  }, [results]);

  const programmingLanguages = useMemo(() => {
    const langSet = new Set<string>();
    results.forEach((tool: Tool) => {
      if (tool.programming_language) langSet.add(tool.programming_language);
    });
    return Array.from(langSet).sort();
  }, [results]);

  if (!isOpen) {
    return (
      <button
        onClick={() => setIsOpen(true)}
        className="flex items-center gap-2 px-3 py-1.5 text-sm text-slate-500 bg-slate-50 border border-slate-200 rounded-lg hover:bg-slate-100 transition-colors"
      >
        <Sparkles className="w-4 h-4 text-amber-500" />
        <span className="hidden sm:inline">高级搜索</span>
        <kbd className="hidden sm:inline-flex items-center gap-0.5 px-1.5 py-0.5 text-xs bg-white border border-slate-200 rounded">
          <span>⌘⇧K</span>
        </kbd>
      </button>
    );
  }

  return (
    <div className="fixed inset-0 z-50 flex items-start justify-center pt-[10vh]">
      {/* Backdrop */}
      <div
        className="absolute inset-0 bg-slate-900/30 backdrop-blur-sm"
        onClick={() => setIsOpen(false)}
      />

      {/* Modal */}
      <div className="relative w-full max-w-3xl mx-4 bg-white rounded-2xl shadow-2xl overflow-hidden animate-in fade-in zoom-in-95 duration-200">
        {/* Search Input */}
        <form onSubmit={handleSubmit}>
          <div className="flex items-center gap-3 px-4 py-3 border-b border-slate-100">
            <Search className="w-5 h-5 text-slate-400" />
            <input
              ref={inputRef}
              type="text"
              value={query}
              onChange={(e) => {
                setQuery(e.target.value);
                setSelectedIndex(-1);
                setShowSuggestions(true);
              }}
              onKeyDown={(e) => {
                if (e.key === 'ArrowDown') {
                  e.preventDefault();
                  setSelectedIndex(prev => Math.min(prev + 1, suggestions.length - 1));
                } else if (e.key === 'ArrowUp') {
                  e.preventDefault();
                  setSelectedIndex(prev => Math.max(prev - 1, -1));
                } else if (e.key === 'Enter') {
                  handleSubmit(e as any);
                } else if (e.key === 'Escape') {
                  setIsOpen(false);
                }
              }}
              onFocus={() => setShowSuggestions(true)}
              placeholder="搜索工具、标签、技术栈..."
              className="flex-1 text-base outline-none placeholder:text-slate-400"
            />
            {isLoading ? (
              <Loader2 className="w-4 h-4 animate-spin text-slate-400" />
            ) : (
              <button
                type="button"
                onClick={() => setIsOpen(false)}
                className="p-1 text-slate-400 hover:text-slate-600"
              >
                <X className="w-4 h-4" />
              </button>
            )}
            <button
              type="button"
              onClick={() => setShowFilters(f => !f)}
              className={cn(
                'p-1.5 rounded-lg transition-colors',
                showFilters ? 'bg-blue-100 text-blue-600' : 'text-slate-400 hover:text-slate-600 hover:bg-slate-100'
              )}
            >
              <Filter className="w-4 h-4" />
            </button>
          </div>
        </form>

        {/* Filters Panel */}
        {showFilters && (
          <div className="px-4 py-3 border-b border-slate-100 bg-slate-50 flex flex-wrap gap-3">
            {/* Sort */}
            <div className="flex items-center gap-1.5">
              <span className="text-xs text-slate-500 font-medium">排序:</span>
              <select
                value={sortBy}
                onChange={e => setSortBy(e.target.value)}
                className="text-xs border border-slate-200 rounded-lg px-2 py-1 bg-white focus:outline-none focus:border-blue-400"
              >
                <option value="relevance">相关性</option>
                <option value="stars">GitHub Stars</option>
                <option value="rating">评分</option>
                <option value="recent">最新</option>
              </select>
            </div>

            {/* Category */}
            <div className="flex items-center gap-1.5">
              <span className="text-xs text-slate-500 font-medium">分类:</span>
              <select
                value={selectedCategory || ''}
                onChange={e => setSelectedCategory(e.target.value ? Number(e.target.value) : null)}
                className="text-xs border border-slate-200 rounded-lg px-2 py-1 bg-white focus:outline-none focus:border-blue-400"
              >
                <option value="">全部</option>
                {categories.map(cat => (
                  <option key={cat.id} value={cat.id}>{cat.name_zh || cat.name_en || cat.slug}</option>
                ))}
              </select>
            </div>

            {/* Language */}
            <div className="flex items-center gap-1.5">
              <span className="text-xs text-slate-500 font-medium">语言:</span>
              <select
                value={selectedLanguage}
                onChange={e => setSelectedLanguage(e.target.value)}
                className="text-xs border border-slate-200 rounded-lg px-2 py-1 bg-white focus:outline-none focus:border-blue-400"
              >
                <option value="">全部</option>
                {programmingLanguages.map(lang => (
                  <option key={lang} value={lang}>{lang}</option>
                ))}
              </select>
            </div>

            {/* Active Tags */}
            {selectedTags.length > 0 && (
              <div className="flex items-center gap-1.5 flex-wrap">
                <span className="text-xs text-slate-500 font-medium">标签:</span>
                {selectedTags.map(tag => (
                  <button
                    key={tag}
                    onClick={() => handleTagToggle(tag)}
                    className="flex items-center gap-1 text-xs px-2 py-0.5 bg-blue-100 text-blue-700 rounded-full"
                  >
                    {tag}
                    <X className="w-3 h-3" />
                  </button>
                ))}
                <button
                  onClick={() => setSelectedTags([])}
                  className="text-xs text-slate-400 hover:text-slate-600"
                >
                  清除
                </button>
              </div>
            )}
          </div>
        )}

        {/* Suggestions Dropdown */}
        {showSuggestions && (suggestions.length > 0 || (history.length > 0 && !query)) && (
          <div
            ref={dropdownRef}
            className="absolute left-0 right-0 top-full bg-white border-b border-slate-100 shadow-lg z-10 max-h-80 overflow-y-auto"
          >
            {suggestions.length > 0 && (
              <div>
                <div className="px-4 py-1.5 text-xs text-slate-400 font-medium flex items-center gap-1">
                  <Zap className="w-3 h-3" /> 搜索建议
                </div>
                {suggestions.map((s, i) => (
                  <button
                    key={i}
                    onClick={() => handleSuggestionClick(s)}
                    className={cn(
                      'w-full text-left px-4 py-2 text-sm flex items-center gap-2 hover:bg-slate-50 transition-colors',
                      i === selectedIndex ? 'bg-blue-50' : ''
                    )}
                  >
                    <Search className="w-3.5 h-3.5 text-slate-300" />
                    <HighlightedText text={s} highlight={query} />
                  </button>
                ))}
              </div>
            )}

            {history.length > 0 && !query && (
              <div>
                <div className="px-4 py-1.5 text-xs text-slate-400 font-medium flex items-center justify-between">
                  <span className="flex items-center gap-1"><Clock className="w-3 h-3" /> 搜索历史</span>
                  <button onClick={clearHistory} className="hover:text-red-500">清除</button>
                </div>
                {history.map((h, i) => (
                  <button
                    key={i}
                    onClick={() => handleHistoryClick(h)}
                    className="w-full text-left px-4 py-2 text-sm flex items-center gap-2 hover:bg-slate-50 transition-colors"
                  >
                    <History className="w-3.5 h-3.5 text-slate-300" />
                    {h}
                  </button>
                ))}
              </div>
            )}
          </div>
        )}

        {/* Results */}
        <div className="max-h-[55vh] overflow-y-auto">
          {results.length > 0 ? (
            <div className="py-2">
              {results.map((tool: Tool, index) => {
                const name = tool.name || tool.name_en || tool.name_zh || '未命名';
                const desc = tool.description || tool.description_en || tool.description_zh || '';
                const tags = [
                  ...parseTags(tool.tags),
                  ...parseTags(tool.tags_en),
                  ...parseTags(tool.tags_zh),
                ];
                const highlight = highlightMap[tool.id] || {};
                return (
                  <div
                    key={tool.id}
                    onClick={() => handleResultClick(tool)}
                    className={cn(
                      'flex items-start gap-3 px-4 py-3 mx-2 rounded-xl transition-colors cursor-pointer',
                      index === selectedIndex ? 'bg-blue-50' : 'hover:bg-slate-50'
                    )}
                  >
                    {/* Logo */}
                    <div className="w-11 h-11 rounded-xl bg-gradient-to-br from-slate-100 to-slate-200 flex items-center justify-center flex-shrink-0 overflow-hidden">
                      {tool.logo_url ? (
                        <img src={tool.logo_url} alt={name} className="w-full h-full object-cover" />
                      ) : (
                        <span className="text-base font-bold text-slate-500">{(name as string).charAt(0).toUpperCase()}</span>
                      )}
                    </div>

                    {/* Content */}
                    <div className="flex-1 min-w-0">
                      <div className="flex items-center gap-2 flex-wrap">
                        <h4 className="font-semibold text-slate-900 truncate">
                          <HighlightedText text={name} highlight={query} />
                        </h4>
                        {tool.is_featured && (
                          <span className="inline-flex items-center gap-0.5 text-xs px-1.5 py-0.5 bg-amber-100 text-amber-700 rounded">
                            <Sparkles className="w-3 h-3" /> 推荐
                          </span>
                        )}
                        {tool.is_verified && (
                          <span className="inline-flex items-center gap-0.5 text-xs px-1.5 py-0.5 bg-blue-100 text-blue-700 rounded">
                            ✓ 认证
                          </span>
                        )}
                      </div>
                      {desc && (
                        <p className="text-sm text-slate-500 mt-0.5 line-clamp-2">
                          <HighlightedText text={desc} highlight={query} />
                        </p>
                      )}
                      {/* Tags */}
                      {tags.length > 0 && (
                        <div className="flex flex-wrap gap-1 mt-1.5">
                          {tags.slice(0, 5).map(tag => (
                            <span key={tag} className="inline-flex items-center gap-0.5 text-xs px-1.5 py-0.5 bg-slate-100 text-slate-500 rounded">
                              <Tag className="w-2.5 h-2.5" />{tag}
                            </span>
                          ))}
                          {tags.length > 5 && (
                            <span className="text-xs text-slate-400">+{tags.length - 5}</span>
                          )}
                        </div>
                      )}
                    </div>

                    {/* Stats */}
                    <div className="flex flex-col items-end gap-1 flex-shrink-0">
                      {tool.github_stars > 0 && (
                        <div className="flex items-center gap-0.5 text-sm text-slate-600">
                          <Star className="w-3.5 h-3.5 text-amber-400 fill-amber-400" />
                          {tool.github_stars >= 1000
                            ? `${(tool.github_stars / 1000).toFixed(1)}k`
                            : tool.github_stars}
                        </div>
                      )}
                      {tool.programming_language && (
                        <span className="text-xs text-slate-400">{tool.programming_language}</span>
                      )}
                      <ArrowRight className="w-4 h-4 text-slate-200" />
                    </div>
                  </div>
                );
              })}
            </div>
          ) : query && !isLoading ? (
            <div className="py-12 text-center">
              <div className="w-16 h-16 mx-auto mb-4 rounded-full bg-slate-100 flex items-center justify-center">
                <Search className="w-8 h-8 text-slate-300" />
              </div>
              <p className="text-slate-500">未找到相关工具</p>
              <p className="text-sm text-slate-400 mt-1">试试其他关键词，或调整筛选条件</p>
            </div>
          ) : !query && !showSuggestions ? (
            <div className="py-8 text-center text-sm text-slate-400 flex flex-col items-center gap-2">
              <Sparkles className="w-8 h-8 text-slate-200" />
              <p>输入关键词开始高级搜索</p>
              <p className="text-xs">支持分类、标签、技术栈等多维度筛选</p>
            </div>
          ) : null}
        </div>

        {/* Footer */}
        <div className="flex items-center justify-between px-4 py-2.5 bg-slate-50 border-t border-slate-100 text-xs text-slate-400">
          <div className="flex items-center gap-4">
            <span className="flex items-center gap-1">
              <kbd className="px-1.5 py-0.5 bg-white border border-slate-200 rounded">↑↓</kbd>
              导航
            </span>
            <span className="flex items-center gap-1">
              <kbd className="px-1.5 py-0.5 bg-white border border-slate-200 rounded">↵</kbd>
              搜索
            </span>
            <span className="flex items-center gap-1">
              <kbd className="px-1.5 py-0.5 bg-white border border-slate-200 rounded">esc</kbd>
              关闭
            </span>
          </div>
          {results.length > 0 && (
            <span>{results.length} 个结果</span>
          )}
        </div>
      </div>
    </div>
  );
}
