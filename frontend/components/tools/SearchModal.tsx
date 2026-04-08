'use client';

import { useState, useEffect, useCallback, useRef } from 'react';
import { useRouter } from 'next/navigation';
import Image from 'next/image';
import { Search, X, Command, ArrowRight, Loader2, Sparkles, Clock, Zap } from 'lucide-react';
import { toolsApi } from '@/lib/api';
import type { Tool } from '@/types';
import Link from 'next/link';
import { cn } from '@/lib/utils';

const SEARCH_HISTORY_KEY = 'tool_search_history_v2';
const MAX_HISTORY = 8;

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
          <mark key={i} className="bg-yellow-200 text-yellow-900 rounded px-0.5 font-medium">{part}</mark>
        ) : (
          part
        )
      )}
    </>
  );
}

export function SearchModal() {
  const router = useRouter();
  const [isOpen, setIsOpen] = useState(false);
  const [query, setQuery] = useState('');
  const [results, setResults] = useState<Tool[]>([]);
  const [suggestions, setSuggestions] = useState<string[]>([]);
  const [history, setHistory] = useState<string[]>([]);
  const [selectedIndex, setSelectedIndex] = useState(0);
  const [isLoading, setIsLoading] = useState(false);
  const [showDropdown, setShowDropdown] = useState(false);
  const inputRef = useRef<HTMLInputElement>(null);
  const dropdownRef = useRef<HTMLDivElement>(null);

  // Load search history
  useEffect(() => {
    try {
      const saved = localStorage.getItem(SEARCH_HISTORY_KEY);
      if (saved) setHistory(JSON.parse(saved));
    } catch {}
  }, []);

  // Keyboard shortcut
  useEffect(() => {
    const handleKeyDown = (e: KeyboardEvent) => {
      if ((e.metaKey || e.ctrlKey) && e.key === 'k') {
        e.preventDefault();
        setIsOpen(true);
      }
      if (e.key === 'Escape') {
        setIsOpen(false);
      }
    };

    window.addEventListener('keydown', handleKeyDown);
    return () => window.removeEventListener('keydown', handleKeyDown);
  }, []);

  // Focus input when opened
  useEffect(() => {
    if (isOpen) {
      setTimeout(() => inputRef.current?.focus(), 100);
      setQuery('');
      setResults([]);
      setSelectedIndex(0);
      setShowDropdown(true);
    }
  }, [isOpen]);

  // Close dropdown on outside click
  useEffect(() => {
    const handleClick = (e: MouseEvent) => {
      if (dropdownRef.current && !dropdownRef.current.contains(e.target as Node)) {
        setShowDropdown(false);
      }
    };
    document.addEventListener('mousedown', handleClick);
    return () => document.removeEventListener('mousedown', handleClick);
  }, []);

  // Fetch suggestions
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

  // Fetch results (using advanced search with highlighting)
  const fetchResults = useCallback(async (q: string) => {
    if (!q.trim()) {
      setResults([]);
      return;
    }
    setIsLoading(true);
    try {
      // Try the basic list API first (compatible with existing setup)
      const response = await toolsApi.list({ q, page_size: 8 });
      setResults(response.data || []);
    } catch {
      setResults([]);
    } finally {
      setIsLoading(false);
    }
  }, []);

  // Debounced search + suggestions
  useEffect(() => {
    const timer = setTimeout(() => {
      if (query.trim()) {
        fetchSuggestions(query);
        fetchResults(query);
      } else {
        setSuggestions([]);
        setResults([]);
      }
    }, 250);
    return () => clearTimeout(timer);
  }, [query, fetchSuggestions, fetchResults]);

  const saveHistory = (q: string) => {
    if (!q.trim()) return;
    const updated = [q, ...history.filter(h => h !== q)].slice(0, MAX_HISTORY);
    setHistory(updated);
    try { localStorage.setItem(SEARCH_HISTORY_KEY, JSON.stringify(updated)); } catch {}
  };

  const handleSuggestionClick = (s: string) => {
    setQuery(s);
    saveHistory(s);
    setShowDropdown(false);
    fetchResults(s);
  };

  const handleHistoryClick = (h: string) => {
    setQuery(h);
    fetchResults(h);
  };

  // Keyboard navigation
  const handleKeyDown = (e: React.KeyboardEvent) => {
    const total = showDropdown && (suggestions.length > 0 || history.length > 0)
      ? suggestions.length + history.length
      : results.length;

    if (e.key === 'ArrowDown') {
      e.preventDefault();
      setSelectedIndex(prev => Math.min(prev + 1, total - 1));
    } else if (e.key === 'ArrowUp') {
      e.preventDefault();
      setSelectedIndex(prev => Math.max(prev - 1, 0));
    } else if (e.key === 'Enter') {
      e.preventDefault();
      if (showDropdown && (suggestions.length > 0 || history.length > 0)) {
        if (suggestions.length > 0 && selectedIndex < suggestions.length) {
          handleSuggestionClick(suggestions[selectedIndex]);
          return;
        }
        const histIdx = selectedIndex - suggestions.length;
        if (histIdx >= 0 && history[histIdx]) {
          handleHistoryClick(history[histIdx]);
          return;
        }
      }
      if (results[selectedIndex]) {
        router.push(`/tools/${results[selectedIndex].id}`);
        saveHistory(query.trim());
        setIsOpen(false);
      }
    }
  };

  if (!isOpen) {
    return (
      <button
        onClick={() => setIsOpen(true)}
        className="flex items-center gap-2 px-3 py-1.5 text-sm text-slate-500 bg-slate-50 border border-slate-200 rounded-lg hover:bg-slate-100 transition-colors"
      >
        <Search className="w-4 h-4" />
        <span className="hidden sm:inline">搜索工具...</span>
        <kbd className="hidden sm:inline-flex items-center gap-0.5 px-1.5 py-0.5 text-xs bg-white border border-slate-200 rounded">
          <Command className="w-3 h-3" />K
        </kbd>
      </button>
    );
  }

  return (
    <div className="fixed inset-0 z-50 flex items-start justify-center pt-[15vh]">
      {/* Backdrop */}
      <div
        className="absolute inset-0 bg-slate-900/20 backdrop-blur-sm"
        onClick={() => setIsOpen(false)}
      />

      {/* Modal */}
      <div className="relative w-full max-w-xl mx-4 bg-white rounded-2xl shadow-2xl overflow-hidden animate-in fade-in zoom-in-95 duration-200">
        {/* Search Input */}
        <div className="flex items-center gap-3 px-4 py-3 border-b border-slate-100">
          <Search className="w-5 h-5 text-slate-400" />
          <input
            ref={inputRef}
            type="text"
            value={query}
            onChange={(e) => {
              setQuery(e.target.value);
              setSelectedIndex(0);
              setShowDropdown(true);
            }}
            onKeyDown={handleKeyDown}
            onFocus={() => setShowDropdown(true)}
            placeholder="搜索工具、标签、分类..."
            className="flex-1 text-base outline-none placeholder:text-slate-400"
          />
          {isLoading ? (
            <Loader2 className="w-4 h-4 animate-spin text-slate-400" />
          ) : (
            <button
              onClick={() => setIsOpen(false)}
              className="p-1 text-slate-400 hover:text-slate-600"
            >
              <X className="w-4 h-4" />
            </button>
          )}
        </div>

        {/* Dropdown (Suggestions + History) */}
        {showDropdown && (suggestions.length > 0 || (history.length > 0 && !query)) && (
          <div
            ref={dropdownRef}
            className="border-b border-slate-100 max-h-60 overflow-y-auto"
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
                </div>
                {history.map((h, i) => (
                  <button
                    key={i}
                    onClick={() => handleHistoryClick(h)}
                    className="w-full text-left px-4 py-2 text-sm flex items-center gap-2 hover:bg-slate-50 transition-colors"
                  >
                    <Clock className="w-3.5 h-3.5 text-slate-300" />
                    {h}
                  </button>
                ))}
              </div>
            )}
          </div>
        )}

        {/* Results */}
        <div className="max-h-96 overflow-y-auto">
          {results.length > 0 ? (
            <div className="py-2">
              {results.map((tool, index) => {
                const name = tool.name || tool.name_en || tool.name_zh || '未命名';
                const desc = tool.description || tool.description_en || tool.description_zh || '';
                return (
                  <Link
                    key={tool.id}
                    href={`/tools/${tool.id}`}
                    onClick={() => {
                      saveHistory(query.trim());
                      setIsOpen(false);
                    }}
                    className={cn(
                      'flex items-center gap-3 px-4 py-3 mx-2 rounded-xl transition-colors',
                      index === selectedIndex ? 'bg-blue-50' : 'hover:bg-slate-50'
                    )}
                  >
                    <div className="w-10 h-10 rounded-lg bg-gradient-to-br from-slate-200 to-slate-300 flex items-center justify-center overflow-hidden">
                      {tool.logo_url ? (
                        <Image
                          src={tool.logo_url}
                          alt={name}
                          width={40}
                          height={40}
                          className="w-full h-full object-cover"
                        />
                      ) : (
                        <span className="text-sm font-semibold text-slate-600">
                          {(name as string).charAt(0)}
                        </span>
                      )}
                    </div>
                    <div className="flex-1 min-w-0">
                      <h4 className="font-medium text-slate-900 truncate">
                        <HighlightedText text={name} highlight={query} />
                      </h4>
                      <p className="text-sm text-slate-500 truncate">
                        <HighlightedText text={desc} highlight={query} />
                      </p>
                    </div>
                    {tool.github_stars > 0 && (
                      <div className="flex items-center gap-0.5 text-xs text-slate-400">
                        ★ {tool.github_stars >= 1000 ? `${(tool.github_stars/1000).toFixed(1)}k` : tool.github_stars}
                      </div>
                    )}
                    <ArrowRight className="w-4 h-4 text-slate-300" />
                  </Link>
                );
              })}
            </div>
          ) : query && !isLoading ? (
            <div className="py-12 text-center">
              <div className="w-16 h-16 mx-auto mb-4 rounded-full bg-slate-100 flex items-center justify-center">
                <Search className="w-8 h-8 text-slate-300" />
              </div>
              <p className="text-slate-500">未找到相关工具</p>
              <p className="text-sm text-slate-400 mt-1">试试其他关键词</p>
            </div>
          ) : !query ? (
            <div className="py-8 text-center text-sm text-slate-400 flex flex-col items-center gap-1">
              <Search className="w-6 h-6 text-slate-200 mb-1" />
              输入关键词开始搜索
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
              打开
            </span>
            <span className="flex items-center gap-1">
              <kbd className="px-1.5 py-0.5 bg-white border border-slate-200 rounded">esc</kbd>
              关闭
            </span>
          </div>
          <span className="flex items-center gap-1 text-blue-500">
            <Sparkles className="w-3 h-3" />
            高级搜索 ⌘⇧K
          </span>
        </div>
      </div>
    </div>
  );
}
