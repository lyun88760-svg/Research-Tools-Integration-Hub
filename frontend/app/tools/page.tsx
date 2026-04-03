import { Metadata } from 'next';
import { ToolsClient } from './ToolsClient';

const BASE_URL = process.env.NEXT_PUBLIC_BASE_URL || 'https://tools.example.com';

export const metadata: Metadata = {
  title: '全部工具 - 科研工具平台',
  description: '浏览所有优质计算机科学与技术科研工具，包括机器学习、数据库、容器、分布式系统、编程语言等各类工具。',
  keywords: ['全部工具', '科研工具', 'CS工具', '机器学习', '数据库', '容器', '分布式系统'],
  openGraph: {
    type: 'website',
    title: '全部工具 | 科研工具平台',
    description: '浏览所有优质计算机科学与技术科研工具。',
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
    title: '全部工具 | 科研工具平台',
    description: '浏览所有优质计算机科学与技术科研工具。',
    images: [`${BASE_URL}/og-image.png`],
  },
  alternates: {
    canonical: `${BASE_URL}/tools`,
  },
};

export default function ToolsPage() {
  return <ToolsClient />;
}
