'use client';

import { useState, useEffect } from 'react';
import { Header } from '@/components/layout/Header';
import { Footer } from '@/components/layout/Footer';
import { SearchModal } from '@/components/tools/SearchModal';
import { AIChatV2 } from '@/components/tools/AIChatV2';
import { categoriesApi } from '@/lib/api';
import Link from 'next/link';
import type { Category } from '@/types';

export default function CategoriesPage() {
  const [categories, setCategories] = useState<Category[]>([]);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    const fetchCategories = async () => {
      try {
        const res = await categoriesApi.list();
        setCategories(res.data || []);
      } catch (error) {
        console.error('Failed to fetch categories:', error);
        setCategories([]);
      } finally {
        setLoading(false);
      }
    };

    fetchCategories();
  }, []);

  return (
    <div className="min-h-screen bg-slate-50">
      <Header />
      <div className="fixed top-3 right-32 z-50">
        <SearchModal />
      </div>

      <main className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8 py-8">
        <h1 className="text-3xl font-bold text-slate-900 mb-8">分类浏览</h1>

        {loading ? (
          <div className="grid grid-cols-2 md:grid-cols-4 gap-4">
            {[...Array(8)].map((_, i) => (
              <div key={i} className="p-6 bg-white rounded-2xl border border-slate-100 animate-pulse">
                <div className="h-6 bg-slate-200 rounded mb-2" />
                <div className="h-4 bg-slate-200 rounded" />
              </div>
            ))}
          </div>
        ) : (
          <div className="grid grid-cols-2 md:grid-cols-4 gap-4">
            {categories.map((category) => (
              <Link
                key={category.id}
                href={`/categories/${category.slug}`}
                className="group p-6 bg-white rounded-2xl border border-slate-100 hover:border-slate-200 hover:shadow-lg hover:-translate-y-1 transition-all"
              >
                <h3 className="font-semibold text-lg text-slate-900 group-hover:text-blue-600">
                  {category.name_zh || category.name_en}
                </h3>
                <p className="text-sm text-slate-500 mt-1">{category.name_en}</p>
              </Link>
            ))}
          </div>
        )}
      </main>

      <Footer />
      <AIChatV2 />
    </div>
  );
}
