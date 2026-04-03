import type { Metadata } from "next";
import { Inter } from "next/font/google";
import "./globals.css";
import { ClientLayout } from "@/components/ClientLayout";

const inter = Inter({
  variable: "--font-inter",
  subsets: ["latin"],
  display: "swap",
});

const BASE_URL = process.env.NEXT_PUBLIC_BASE_URL || 'https://tools.example.com';

export const metadata: Metadata = {
  metadataBase: new URL(BASE_URL),
  title: {
    default: '科研工具平台 - 发现优质科研工具',
    template: '%s | 科研工具平台',
  },
  description: '计算机科学与技术科研工具分发与评价平台。发现优质科研工具，提升科研效率。',
  keywords: ['科研工具', 'CS工具', '算法', '分布式系统', 'AI工具', '机器学习', '数据库', '容器'],
  authors: [{ name: '科研工具平台' }],
  creator: '科研工具平台',
  publisher: '科研工具平台',
  robots: {
    index: true,
    follow: true,
    googleBot: {
      index: true,
      follow: true,
      'max-video-preview': -1,
      'max-image-preview': 'large',
      'max-snippet': -1,
    },
  },
  openGraph: {
    type: 'website',
    locale: 'zh_CN',
    url: BASE_URL,
    siteName: '科研工具平台',
    title: '科研工具平台 - 发现优质科研工具',
    description: '计算机科学与技术科研工具分发与评价平台。发现优质科研工具，提升科研效率。',
    images: [
      {
        url: '/og-image.png',
        width: 1200,
        height: 630,
        alt: '科研工具平台',
      },
    ],
  },
  twitter: {
    card: 'summary_large_image',
    title: '科研工具平台 - 发现优质科研工具',
    description: '计算机科学与技术科研工具分发与评价平台。发现优质科研工具，提升科研效率。',
    images: ['/og-image.png'],
    creator: '@科研工具平台',
  },
  alternates: {
    canonical: BASE_URL,
  },
};

export default function RootLayout({
  children,
}: Readonly<{
  children: React.ReactNode;
}>) {
  return (
    <html lang="zh-CN" suppressHydrationWarning className={`${inter.variable} h-full antialiased`}>
      <body className="min-h-full flex flex-col bg-slate-50" suppressHydrationWarning>
        <ClientLayout>{children}</ClientLayout>
      </body>
    </html>
  );
}
