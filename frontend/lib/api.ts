/**
 * 科研助手 - API 客户端
 * 基于 Axios 的后端 API 调用封装
 * 所有请求自动携带 JWT Token（从 localStorage 获取）
 * 401 响应自动清除 Token 并跳转登录页
 */

import axios from 'axios';
import type {
  Tool,
  Category,
  Comment,
  User,
  UITranslation,
  ToolSearchParams,
  ToolUrlMapping,
  CommentsResponse,
  ToolSubmission,
  SubmissionListResponse,
  LiteratureReference,
  ArxivPaper,
  LiteratureAISummary,
  LiteratureAISummaryBatchResponse,
} from '@/types';

type AdminToolPayload = Record<string, unknown>;
type FavoriteItem = { tool_id: number } & Record<string, unknown>;
type HistoryItem = {
  id: number;
  tool_id: number;
  user_id: number;
  created_at: string;
  tool: Tool;
};

/** 后端 API 地址（来自环境变量）*/
const API_URL = process.env.NEXT_PUBLIC_API_URL || 'http://localhost:8001';

/** Axios 实例，默认配置 */
const api = axios.create({
  baseURL: API_URL,
  headers: {
    'Content-Type': 'application/json',
  },
  // 请求超时 30s
  timeout: 30000,
});

// Request interceptor to add auth token
api.interceptors.request.use((config) => {
  if (typeof window !== 'undefined') {
    const token = localStorage.getItem('token');
    if (token) {
      config.headers.Authorization = `Bearer ${token}`;
    }
  }
  return config;
});

// Response interceptor for error handling
api.interceptors.response.use(
  (response) => response,
  (error) => {
    if (error.response?.status === 401) {
      if (typeof window !== 'undefined') {
        localStorage.removeItem('token');
        localStorage.removeItem('user');
        window.location.href = '/login';
      }
    }
    return Promise.reject(error);
  }
);

// Tools API (Public) - Backend returns {tools: [], total, page, limit, pages}
export const toolsApi = {
  list: (params?: ToolSearchParams) =>
    api.get<{tools: Tool[]; total: number; page: number; limit: number; pages: number}>('/api/tools', { params })
    .then(res => ({
      data: res.data.tools,
      total: res.data.total,
      page: res.data.page,
      page_size: res.data.limit,
    })),

  get: (id: number) =>
    api.get<Tool>(`/api/tools/${id}`),

  getBySlug: (slug: string) =>
    api.get<Tool>(`/api/tools/slug/${slug}`),
};

// Admin Tools API
export const adminToolsApi = {
  list: (params?: ToolSearchParams) =>
    api.get<{tools: Tool[]; total: number; page: number; limit: number; pages: number}>('/api/admin/tools', { params })
    .then(res => ({
      data: res.data.tools,
      total: res.data.total,
      page: res.data.page,
      page_size: res.data.limit,
    })),

  get: (id: number) =>
    api.get<Tool>(`/api/admin/tools/${id}`),

  create: (data: AdminToolPayload) =>
    api.post<Tool>('/api/admin/tools', data),

  update: (id: number, data: AdminToolPayload) =>
    api.put<Tool>(`/api/admin/tools/${id}`, data),

  delete: (id: number) =>
    api.delete(`/api/admin/tools/${id}`),

  approve: (id: number) =>
    api.patch(`/api/admin/tools/${id}/approve`),

  reject: (id: number) =>
    api.patch(`/api/admin/tools/${id}/reject`),
};

// Admin URL Mappings API
export const urlMappingsApi = {
  list: (activeOnly: boolean = true) =>
    api.get<ToolUrlMapping[]>('/api/admin/tools/url-mappings', { params: { active_only: activeOnly } })
    .then(res => res.data),

  get: (id: number) =>
    api.get<ToolUrlMapping>(`/api/admin/tools/url-mappings/${id}`),

  create: (data: { github_repo: string; official_url: string; source?: string }) =>
    api.post<ToolUrlMapping>('/api/admin/tools/url-mappings', data),

  update: (id: number, data: { official_url?: string; is_active?: boolean; source?: string }) =>
    api.put<ToolUrlMapping>(`/api/admin/tools/url-mappings/${id}`, data),

  delete: (id: number) =>
    api.delete(`/api/admin/tools/url-mappings/${id}`),

  syncFromGitHub: () =>
    api.post<{ message: string; created: number; updated: number; errors?: string[] }>('/api/admin/tools/url-mappings/sync-from-github'),
};

// Categories API
export const categoriesApi = {
  list: () =>
    api.get<Category[]>('/api/tools/categories/all'),

  get: (id: number) =>
    api.get<Category>(`/api/tools/categories/${id}`),
};

// Tool Submissions API (user-facing)
export const submissionsApi = {
  create: (data: {
    name: string;
    description?: string;
    github_repo?: string;
    official_url?: string;
    logo_url?: string;
    download_url?: string;
    programming_language?: string;
    license?: string;
    tags?: string;
    category_id?: number;
  }) =>
    api.post<ToolSubmission>('/api/submissions', data),

  list: (params?: { page?: number; limit?: number }) =>
    api.get<SubmissionListResponse>('/api/submissions', { params })
    .then(res => ({
      data: res.data.submissions,
      total: res.data.total,
      page: res.data.page,
      page_size: res.data.limit,
      pages: res.data.pages,
    })),

  get: (id: number) =>
    api.get<ToolSubmission>(`/api/submissions/${id}`),
};

// Admin Submissions API (admin-facing)
export const adminSubmissionsApi = {
  listPending: (params?: { page?: number; limit?: number }) =>
    api.get<SubmissionListResponse>('/api/admin/tools/submissions/pending', { params })
    .then(res => ({
      data: res.data.submissions,
      total: res.data.total,
      page: res.data.page,
      page_size: res.data.limit,
      pages: res.data.pages,
    })),

  listAll: (params?: { page?: number; limit?: number; status_filter?: string }) =>
    api.get<SubmissionListResponse>('/api/admin/tools/submissions/all', { params })
    .then(res => ({
      data: res.data.submissions,
      total: res.data.total,
      page: res.data.page,
      page_size: res.data.limit,
      pages: res.data.pages,
    })),

  get: (id: number) =>
    api.get<ToolSubmission>(`/api/admin/tools/submissions/${id}`),

  approve: (id: number) =>
    api.post<ToolSubmission>(`/api/admin/tools/submissions/${id}/approve`),

  reject: (id: number, reason?: string) =>
    api.post<ToolSubmission>(`/api/admin/tools/submissions/${id}/reject`, { reason }),
};

// Comments API
export const commentsApi = {
  list: (toolId: number) =>
    api.get<CommentsResponse>(`/api/tools/${toolId}/comments`),

  create: (toolId: number, data: { content: string; rating: number; parent_id?: number }) =>
    api.post<Comment>(`/api/tools/${toolId}/comments`, data),

  update: (commentId: number, data: { content?: string; rating?: number }) =>
    api.put<Comment>(`/api/tools/comments/${commentId}`, data),

  delete: (commentId: number) =>
    api.delete(`/api/tools/comments/${commentId}`),

  approve: (id: number) =>
    api.patch(`/api/admin/comments/${id}/approve`),
};

// Favorites API
export const favoritesApi = {
  list: () =>
    api.get<{ favorites: FavoriteItem[] }>('/api/favorites'),

  add: (toolId: number) =>
    api.post<{ status: string; message: string }>(`/api/favorites/${toolId}`),

  remove: (toolId: number) =>
    api.delete<{ status: string; message: string }>(`/api/favorites/${toolId}`),

  check: (toolId: number) =>
    api.get<{ is_favorited: boolean }>(`/api/favorites/check/${toolId}`),
};

// Browse History API
export const historyApi = {
  list: () =>
    api.get<{ history: HistoryItem[] }>('/api/history'),

  add: (toolId: number) =>
    api.post<{ status: string; message: string }>(`/api/history/${toolId}`),

  remove: (historyId: number) =>
    api.delete<{ status: string; message: string }>(`/api/history/${historyId}`),

  clear: () =>
    api.delete<{ status: string; message: string }>('/api/history'),
};

// Literature API
export const literatureApi = {
  list: (toolId: number) =>
    api.get<{ references: LiteratureReference[]; total: number }>(`/api/tools/${toolId}/literature`),

  get: (referenceId: number) =>
    api.get<LiteratureReference>(`/api/literature/${referenceId}`),

  create: (
    toolId: number,
    data: {
      title: string;
      authors?: string;
      year?: number;
      venue?: string;
      doi?: string;
      url?: string;
      abstract?: string;
      tags?: string;
    }
  ) => api.post<LiteratureReference>(`/api/tools/${toolId}/literature`, data),

  update: (
    referenceId: number,
    data: {
      title?: string;
      authors?: string;
      year?: number;
      venue?: string;
      doi?: string;
      url?: string;
      abstract?: string;
      tags?: string;
    }
  ) => api.put<LiteratureReference>(`/api/literature/${referenceId}`, data),

  delete: (referenceId: number) =>
    api.delete<{ status: string; message: string }>(`/api/literature/${referenceId}`),

  searchArxiv: (query: string, params?: { start?: number; max_results?: number; sort_by?: string; sort_order?: string }) =>
    api.get<{ query: string; start: number; max_results: number; total_results: number; results: ArxivPaper[] }>('/api/literature/arxiv/search', {
      params: {
        q: query,
        start: params?.start ?? 0,
        max_results: params?.max_results ?? 10,
        sort_by: params?.sort_by ?? 'relevance',
        sort_order: params?.sort_order ?? 'descending',
      },
    }),

  resolveInput: (toolId: number, query: string) =>
    api.post<{
      mode: 'imported' | 'search';
      input: string;
      source?: string;
      reference?: LiteratureReference;
      results: ArxivPaper[];
      total_results: number;
    }>(`/api/arxiv/resolve`, { query }, { params: { tool_id: toolId } }),

  importArxiv: (toolId: number, arxivId: string) =>
    api.post<LiteratureReference>(`/api/tools/${toolId}/literature/import/arxiv`, null, {
      params: { arxiv_id: arxivId },
    }),

  generateSummary: (referenceId: number, data?: { locale?: 'zh' | 'en'; force?: boolean }) =>
    api.post<LiteratureAISummary>(`/api/literature/${referenceId}/ai-summary`, data ?? { locale: 'zh', force: false }),

  generateSummaryBatch: (
    toolId: number,
    data?: { locale?: 'zh' | 'en'; force?: boolean; reference_ids?: number[] }
  ) =>
    api.post<LiteratureAISummaryBatchResponse>(`/api/tools/${toolId}/literature/ai-summary/batch`, data ?? { locale: 'zh', force: false }),
};

// Auth API
export const authApi = {
  login: (email: string, password: string) =>
    api.post<{ access_token: string; token_type: string; user: User }>('/api/auth/login/json', { username: email, password }),

  register: (email: string, username: string, password: string) =>
    api.post<User>('/api/auth/register', { email, username, password }),

  refresh: () =>
    api.post<{ access_token: string }>('/api/auth/refresh'),

  me: () =>
    api.get<User>('/api/auth/me'),
};

// Translations API
export const translationsApi = {
  all: () =>
    api.get<UITranslation[]>('/api/translations/all'),

  byLocale: (locale: string) =>
    api.get<UITranslation[]>(`/api/translations/locale/${locale}`),
};

// RAG API
export const ragApi = {
  search: (query: string) =>
    api.post<{ results: Tool[] }>('/api/rag/search', { query }),

  chat: (message: string, history?: { role: string; content: string }[]) =>
    api.post<{ response: string; tool_ids: number[]; tools: Tool[] }>('/api/rag/chat', { message, history }),

  suggestions: () =>
    api.get<string[]>('/api/rag/suggestions'),
};

// GitHub API
export const githubApi = {
  getRepo: (owner: string, repo: string) =>
    api.get(`/api/github/repo/${owner}/${repo}`),

  getReleases: (owner: string, repo: string) =>
    api.get(`/api/github/releases/${owner}/${repo}`),
};

export default api;
