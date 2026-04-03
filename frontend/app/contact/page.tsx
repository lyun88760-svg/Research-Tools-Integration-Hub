import { Metadata } from 'next';
import { ContactClient } from './ContactClient';

const BASE_URL = process.env.NEXT_PUBLIC_BASE_URL || 'https://tools.example.com';

export const metadata: Metadata = {
  title: '联系我们 - 科研工具平台',
  description: '联系我们获取帮助、提出建议或报告问题。科研工具平台团队随时为您服务。',
  openGraph: {
    title: '联系我们 | 科研工具平台',
    description: '联系我们获取帮助、提出建议或报告问题。',
    siteName: '科研工具平台',
    images: [{ url: `${BASE_URL}/og-image.png`, width: 1200, height: 630, alt: '科研工具平台' }],
  },
  twitter: {
    card: 'summary_large_image',
    title: '联系我们 | 科研工具平台',
    description: '联系我们获取帮助、提出建议或报告问题。',
    images: [`${BASE_URL}/og-image.png`],
  },
  alternates: { canonical: `${BASE_URL}/contact` },
};

export default function ContactPage() {
  return <ContactClient />;
}
