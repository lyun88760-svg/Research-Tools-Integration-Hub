import { defineConfig } from '@playwright/test';

const apiBaseUrl = process.env.NEXT_PUBLIC_API_URL || 'http://127.0.0.1:8001';

export default defineConfig({
  testDir: './e2e',
  outputDir: './.pw-test-results',
  timeout: 30_000,
  expect: {
    timeout: 5_000,
  },
  use: {
    baseURL: 'http://127.0.0.1:3000',
    browserName: 'chromium',
    channel: 'msedge',
    trace: 'on-first-retry',
  },
  webServer: process.env.PLAYWRIGHT_SKIP_WEB_SERVER === '1'
    ? undefined
    : [
        {
          command: 'node tests/mock-api-server.mjs',
          url: apiBaseUrl,
          reuseExistingServer: false,
          timeout: 30_000,
          cwd: '.',
          env: {
            PORT: '8001',
          },
        },
        {
          command: 'npm run dev -- --hostname 127.0.0.1 --port 3000',
          url: 'http://127.0.0.1:3000',
          reuseExistingServer: false,
          timeout: 60_000,
          cwd: '.',
          env: {
            NEXT_PUBLIC_API_URL: apiBaseUrl,
            NEXT_PUBLIC_BASE_URL: 'http://127.0.0.1:3000',
          },
        },
      ],
});
