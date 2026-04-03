'use client';

import { useState, useEffect } from 'react';
import { Header } from '@/components/layout/Header';
import { Footer } from '@/components/layout/Footer';
import { ToolCardV2 } from '@/components/tools/ToolCardV2';
import { SearchModal } from '@/components/tools/SearchModal';
import { AdvancedSearch } from '@/components/tools/AdvancedSearch';
import { AIChatV2 } from '@/components/tools/AIChatV2';
import { toolsApi } from '@/lib/api';
import { Loader2 } from 'lucide-react';
import type { Tool } from '@/types';

export function ToolsClient() {
  const [tools, setTools] = useState<Tool[]>([]);
  const [isLoading, setIsLoading] = useState(true);

  useEffect(() => {
    const fetchTools = async () => {
      setIsLoading(true);
      try {
        const response = await toolsApi.list({ page_size: 20 });
        setTools(response.data || []);
      } catch (error) {
        setTools([]);
      } finally {
        setIsLoading(false);
      }
    };
    fetchTools();
  }, []);

  return (
    <div className="min-h-screen bg-slate-50">
      <Header />
      <div className="fixed top-3 right-32 z-50 flex items-center gap-2">
        <SearchModal />
        <AdvancedSearch />
      </div>

      <main className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8 py-8">
        <h1 className="text-3xl font-bold text-slate-900 mb-8">全部工具</h1>

        {isLoading ? (
          <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-6">
            {[...Array(8)].map((_, i) => (
              <div key={i} className="bg-white rounded-2xl border border-slate-100 p-5 animate-pulse">
                <div className="flex items-start justify-between mb-4">
                  <div className="w-12 h-12 bg-slate-200 rounded-xl" />
                  <div className="w-16 h-6 bg-slate-200 rounded-full" />
                </div>
                <div className="h-6 bg-slate-200 rounded mb-2" />
                <div className="h-4 bg-slate-200 rounded mb-4" />
              </div>
            ))}
          </div>
        ) : (
          <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-6">
            {tools.map((tool) => (
              <ToolCardV2 key={tool.id} tool={tool} />
            ))}
          </div>
        )}
      </main>

      <Footer />
      <AIChatV2 />
    </div>
  );
}
