/**
 * 科研助手 - 前端类型定义
 * 与后端 Pydantic schemas 和 SQLAlchemy models 对应
 * 所有 API 请求/响应的数据类型定义
 */

// ============================================================
// 工具 (Tool)
// ============================================================

/** 工具主类型 - 对应数据库 tools 表及 tool_translations 关联数据 */
export interface Tool {
  id: number;
  category_id: number;
  github_repo: string;
  logo_url?: string;
  official_url?: string;
  download_url?: string;
  /** CSDN 教程链接 */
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
  /** 工具状态流转: pending → approved → rejected → archived */
  status: 'pending' | 'approved' | 'rejected' | 'archived';
  is_featured?: boolean;
  is_verified?: boolean;
  /** 翻译字段（后端拼接好的单语言版本） */
  name?: string;
  description?: string;
  tags?: string;
  /** 多语言本地化字段 */
  name_en?: string;
  name_zh?: string;
  description_en?: string;
  description_zh?: string;
  tags_en?: string;
  tags_zh?: string;
  tutorial_markdown_en?: string;
  tutorial_markdown_zh?: string;
  /** 兼容旧字段 */
  stars?: number;
  forks?: number;
  version?: string;
  tutorial_markdown?: string;
  screenshots?: string[];
  categories?: Category[];
  created_at: string;
  updated_at: string;
  /** 分享链接 */
  share_url?: string;
}

/** 工具多语言翻译 */
export interface ToolTranslation {
  tool_id: number;
  locale: string;
  name: string;
  description: string;
  tutorial_markdown?: string;
  tags?: string[];
}

export interface LiteratureReference {
  id: number;
  tool_id: number;
  title: string;
  authors?: string;
  year?: number;
  venue?: string;
  doi?: string;
  url?: string;
  abstract?: string;
  tags?: string;
  created_by?: number;
  created_by_username?: string;
  created_at: string;
  updated_at: string;
}

export interface ArxivPaper {
  arxiv_id: string;
  title: string;
  authors: string[];
  summary?: string;
  published?: string;
  updated?: string;
  primary_category?: string;
  categories: string[];
  doi?: string;
  pdf_url?: string;
  abs_url?: string;
  comment?: string;
  journal_ref?: string;
}

export interface LiteratureAISummary {
  reference_id: number;
  locale: 'zh' | 'en';
  summary: string;
  key_points: string[];
  keywords: string[];
  takeaways: string[];
  limitations: string[];
  model_name?: string;
  generated_at: string;
}

export interface LiteratureAISummaryBatchItem {
  reference_id: number;
  summary: LiteratureAISummary;
  cached: boolean;
}

export interface LiteratureAISummaryBatchResponse {
  locale: 'zh' | 'en';
  total: number;
  processed: number;
  cached: number;
  items: LiteratureAISummaryBatchItem[];
}

// ============================================================
// 分类 (Category)
// ============================================================

/** 二级学科分类 */
export interface Category {
  id: number;
  name_en: string;
  name_zh: string;
  slug: string;
  parent_id?: number;
  children?: Category[];
  tool_count?: number;
}

// ============================================================
// 用户 (User)
// ============================================================

/** 用户类型 - 对应 users 表 */
export interface User {
  id: number;
  email: string;
  username: string;
  role: 'admin' | 'moderator' | 'user';
  created_at: string;
}

// ============================================================
// 评论 (Comment)
// ============================================================

/** 评论类型 - 包含楼中楼回复嵌套结构 */
export interface Comment {
  id: number;
  tool_id: number;
  user_id: number;
  parent_id?: number;
  rating?: number;
  content: string;
  is_edited?: boolean;
  is_pinned?: boolean;
  is_deleted?: boolean;
  created_at: string;
  updated_at?: string;
  user?: {
    id: number;
    username: string;
    avatar_url: string | null;
  };
  username?: string;
  replies?: Comment[];
  is_approved?: boolean;
}

/** 评论列表响应 */
export interface CommentsResponse {
  comments: Comment[];
  total: number;
}

// ============================================================
// 翻译 (UI Translation)
// ============================================================

/** UI 翻译类型 - 存储界面多语言文本 */
export interface UITranslation {
  id: number;
  section: string;
  key: string;
  locale: string;
  value: string;
}

// ============================================================
// API 响应类型
// ============================================================

/** 通用 API 响应包装器 */
export interface ApiResponse<T> {
  data: T;
  message?: string;
}

/** 分页响应 */
export interface PaginatedResponse<T> {
  data: T[];
  total: number;
  page: number;
  page_size: number;
}

/** 工具搜索参数 */
export interface ToolSearchParams {
  q?: string;
  category_id?: number;
  sort_by?: 'stars' | 'rating' | 'view_count' | 'created_at';
  sort_order?: 'asc' | 'desc';
  page?: number;
  page_size?: number;
}

// ============================================================
// 工具 URL 映射 & 提交
// ============================================================

/** 工具 URL 映射 - 关联 GitHub 仓库与官网地址（管理员用） */
export interface ToolUrlMapping {
  id: number;
  github_repo: string;
  official_url: string;
  source: string;
  is_active: boolean;
  last_updated?: string;
  created_at: string;
}

/** AI 思考链步骤 */
export interface ThinkingStep {
  step: 'retrieval' | 'analysis' | 'reasoning' | 'conclusion';
  content: string;
}

/** 工具提交类型 - 用户提交工具审核 */
export interface ToolSubmission {
  id: number;
  submitted_by: number;
  github_repo?: string;
  name: string;
  description?: string;
  official_url?: string;
  logo_url?: string;
  download_url?: string;
  programming_language?: string;
  license?: string;
  tags?: string;
  category_id?: number;
  status: 'pending' | 'approved' | 'rejected';
  reviewed_by?: number;
  reviewed_at?: string;
  review_comment?: string;
  created_at: string;
  updated_at: string;
  submitter_username?: string;
  submitter_email?: string;
}

/** 提交列表响应 */
export interface SubmissionListResponse {
  submissions: ToolSubmission[];
  total: number;
  page: number;
  limit: number;
  pages: number;
}
