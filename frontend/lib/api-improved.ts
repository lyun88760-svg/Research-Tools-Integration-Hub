/**
 * 改进的API客户端
 * 遵循Next.js 14最佳实践
 */

import axios, { AxiosInstance, AxiosRequestConfig, AxiosError, InternalAxiosRequestConfig } from 'axios';

// API基础配置
const API_BASE_URL = process.env.NEXT_PUBLIC_API_URL || 'http://localhost:8001';

// 创建axios实例
const apiClient: AxiosInstance = axios.create({
  baseURL: API_BASE_URL,
  timeout: 30000,
  headers: {
    'Content-Type': 'application/json',
  },
});

// 请求拦截器
apiClient.interceptors.request.use(
  (config) => {
    // 添加认证token
    const token = localStorage.getItem('auth_token');
    if (token) {
      config.headers.Authorization = `Bearer ${token}`;
    }

    // 添加请求ID
    config.headers['X-Request-ID'] = generateRequestId();

    // 添加时间戳（防止缓存）
    if (config.method === 'get') {
      config.params = {
        ...config.params,
        _t: Date.now(),
      };
    }

    return config;
  },
  (error) => {
    console.error('Request error:', error);
    return Promise.reject(error);
  }
);

// 响应拦截器
apiClient.interceptors.response.use(
  (response) => {
    // 记录请求时间
    const requestTime = response.headers['x-process-time'];
    if (requestTime) {
      console.debug(`Request completed in ${requestTime}ms`);
    }

    return response.data;
  },
  (error: AxiosError) => {
    // 统一错误处理
    return handleApiError(error);
  }
);

/**
 * 生成请求ID
 */
function generateRequestId(): string {
  return `${Date.now()}-${Math.random().toString(36).substr(2, 9)}`;
}

/**
 * 处理API错误
 */
function handleApiError(error: AxiosError): never {
  if (!error.response) {
    // 网络错误
    throw new Error('Network error: Unable to connect to server');
  }

  const { status, data, headers } = error.response;

  // 速率限制
  if (status === 429) {
    const retryAfter = headers['retry-after'] || '60';
    throw new Error(`Rate limit exceeded. Please try again in ${retryAfter} seconds`);
  }

  // 未授权
  if (status === 401) {
    localStorage.removeItem('auth_token');
    window.location.href = '/login';
    throw new Error('Unauthorized: Please login again');
  }

  // 禁止访问
  if (status === 403) {
    throw new Error('Forbidden: You do not have permission to access this resource');
  }

  // 未找到
  if (status === 404) {
    throw new Error('Not found: The requested resource does not exist');
  }

  // 服务器错误
  if (status >= 500) {
    throw new Error('Server error: Please try again later');
  }

  // 其他错误
  const errorMessage = (data as any)?.message || 'An error occurred';
  throw new Error(errorMessage);
}

/**
 * API响应类型
 */
export interface ApiResponse<T = any> {
  success?: boolean;
  data?: T;
  error?: string;
  message?: string;
  details?: any;
}

/**
 * 工具API
 */
export const toolsApi = {
  /**
   * 获取工具列表
   */
  list: (params?: {
    page?: number;
    limit?: number;
    category_id?: number;
    category?: string;
    sort?: string;
    order?: string;
    q?: string;
    status?: string;
  }) => apiClient.get('/api/tools', { params }),

  /**
   * 获取工具详情
   */
  getDetail: (id: number) => apiClient.get(`/api/tools/${id}`),

  /**
   * 增加浏览量
   */
  incrementView: (id: number) => apiClient.post(`/api/tools/${id}/view`),
};

/**
 * 排行榜API
 */
export const rankingApi = {
  /**
   * Stars排行榜
   */
  stars: (params?: { limit?: number; category_id?: number }) =>
    apiClient.get('/api/ranking/stars', { params }),

  /**
   * 评分排行榜
   */
  rating: (params?: { limit?: number; category_id?: number; min_ratings?: number }) =>
    apiClient.get('/api/ranking/rating', { params }),

  /**
   * 下载量排行榜
   */
  downloads: (params?: { limit?: number; category_id?: number }) =>
    apiClient.get('/api/ranking/downloads', { params }),

  /**
   * 浏览量排行榜
   */
  views: (params?: { limit?: number; category_id?: number }) =>
    apiClient.get('/api/ranking/views', { params }),

  /**
   * 热门排行榜
   */
  hot: (params?: { limit?: number; days?: number; category_id?: number }) =>
    apiClient.get('/api/ranking/hot', { params }),

  /**
   * 综合排行榜
   */
  comprehensive: (params?: { limit?: number; category_id?: number }) =>
    apiClient.get('/api/ranking/comprehensive', { params }),
};

/**
 * RAG/AI API
 */
export const ragApi = {
  /**
   * 语义搜索
   */
  search: (query: string, params?: { top_k?: number; category_id?: number }) =>
    apiClient.post('/api/rag/search', { query, ...params }),

  /**
   * AI聊天（流式）
   */
  chatStream: async (
    message: string,
    options?: {
      toolIds?: number[];
      onMessage?: (chunk: string) => void;
      onThinking?: (step: string, content: string) => void;
      onTools?: (tools: any[]) => void;
      onError?: (error: Error) => void;
    },
  ) => {
    const { toolIds, onMessage, onThinking, onTools, onError } = options || {};
    const response = await fetch(`${API_BASE_URL}/api/rag/chat/stream`, {
      method: 'POST',
      headers: {
        'Content-Type': 'application/json',
        'Authorization': `Bearer ${localStorage.getItem('auth_token')}`,
      },
      body: JSON.stringify({ message, tool_ids: toolIds }),
    });

    if (!response.ok) {
      const error = await response.text();
      onError?.(new Error(error));
      return;
    }

    const reader = response.body?.getReader();
    if (!reader) {
      onError?.(new Error('No response body'));
      return;
    }

    const decoder = new TextDecoder();
    let buffer = '';

    while (true) {
      const { done, value } = await reader.read();
      if (done) break;

      buffer += decoder.decode(value, { stream: true });
      const lines = buffer.split('\n');
      buffer = lines.pop() || '';

      for (const line of lines) {
        if (!line.trim() || !line.startsWith('data: ')) continue;

        try {
          const data = JSON.parse(line.slice(6));
          const event = line.match(/^event:\s*(\w+)/)?.[1];

          if (event === 'thinking') {
            onThinking?.(data.step, data.content);
          } else if (event === 'tools') {
            onTools?.(data.tools);
          } else if (event === 'message') {
            onMessage?.(data.content);
          } else if (event === 'done') {
            return;
          }
        } catch (e) {
          console.error('Failed to parse SSE data:', e);
        }
      }
    }
  },
};

/**
 * 监控API
 */
export const monitoringApi = {
  /**
   * 健康检查
   */
  health: () => apiClient.get('/monitoring/health'),

  /**
   * 就绪检查
   */
  readiness: () => apiClient.get('/monitoring/readiness'),

  /**
   * 存活检查
   */
  liveness: () => apiClient.get('/monitoring/liveness'),

  /**
   * 系统指标
   */
  metrics: () => apiClient.get('/monitoring/metrics'),

  /**
   * 公开配置
   */
  config: () => apiClient.get('/monitoring/config'),

  /**
   * 速率限制配置
   */
  rateLimits: () => apiClient.get('/monitoring/rate-limits'),
};

/**
 * 认证API
 */
export const authApi = {
  /**
   * 登录
   */
  login: (email: string, password: string) =>
    apiClient.post('/api/auth/login', { email, password }),

  /**
   * 注册
   */
  register: (email: string, username: string, password: string) =>
    apiClient.post('/api/auth/register', { email, username, password }),

  /**
   * 获取当前用户
   */
  me: () => apiClient.get('/api/auth/me'),
};

// 导出默认客户端
export default apiClient;
