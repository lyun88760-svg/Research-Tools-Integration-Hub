'use client';

import { useState, useEffect } from 'react';
import { useParams } from 'next/navigation';
import { Header } from '@/components/layout/Header';
import { Footer } from '@/components/layout/Footer';
import { SearchModal } from '@/components/tools/SearchModal';
import { AIChatV2 } from '@/components/tools/AIChatV2';
import { ToolCardV2 } from '@/components/tools/ToolCardV2';
import { toolsApi } from '@/lib/api';
import type { Tool, Category } from '@/types';

export default function CategoryPage() {
  const params = useParams();
  const slug = params.slug as string;
  const [tools, setTools] = useState<Tool[]>([]);
  const [loading, setLoading] = useState(true);
  const [category, setCategory] = useState<Category | null>(null);
  const [categories, setCategories] = useState<Category[]>([]);

  useEffect(() => {
    const fetchData = async () => {
      setLoading(true);

      try {
        // Fetch categories from API
        const catRes = await fetch('http://localhost:8001/api/tools/categories/all');
        const cats: Category[] = await catRes.json();
        setCategories(cats);

        // Find category from slug
        const cat = cats.find((c) => c.slug === slug);
        setCategory(cat || null);

        if (cat) {
          // Fetch tools by category
          const toolsRes = await toolsApi.list({ category_id: cat.id, page_size: 50 });
          setTools(toolsRes.data || []);
        } else {
          setTools([]);
        }
      } catch (error) {
        console.error('Failed to fetch data:', error);
        setTools([]);
      } finally {
        setLoading(false);
      }
    };

    if (slug) {
      fetchData();
    }
  }, [slug]);

  if (!category && !loading) {
    return (
      <div className="min-h-screen bg-slate-50">
        <Header />
        <div className="fixed top-3 right-32 z-50">
          <SearchModal />
        </div>
        <main className="max-w-7xl mx-auto px-4 py-8">
          <h1 className="text-2xl font-bold text-slate-900">分类不存在</h1>
          <p className="text-slate-500 mt-2">可用的分类: {categories.map(c => c.name_zh || c.name_en).join(', ')}</p>
        </main>
        <Footer />
        <AIChatV2 />
      </div>
    );
  }

  return (
    <div className="min-h-screen bg-slate-50">
      <Header />
      <div className="fixed top-3 right-32 z-50">
        <SearchModal />
      </div>

      <main className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8 py-8">
        <div className="mb-8">
          <h1 className="text-3xl font-bold text-slate-900">{category?.name_zh || category?.name_en}</h1>
          <p className="text-slate-500 mt-2">{category?.name_en}</p>
        </div>

        {loading ? (
          <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-6">
            {[...Array(4)].map((_, i) => (
              <div key={i} className="bg-white rounded-2xl border border-slate-100 p-5 animate-pulse">
                <div className="h-6 bg-slate-200 rounded mb-2" />
                <div className="h-4 bg-slate-200 rounded mb-4" />
              </div>
            ))}
          </div>
        ) : tools.length > 0 ? (
          <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-6">
            {tools.map((tool) => (
              <ToolCardV2 key={tool.id} tool={tool} />
            ))}
          </div>
        ) : (
          <div className="text-center py-12 text-slate-400">
            <p>该分类下暂无工具</p>
          </div>
        )}
      </main>

      <Footer />
      <AIChatV2 />
    </div>
  );
}
