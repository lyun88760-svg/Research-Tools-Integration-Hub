import { MetadataRoute } from 'next';
import axios from 'axios';

const API_URL = process.env.NEXT_PUBLIC_API_URL || 'http://localhost:8001';
const BASE_URL = process.env.NEXT_PUBLIC_BASE_URL || 'https://tools.example.com';

interface SitemapTool {
  id: number;
  name: string;
  name_en?: string;
  name_zh?: string;
  slug?: string;
  description?: string;
  description_en?: string;
  description_zh?: string;
  github_stars?: number;
  rating_avg?: number;
  updated_at?: string;
}

interface SitemapCategory {
  id: number;
  slug: string;
  name_zh?: string;
  name_en?: string;
}

async function fetchAllTools(): Promise<SitemapTool[]> {
  try {
    const allTools: SitemapTool[] = [];
    let page = 1;
    const limit = 100;

    while (true) {
      const res = await axios.get(`${API_URL}/api/tools`, {
        params: { page, limit, status: 'approved' },
        timeout: 5000,
      });
      const data = res.data;
      const tools: SitemapTool[] = data.tools || [];
      allTools.push(...tools);
      if (page >= data.pages || tools.length === 0) break;
      page++;
    }

    return allTools;
  } catch (error) {
    console.error('[Sitemap] Failed to fetch tools:', error);
    return [];
  }
}

async function fetchAllCategories(): Promise<SitemapCategory[]> {
  try {
    const res = await axios.get(`${API_URL}/api/tools/categories/all`, {
      timeout: 5000,
    });
    return res.data || [];
  } catch (error) {
    console.error('[Sitemap] Failed to fetch categories:', error);
    return [];
  }
}

export default async function sitemap(): Promise<MetadataRoute.Sitemap> {
  const [tools, categories] = await Promise.all([
    fetchAllTools(),
    fetchAllCategories(),
  ]);

  const staticRoutes: MetadataRoute.Sitemap = [
    {
      url: BASE_URL,
      lastModified: new Date(),
      changeFrequency: 'daily',
      priority: 1.0,
    },
    {
      url: `${BASE_URL}/tools`,
      lastModified: new Date(),
      changeFrequency: 'daily',
      priority: 0.9,
    },
    {
      url: `${BASE_URL}/categories`,
      lastModified: new Date(),
      changeFrequency: 'weekly',
      priority: 0.8,
    },
    {
      url: `${BASE_URL}/hot`,
      lastModified: new Date(),
      changeFrequency: 'daily',
      priority: 0.7,
    },
  ];

  const toolRoutes: MetadataRoute.Sitemap = tools.map((tool) => ({
    url: `${BASE_URL}/tools/${tool.id}`,
    lastModified: tool.updated_at ? new Date(tool.updated_at) : new Date(),
    changeFrequency: 'weekly',
    priority: tool.github_stars && tool.github_stars > 10000 ? 0.9 : 0.7,
  }));

  const categoryRoutes: MetadataRoute.Sitemap = categories.map((cat) => ({
    url: `${BASE_URL}/categories/${cat.slug}`,
    lastModified: new Date(),
    changeFrequency: 'weekly',
    priority: 0.6,
  }));

  return [...staticRoutes, ...toolRoutes, ...categoryRoutes];
}
