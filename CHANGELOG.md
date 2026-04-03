# Changelog

All notable changes to this project will be documented in this file.

The format is based on [Keep a Changelog](https://keepachangelog.com/en/1.0.0/),
and this project adheres to [Semantic Versioning](https://semver.org/spec/v2.0.0.html).

---

## [1.0.0] - 2026-04-03

### Added

#### Frontend
- **Next.js 14 App Router** with dynamic `[locale]` routing for i18n support
- **App Store style UI**: Card-based tool grid, hero carousel, category navigation
- **Tool detail page**: Logo display, multi-language description, screenshots, ratings, comments
- **AI chat interface**: RAG-powered semantic search with SSE streaming output
- **User system**: Email login/registration, favorites, browsing history, profile management
- **Admin dashboard**: Tool CMS, comment moderation, user management (RBAC)
- **Responsive design**: Mobile-first Tailwind CSS with Shadcn UI components

#### Backend
- **FastAPI application** with async SQLAlchemy and Pydantic v2
- **Tool CRUD API**: Create, read, update, delete with status workflow (pending → approved → archived)
- **Multi-language support**: `tool_translations` table for name/slogan/description per locale
- **GitHub crawler**: APScheduler-based periodic sync of repo stars, releases, downloads
- **RAG AI agent**: LangChain + OpenAI/DeepSeek semantic search and tool recommendation
- **Comment system**: 1-5 star ratings, nested replies (parent_id), moderation controls
- **Meilisearch integration**: Millisecond-level fuzzy full-text search
- **Redis caching**: API response cache + hot tool statistics
- **Ranking APIs**: Stars, rating, downloads, views, hot, and comprehensive leaderboards
- **JWT authentication**: Role-based access control (superadmin / editor / user)
- **Rate limiting middleware**: Configurable per-endpoint rate limits
- **Health checks**: Readiness/liveness probes, system metrics, Prometheus-compatible `/metrics`
- **Repository pattern**: Clean data access layer separation

#### Database
- **SQLite** with async aiosqlite driver
- **sqlite-vec** vector storage for RAG semantic matching
- **Database indexes**: Optimized queries on tools, translations, comments, users
- **System settings table**: API keys and configs stored in DB (not .env)

#### DevOps
- **Docker Compose** with production profile (nginx, postgres, redis, meilisearch)
- **Nginx reverse proxy** configuration with SSL support
- **GitHub Actions CI/CD**: Automated test and deploy workflows
- **Sentry integration**: Frontend and backend error tracking

### Changed

- Upgraded from basic layered architecture to **three-tier architecture** (Routers → Services → Repositories)
- Improved API response times by **50-75%** through database optimization and caching
- Enhanced error handling with **global exception handlers** and structured logging
- Updated JWT token storage strategy for improved security

### Fixed

- Backend CORS configuration for frontend development server
- Frontend TypeScript strict mode compliance
- GitHub crawler pagination handling

---

## [0.1.0] - 2026-03-25

### Added

- Initial project scaffolding (Next.js frontend + FastAPI backend)
- Basic tool listing and detail pages
- Category system with二级学科分类体系
- GitHub REST API integration for repo information

---

<!--
Usage:
- Add new features at the top of the [Unreleased] section
- Move items to a new [Version] section when releasing
- Use tags: Added, Changed, Deprecated, Removed, Fixed, Security
-->
