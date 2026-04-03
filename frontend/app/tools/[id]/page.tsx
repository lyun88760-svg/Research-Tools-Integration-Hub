import { Metadata } from 'next';
import { notFound } from 'next/navigation';
import axios from 'axios';
import { ToolDetailClient } from './ToolDetailClient';

const API_URL = process.env.NEXT_PUBLIC_API_URL || 'http://localhost:8001';
const BASE_URL = process.env.NEXT_PUBLIC_BASE_URL || 'https://tools.example.com';

interface Tool {
  id: number;
  name: string;
  name_en?: string;
  name_zh?: string;
  slug?: string;
  description?: string;
  description_en?: string;
  description_zh?: string;
  github_repo?: string;
  github_stars?: number;
  github_forks?: number;
  rating_avg?: number;
  current_version?: string;
  version?: string;
  updated_at?: string;
}

interface Params {
  id: string;
}

// SSG: 预渲染所有已批准的工具页面
export async function generateStaticParams(): Promise<{ id: string }[]> {
  try {
    const res = await axios.get(`${API_URL}/api/tools`, {
      params: { page: 1, limit: 100, status: 'approved' },
      timeout: 5000,
    });
    const data = res.data;
    const tools: Tool[] = data.tools || [];

    // 如果总页数超过1页，获取所有页面
    if (data.pages > 1) {
      const pageCount = Math.min(data.pages, 10); // 最多预渲染1000个工具
      const promises: Promise<{ tools: Tool[] }>[] = [];
      for (let page = 2; page <= pageCount; page++) {
        promises.push(
          axios
            .get(`${API_URL}/api/tools`, {
              params: { page, limit: 100, status: 'approved' },
              timeout: 5000,
            })
            .then((r) => r.data)
        );
      }
      const results = await Promise.all(promises);
      for (const result of results) {
        tools.push(...(result.tools || []));
      }
    }

    return tools.map((tool) => ({ id: String(tool.id) }));
  } catch (error) {
    console.error('[ToolDetail] generateStaticParams failed:', error);
    return [];
  }
}

// 动态生成每个工具页面的 metadata
export async function generateMetadata({
  params,
}: {
  params: Promise<Params>;
}): Promise<Metadata> {
  const { id } = await params;
  const toolId = Number(id);

  try {
    const res = await axios.get<Tool>(`${API_URL}/api/tools/${toolId}`, {
      timeout: 5000,
    });
    const tool = res.data;

    const title = tool.name || tool.name_en || tool.name_zh || '未命名工具';
    const description =
      tool.description ||
      tool.description_en ||
      tool.description_zh ||
      `${title} - 优质科研工具，帮你提升科研效率。`;

    const toolUrl = `${BASE_URL}/tools/${toolId}`;
    const imageUrl = `${BASE_URL}/og-image.png`;

    return {
      title,
      description,
      keywords: [title, '科研工具', 'CS工具'],
      authors: [{ name: '科研工具平台' }],
      openGraph: {
        type: 'article',
        url: toolUrl,
        title: `${title} | 科研工具平台`,
        description,
        siteName: '科研工具平台',
        images: [
          {
            url: imageUrl,
            width: 1200,
            height: 630,
            alt: title,
          },
        ],
        publishedTime: tool.updated_at,
        modifiedTime: tool.updated_at,
      },
      twitter: {
        card: 'summary_large_image',
        title: `${title} | 科研工具平台`,
        description,
        images: [imageUrl],
      },
      alternates: {
        canonical: toolUrl,
      },
    };
  } catch (error) {
    console.error('[ToolDetail] generateMetadata failed for toolId:', toolId, error);
    return {
      title: '工具不存在 | 科研工具平台',
      description: '该工具不存在或已被删除',
    };
  }
}

export default async function ToolDetailPage({
  params,
}: {
  params: Promise<Params>;
}) {
  const { id } = await params;
  const toolId = Number(id);

  if (isNaN(toolId)) {
    notFound();
  }

  return <ToolDetailClient toolId={toolId} />;
}
