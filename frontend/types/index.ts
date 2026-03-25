// Tool types
export interface Tool {
  id: number;
  category_id: number;
  github_repo: string;
  logo_url?: string;
  official_url?: string;
  download_url?: string;
  // CSDN 教程链接
  csdn_install_url?: string;
  csdn_usage_url?: string;
  csdn_install_title?: string;
  csdn_usage_title?: string;
  programming_language?: string;
  current_version?: string;
  github_stars: number;
  github_forks?: number;
  view_count: number;
  rating_count?: number;
  rating_sum?: number;
  rating_avg?: number;
  status: 'pending' | 'approved' | 'rejected' | 'archived';
  is_featured?: boolean;
  is_verified?: boolean;
  // Translation fields from backend
  name?: string;
  description?: string;
  tags?: string;
  // Localized fields (name_en, name_zh, etc.)
  name_en?: string;
  name_zh?: string;
  description_en?: string;
  description_zh?: string;
  tags_en?: string;
  tags_zh?: string;
  tutorial_markdown_en?: string;
  tutorial_markdown_zh?: string;
  // Legacy fields
  stars?: number;
  forks?: number;
  version?: string;
  tutorial_markdown?: string;
  screenshots?: string[];
  categories?: Category[];
  created_at: string;
  updated_at: string;
}

export interface ToolTranslation {
  tool_id: number;
  locale: string;
  name: string;
  description: string;
  tutorial_markdown?: string;
  tags?: string[];
}

// Category types
export interface Category {
  id: number;
  name_en: string;
  name_zh: string;
  slug: string;
  parent_id?: number;
  children?: Category[];
}

// User types
export interface User {
  id: number;
  email: string;
  username: string;
  role: 'admin' | 'moderator' | 'user';
  created_at: string;
}

// Comment types
export interface Comment {
  id: number;
  tool_id: number;
  user_id: number;
  username: string;
  content: string;
  rating: number;
  parent_id?: number;
  replies?: Comment[];
  created_at: string;
  is_approved: boolean;
}

export interface CommentsResponse {
  comments: Comment[];
  total: number;
}

// UI Translation types
export interface UITranslation {
  id: number;
  section: string;
  key: string;
  locale: string;
  value: string;
}

// API response types
export interface ApiResponse<T> {
  data: T;
  message?: string;
}

export interface PaginatedResponse<T> {
  data: T[];
  total: number;
  page: number;
  page_size: number;
}

// Search params
export interface ToolSearchParams {
  q?: string;
  category_id?: number;
  sort_by?: 'stars' | 'rating' | 'view_count' | 'created_at';
  sort_order?: 'asc' | 'desc';
  page?: number;
  page_size?: number;
}

// Tool URL Mapping types (for admin)
export interface ToolUrlMapping {
  id: number;
  github_repo: string;
  official_url: string;
  source: string;
  is_active: boolean;
  last_updated?: string;
  created_at: string;
}

// Thinking Chain types
export interface ThinkingStep {
  step: 'retrieval' | 'analysis' | 'reasoning' | 'conclusion';
  content: string;
}
