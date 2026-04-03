import { Metadata } from 'next';
import { AboutClient } from './AboutClient';

const BASE_URL = process.env.NEXT_PUBLIC_BASE_URL || 'https://tools.example.com';

export const metadata: Metadata = {
  title: '关于我们 - 科研工具平台',
  description: '了解科研工具平台 - 专注于计算机科学与技术领域的科研工具分发与评价平台，帮助研究人员和学生发现优质工具。',
  openGraph: {
    title: '关于我们 | 科研工具平台',
    description: '了解科研工具平台 - 专注于计算机科学与技术领域的科研工具分发与评价平台。',
    siteName: '科研工具平台',
    images: [{ url: `${BASE_URL}/og-image.png`, width: 1200, height: 630, alt: '科研工具平台' }],
  },
  twitter: {
    card: 'summary_large_image',
    title: '关于我们 | 科研工具平台',
    description: '了解科研工具平台 - 专注于计算机科学与技术领域的科研工具分发与评价平台。',
    images: [`${BASE_URL}/og-image.png`],
  },
  alternates: { canonical: `${BASE_URL}/about` },
};

export default function AboutPage() {
  return <AboutClient />;
}
