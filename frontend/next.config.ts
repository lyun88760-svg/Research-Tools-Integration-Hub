import type { NextConfig } from "next";
import { withSentryConfig } from "@sentry/nextjs";

const nextConfig: NextConfig = {
  // 生产环境开启 strict mode 帮助发现 React 问题
  reactStrictMode: true,
};

const sentryConfig = withSentryConfig(nextConfig, {
  // 上传 source maps 到 Sentry（需要设置 SENTRY_AUTH_TOKEN 环境变量）
  // org 和 project 从环境变量 SENTRY_ORG / SENTRY_PROJECT 读取
  widenClientFileUpload: true,
});

export default sentryConfig;
