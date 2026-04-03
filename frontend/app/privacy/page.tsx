import { Metadata } from 'next';
import { PrivacyClient } from './PrivacyClient';

const BASE_URL = process.env.NEXT_PUBLIC_BASE_URL || 'https://tools.example.com';

export const metadata: Metadata = {
  title: '隐私政策 - 科研工具平台',
  description: '科研工具平台隐私政策，说明我们如何收集、使用和保护您的个人信息。',
  openGraph: {
    title: '隐私政策 | 科研工具平台',
    description: '科研工具平台隐私政策，说明我们如何收集、使用和保护您的个人信息。',
    siteName: '科研工具平台',
    images: [{ url: `${BASE_URL}/og-image.png`, width: 1200, height: 630, alt: '科研工具平台' }],
  },
  twitter: {
    card: 'summary_large_image',
    title: '隐私政策 | 科研工具平台',
    description: '科研工具平台隐私政策，说明我们如何收集、使用和保护您的个人信息。',
    images: [`${BASE_URL}/og-image.png`],
  },
  alternates: { canonical: `${BASE_URL}/privacy` },
};

export default function PrivacyPage() {
  return <PrivacyClient />;
}
