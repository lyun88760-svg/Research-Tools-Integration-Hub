import { Metadata } from 'next';
import { notFound } from 'next/navigation';
import axios from 'axios';
import { CategoryClient } from './CategoryClient';

const API_URL = process.env.NEXT_PUBLIC_API_URL || 'http://localhost:8001';
const BASE_URL = process.env.NEXT_PUBLIC_BASE_URL || 'https://tools.example.com';

interface Category {
  id: number;
  slug: string;
  name_zh?: string;
  name_en?: string;
  description?: string;
  description_en?: string;
  description_zh?: string;
}

interface Params {
  slug: string;
}

export async function generateStaticParams(): Promise<{ slug: string }[]> {
  try {
    const res = await axios.get<Category[]>(`${API_URL}/api/tools/categories/all`, {
      timeout: 5000,
    });
    const categories: Category[] = res.data || [];
    return categories.map((cat) => ({ slug: cat.slug }));
  } catch (error) {
    console.error('[Category] generateStaticParams failed:', error);
    return [];
  }
}

export async function generateMetadata({
  params,
}: {
  params: Promise<Params>;
}): Promise<Metadata> {
  const { slug } = await params;

  try {
    const res = await axios.get<Category[]>(`${API_URL}/api/tools/categories/all`, {
      timeout: 5000,
    });
    const categories: Category[] = res.data || [];
    const category = categories.find((c) => c.slug === slug);

    if (!category) {
      return {
        title: '分类不存在 | 科研工具平台',
        description: '该分类不存在',
      };
    }

    const title = category.name_zh || category.name_en || '未命名分类';
    const description =
      category.description ||
      category.description_en ||
      category.description_zh ||
      `${title}分类下的优质科研工具列表。`;

    return {
      title,
      description,
      keywords: [title, '科研工具', 'CS工具', '分类'],
      openGraph: {
        type: 'website',
        title: `${title} | 科研工具平台`,
        description,
        siteName: '科研工具平台',
        images: [
          {
            url: `${BASE_URL}/og-image.png`,
            width: 1200,
            height: 630,
            alt: title,
          },
        ],
      },
      twitter: {
        card: 'summary_large_image',
        title: `${title} | 科研工具平台`,
        description,
        images: [`${BASE_URL}/og-image.png`],
      },
      alternates: {
        canonical: `${BASE_URL}/categories/${slug}`,
      },
    };
  } catch (error) {
    console.error('[Category] generateMetadata failed for slug:', slug, error);
    return {
      title: '分类 | 科研工具平台',
    };
  }
}

export default async function CategoryPage({
  params,
}: {
  params: Promise<Params>;
}) {
  const { slug } = await params;

  if (!slug) {
    notFound();
  }

  return <CategoryClient />;
}
