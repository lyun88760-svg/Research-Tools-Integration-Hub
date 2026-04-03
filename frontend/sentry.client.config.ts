/*
 * Sentry Client Configuration
 * Frontend 错误追踪 - 客户端初始化
 * https://docs.sentry.io/platforms/javascript/nextjs/
 *
 * 注意: @sentry/nextjs v10 通过 webpack 插件自动插桩，无需手动添加集成。
 * 此文件仅用于配置 DSN、环境和采样率。
 */

import * as Sentry from "@sentry/nextjs";

Sentry.init({
  // DSN 从环境变量 NEXT_PUBLIC_SENTRY_DSN 获取
  // 必须以 NEXT_PUBLIC_ 开头才能在客户端代码中访问
  dsn: process.env.NEXT_PUBLIC_SENTRY_DSN || "",

  // 环境
  environment: process.env.NEXT_PUBLIC_SENTRY_ENVIRONMENT || "development",

  // 采样率 (traces/sample transactions)
  tracesSampleRate: 0.1, // 10% 的页面加载和导航会被追踪

  // 不上报 PII（个人信息）
  sendDefaultPii: false,

  // 忽略部分错误
  ignoreErrors: [
    // 浏览器扩展脚本错误
    "Extension context invalidated",
    // 网络错误（通常不需要上报）
    "net::ERR_",
    // 用户主动取消的请求
    "AbortError",
    // 常见的第三方脚本错误
    "Non-Error promise rejection captured",
  ],

  // 自定义过滤器
  beforeSend(event) {
    // 过滤掉某些敏感路径
    if (event.request?.url) {
      const url = new URL(event.request.url);
      if (url.pathname.startsWith("/api/health")) {
        return null;
      }
    }
    return event;
  },

  // 开启 Debug 模式（仅开发使用）
  debug: false,
});

console.log(
  "[Sentry] Client initialized, DSN:",
  process.env.NEXT_PUBLIC_SENTRY_DSN ? "configured" : "not configured"
);
