import { Metadata } from 'next';
import { HotClient } from './HotClient';

const BASE_URL = process.env.NEXT_PUBLIC_BASE_URL || 'https://tools.example.com';

export const metadata: Metadata = {
  title: '热门榜单 - 发现最受欢迎的科研工具',
  description: '查看最受欢迎的科研工具排行榜，按 GitHub Stars 和浏览量排序，发现优质 CS 工具。',
  keywords: ['热门工具', '排行榜', '科研工具', 'GitHub Stars', '最受欢迎'],
  openGraph: {
    type: 'website',
    title: '热门榜单 | 科研工具平台',
    description: '查看最受欢迎的科研工具排行榜，按 GitHub Stars 和浏览量排序。',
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
    title: '热门榜单 | 科研工具平台',
    description: '查看最受欢迎的科研工具排行榜，按 GitHub Stars 和浏览量排序。',
    images: [`${BASE_URL}/og-image.png`],
  },
  alternates: {
    canonical: `${BASE_URL}/hot`,
  },
};

export default function HotPage() {
  return <HotClient />;
}
