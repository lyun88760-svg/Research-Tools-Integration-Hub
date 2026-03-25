-- =====================================================
-- 科研助手-工具集成平台 数据库初始化脚本
-- PostgreSQL + pgvector
-- =====================================================

-- 启用扩展
CREATE EXTENSION IF NOT EXISTS "uuid-ossp";
CREATE EXTENSION IF NOT EXISTS "vector";

-- =====================================================
-- 分类表 (支持二级学科分类)
-- =====================================================
CREATE TABLE IF NOT EXISTS categories (
    id SERIAL PRIMARY KEY,
    parent_id INTEGER REFERENCES categories(id) ON DELETE SET NULL,
    name_en VARCHAR(255) NOT NULL,
    name_zh VARCHAR(255) NOT NULL,
    slug VARCHAR(100) NOT NULL UNIQUE,
    icon VARCHAR(100),
    sort_order INTEGER DEFAULT 0,
    created_at TIMESTAMP WITH TIME ZONE DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP WITH TIME ZONE DEFAULT CURRENT_TIMESTAMP
);

-- 创建分类索引
CREATE INDEX idx_categories_parent ON categories(parent_id);
CREATE INDEX idx_categories_slug ON categories(slug);

-- =====================================================
-- 用户表
-- =====================================================
CREATE TABLE IF NOT EXISTS users (
    id SERIAL PRIMARY KEY,
    email VARCHAR(255) NOT NULL UNIQUE,
    username VARCHAR(100) NOT NULL UNIQUE,
    password_hash VARCHAR(255) NOT NULL,
    role VARCHAR(20) NOT NULL DEFAULT 'user' CHECK (role IN ('admin', 'user', 'moderator')),
    avatar_url VARCHAR(500),
    is_active BOOLEAN DEFAULT TRUE,
    created_at TIMESTAMP WITH TIME ZONE DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP WITH TIME ZONE DEFAULT CURRENT_TIMESTAMP
);

-- 用户索引
CREATE INDEX idx_users_email ON users(email);
CREATE INDEX idx_users_role ON users(role);

-- =====================================================
-- 工具表 (核心元数据)
-- =====================================================
CREATE TABLE IF NOT EXISTS tools (
    id SERIAL PRIMARY KEY,
    category_id INTEGER REFERENCES categories(id) ON DELETE SET NULL,
    github_repo VARCHAR(255), -- 格式: owner/repo
    official_url VARCHAR(500),
    download_url VARCHAR(500),
    logo_url VARCHAR(500),
    license VARCHAR(100),
    programming_language VARCHAR(50),
    current_version VARCHAR(50),
    github_stars INTEGER DEFAULT 0,
    github_forks INTEGER DEFAULT 0,
    github_watchers INTEGER DEFAULT 0,
    last_commit_date TIMESTAMP WITH TIME ZONE,
    download_count INTEGER DEFAULT 0,
    view_count INTEGER DEFAULT 0,
    rating_sum INTEGER DEFAULT 0,
    rating_count INTEGER DEFAULT 0,
    is_featured BOOLEAN DEFAULT FALSE,
    is_verified BOOLEAN DEFAULT FALSE,
    status VARCHAR(20) DEFAULT 'pending' CHECK (status IN ('pending', 'approved', 'rejected', 'archived')),
    created_by INTEGER REFERENCES users(id) ON DELETE SET NULL,
    approved_by INTEGER REFERENCES users(id) ON DELETE SET NULL,
    created_at TIMESTAMP WITH TIME ZONE DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP WITH TIME ZONE DEFAULT CURRENT_TIMESTAMP
);

-- 工具索引
CREATE INDEX idx_tools_category ON tools(category_id);
CREATE INDEX idx_tools_github_repo ON tools(github_repo);
CREATE INDEX idx_tools_status ON tools(status);
CREATE INDEX idx_tools_view_count ON tools(view_count DESC);
CREATE INDEX idx_tools_rating ON tools(rating_sum, rating_count);
CREATE INDEX idx_tools_created_at ON tools(created_at DESC);

-- =====================================================
-- 工具翻译表 (多语言)
-- =====================================================
CREATE TABLE IF NOT EXISTS tool_translations (
    id SERIAL PRIMARY KEY,
    tool_id INTEGER REFERENCES tools(id) ON DELETE CASCADE,
    locale VARCHAR(10) NOT NULL CHECK (locale IN ('en', 'zh', 'ja', 'ko')),
    name VARCHAR(255) NOT NULL,
    description TEXT,
    tutorial_markdown TEXT,
    installation_guide TEXT,
    tags VARCHAR(500)[],
    created_at TIMESTAMP WITH TIME ZONE DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP WITH TIME ZONE DEFAULT CURRENT_TIMESTAMP,
    UNIQUE(tool_id, locale)
);

-- 翻译索引
CREATE INDEX idx_tool_translations_tool ON tool_translations(tool_id);
CREATE INDEX idx_tool_translations_locale ON tool_translations(locale);

-- =====================================================
-- 工具向量表 (RAG 向量存储)
-- =====================================================
CREATE TABLE IF NOT EXISTS tool_vectors (
    id SERIAL PRIMARY KEY,
    tool_id INTEGER REFERENCES tools(id) ON DELETE CASCADE,
    vector vector(1536), -- OpenAI ada-002 dimension, 可调整
    summary_text TEXT, -- 用于可视化的摘要
    embedding_model VARCHAR(50) DEFAULT 'text-embedding-ada-002',
    created_at TIMESTAMP WITH TIME ZONE DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP WITH TIME ZONE DEFAULT CURRENT_TIMESTAMP,
    UNIQUE(tool_id)
);

-- 向量索引 (使用 HNSW 索引加速相似度搜索)
CREATE INDEX idx_tool_vectors_vector ON tool_vectors USING hnsw (vector vector_cosine_ops);

-- =====================================================
-- 评论表
-- =====================================================
CREATE TABLE IF NOT EXISTS comments (
    id SERIAL PRIMARY KEY,
    tool_id INTEGER REFERENCES tools(id) ON DELETE CASCADE,
    user_id INTEGER REFERENCES users(id) ON DELETE CASCADE,
    parent_id INTEGER REFERENCES comments(id) ON DELETE CASCADE,
    rating INTEGER CHECK (rating >= 1 AND rating <= 5),
    content TEXT NOT NULL,
    is_edited BOOLEAN DEFAULT FALSE,
    is_pinned BOOLEAN DEFAULT FALSE,
    is_deleted BOOLEAN DEFAULT FALSE,
    deleted_at TIMESTAMP WITH TIME ZONE,
    created_at TIMESTAMP WITH TIME ZONE DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP WITH TIME ZONE DEFAULT CURRENT_TIMESTAMP
);

-- 评论索引
CREATE INDEX idx_comments_tool ON comments(tool_id);
CREATE INDEX idx_comments_user ON comments(user_id);
CREATE INDEX idx_comments_parent ON comments(parent_id);
CREATE INDEX idx_comments_created_at ON comments(created_at DESC);

-- =====================================================
-- 爬虫任务日志表
-- =====================================================
CREATE TABLE IF NOT EXISTS crawler_logs (
    id SERIAL PRIMARY KEY,
    tool_id INTEGER REFERENCES tools(id) ON DELETE CASCADE,
    task_type VARCHAR(50) NOT NULL, -- 'github_stars', 'version_check', 'page_monitor'
    status VARCHAR(20) DEFAULT 'running' CHECK (status IN ('running', 'success', 'failed')),
    details JSONB,
    error_message TEXT,
    started_at TIMESTAMP WITH TIME ZONE DEFAULT CURRENT_TIMESTAMP,
    completed_at TIMESTAMP WITH TIME ZONE
);

-- =====================================================
-- AI 推荐缓存表
-- =====================================================
CREATE TABLE IF NOT EXISTS recommendation_cache (
    id SERIAL PRIMARY KEY,
    query_text TEXT NOT NULL,
    results JSONB NOT NULL,
    model_used VARCHAR(50),
    expires_at TIMESTAMP WITH TIME ZONE,
    created_at TIMESTAMP WITH TIME ZONE DEFAULT CURRENT_TIMESTAMP
);

CREATE INDEX idx_recommendation_cache_query ON recommendation_cache(query_text);
CREATE INDEX idx_recommendation_cache_expires ON recommendation_cache(expires_at);

-- =====================================================
-- 初始分类数据 (示例)
-- =====================================================
INSERT INTO categories (parent_id, name_en, name_zh, slug, icon, sort_order) VALUES
(NULL, 'Systems', '系统', 'systems', 'server', 1),
(NULL, 'Programming Languages', '编程语言', 'programming-languages', 'code', 2),
(NULL, 'AI & Machine Learning', '人工智能与机器学习', 'ai-ml', 'brain', 3),
(NULL, 'Security', '安全', 'security', 'shield', 4),
(NULL, 'DevOps', 'DevOps', 'devops', 'deploy', 5),
(NULL, 'Data Science', '数据科学', 'data-science', 'database', 6)
ON CONFLICT (slug) DO NOTHING;

-- 子分类示例
INSERT INTO categories (parent_id, name_en, name_zh, slug, icon, sort_order)
SELECT id, 'Distributed Systems', '分布式系统', 'distributed-systems', 'network', 1
FROM categories WHERE slug = 'systems'
ON CONFLICT (slug) DO NOTHING;

-- =====================================================
-- 管理员用户 (密码: admin123, 使用 bcrypt)
-- 默认管理员账号: admin@research-tools.dev / admin123
-- =====================================================
INSERT INTO users (email, username, password_hash, role)
VALUES ('admin@research-tools.dev', 'admin', '$2b$12$LQv3c1yqBWVHxkd0LHAkCOYz6TtxMQJqhN8/LewY5GyYzpLhJ3K7i', 'admin')
ON CONFLICT (email) DO NOTHING;

-- =====================================================
-- 视图：工具评分统计
-- =====================================================
CREATE OR REPLACE VIEW tool_stats AS
SELECT
    t.id,
    t.github_stars,
    t.view_count,
    t.download_count,
    t.rating_count,
    t.rating_sum,
    CASE
        WHEN t.rating_count > 0
        THEN ROUND(t.rating_sum::numeric / t.rating_count, 2)
        ELSE 0
    END AS avg_rating,
    CASE
        WHEN t.rating_count > 0
        THEN ROUND(
            (t.rating_sum::numeric / t.rating_count) * 0.3 +
            (LOG(GREATEST(t.github_stars, 1)) * 0.3) +
            (LOG(GREATEST(t.view_count, 1)) * 0.2) +
            (EXTRACT(EPOCH FROM (CURRENT_TIMESTAMP - t.updated_at)) / 864000000) * 0.2
        , 2)
        ELSE 0
    END AS weighted_score
FROM tools t
WHERE t.status = 'approved';

-- =====================================================
-- 函数：自动更新 updated_at
-- =====================================================
CREATE OR REPLACE FUNCTION update_updated_at_column()
RETURNS TRIGGER AS $$
BEGIN
    NEW.updated_at = CURRENT_TIMESTAMP;
    RETURN NEW;
END;
$$ language 'plpgsql';

-- 触发器
CREATE TRIGGER update_tools_updated_at BEFORE UPDATE ON tools
    FOR EACH ROW EXECUTE FUNCTION update_updated_at_column();

CREATE TRIGGER update_users_updated_at BEFORE UPDATE ON users
    FOR EACH ROW EXECUTE FUNCTION update_updated_at_column();

CREATE TRIGGER update_categories_updated_at BEFORE UPDATE ON categories
    FOR EACH ROW EXECUTE FUNCTION update_updated_at_column();
