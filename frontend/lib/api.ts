import axios from 'axios';
import type { Tool, Category, Comment, User, UITranslation, ToolSearchParams, PaginatedResponse, ToolUrlMapping, CommentsResponse } from '@/types';

const API_URL = process.env.NEXT_PUBLIC_API_URL || 'http://localhost:8001';

// Create axios instance
const api = axios.create({
  baseURL: API_URL,
  headers: {
    'Content-Type': 'application/json',
  },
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

  create: (data: any) =>
    api.post<Tool>('/api/admin/tools', data),

  update: (id: number, data: any) =>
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

// Comments API
export const commentsApi = {
  list: (toolId: number) =>
    api.get<CommentsResponse>(`/api/tools/${toolId}/comments`),

  create: (toolId: number, data: { content: string; rating: number; parent_id?: number }) =>
    api.post<Comment>(`/api/tools/${toolId}/comments`, data),

  delete: (id: number) =>
    api.delete(`/api/admin/comments/${id}`),

  approve: (id: number) =>
    api.patch(`/api/admin/comments/${id}/approve`),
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
