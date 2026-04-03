/*
 * Next.js Instrumentation
 * 用于服务端组件和 API 路由的 Sentry 初始化
 * https://docs.sentry.io/platforms/javascript/guides/nextjs/
 */

// 仅在服务端导入
export async function register() {
  // 导入服务端 Sentry 配置
  // 这确保所有 Server Components 和 API Routes 都被 Sentry 监控
  if (process.env.NODE_ENV === "production" || process.env.SENTRY_ENVIRONMENT) {
    const { init: initServer } = await import("./sentry.server.config");
    // Sentry.init() 在 sentry.server.config.ts 中已自动执行
    console.log("[Instrumentation] Sentry server instrumentation loaded");
  }
}
