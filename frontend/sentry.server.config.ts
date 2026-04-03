/*
 * Sentry Server Configuration
 * Frontend 错误追踪 - 服务端初始化
 * https://docs.sentry.io/platforms/javascript/nextjs/
 *
 * 注意: @sentry/nextjs v10 通过 webpack 插件自动插桩 API 路由和 Server Components。
 * 此文件仅用于配置 DSN、环境和采样率。
 */

import * as Sentry from "@sentry/nextjs";

Sentry.init({
  // DSN 从环境变量 SENTRY_DSN 获取（服务端使用，不带 NEXT_PUBLIC_ 前缀）
  dsn: process.env.SENTRY_DSN || "",

  // 环境
  environment:
    process.env.SENTRY_ENVIRONMENT ||
    process.env.NEXT_PUBLIC_SENTRY_ENVIRONMENT ||
    "development",

  // 采样率
  tracesSampleRate: 0.1,

  // 不上报 PII
  sendDefaultPii: false,

  // 忽略错误
  ignoreErrors: [
    "Extension context invalidated",
    "net::ERR_",
    "AbortError",
  ],

  // 调试模式
  debug: false,
});

console.log(
  "[Sentry] Server initialized, DSN:",
  process.env.SENTRY_DSN ? "configured" : "not configured"
);
