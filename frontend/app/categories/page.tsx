import { Metadata } from 'next';
import { CategoriesClient } from './CategoriesClient';

const BASE_URL = process.env.NEXT_PUBLIC_BASE_URL || 'https://tools.example.com';

export const metadata: Metadata = {
  title: '分类浏览 - 发现科研工具',
  description: '按分类浏览优质计算机科学与技术科研工具，包括机器学习、数据库、容器、分布式系统等分类。',
  keywords: ['科研工具', '分类', 'CS工具', '机器学习', '数据库', '容器', '分布式系统'],
  openGraph: {
    type: 'website',
    title: '分类浏览 | 科研工具平台',
    description: '按分类浏览优质计算机科学与技术科研工具，包括机器学习、数据库、容器、分布式系统等分类。',
    siteName: '科研工具平台',
    images: [
      {
        url: `${BASE_URL}/og-image.png`,
        width: 1200,
        height: 630,
        alt: '科研工具平台',
      },
    ],
  },
  twitter: {
    card: 'summary_large_image',
    title: '分类浏览 | 科研工具平台',
    description: '按分类浏览优质计算机科学与技术科研工具，包括机器学习、数据库、容器、分布式系统等分类。',
    images: [`${BASE_URL}/og-image.png`],
  },
  alternates: {
    canonical: `${BASE_URL}/categories`,
  },
};

export default function CategoriesPage() {
  return <CategoriesClient />;
}
