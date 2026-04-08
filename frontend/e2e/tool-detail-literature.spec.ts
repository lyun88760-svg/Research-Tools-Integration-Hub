import { expect, test } from '@playwright/test';

test('tool detail page renders literature AI controls and summaries', async ({ page }) => {
  await page.route('**/api/tools/1', async (route) => {
    await route.fulfill({
      status: 200,
      contentType: 'application/json',
      body: JSON.stringify({
        id: 1,
        name: '测试工具',
        name_en: 'Test Tool',
        name_zh: '测试工具',
        description: 'A tool for testing the literature module.',
        description_en: 'A tool for testing the literature module.',
        description_zh: '用于测试文献模块的工具。',
        github_repo: 'example/test-tool',
        github_stars: 1234,
        github_forks: 42,
        rating_avg: 4.8,
        current_version: '1.0.0',
        updated_at: '2026-04-08T00:00:00Z',
      }),
    });
  });

  await page.route('**/api/tools/1/comments**', async (route) => {
    await route.fulfill({
      status: 200,
      contentType: 'application/json',
      body: JSON.stringify({
        comments: [],
        total: 0,
        page: 1,
        limit: 10,
        pages: 0,
      }),
    });
  });

  await page.route('**/api/tools/1/literature**', async (route) => {
    await route.fulfill({
      status: 200,
      contentType: 'application/json',
      body: JSON.stringify({
        references: [
          {
            id: 11,
            title: 'Mock Literature Reference',
            authors: 'Alice, Bob',
            year: 2025,
            venue: 'Mock Journal',
            doi: '10.1000/mock',
            url: 'https://example.com/mock-literature',
            abstract: 'This is a mock literature reference for E2E testing.',
            tags: ['LLM', 'RAG'],
            ai_summaries: {},
            created_by_username: 'tester',
            created_at: '2026-04-08T00:00:00Z',
            updated_at: '2026-04-08T00:00:00Z',
          },
        ],
        total: 1,
      }),
    });
  });

  await page.route('**/api/history/1', async (route) => {
    await route.fulfill({
      status: 200,
      contentType: 'application/json',
      body: JSON.stringify({
        status: 'success',
        message: 'history recorded',
      }),
    });
  });

  await page.route('**/api/literature/11/ai-summary', async (route) => {
    const payload = route.request().postDataJSON() as { locale?: 'zh' | 'en' };
    const locale = payload?.locale ?? 'zh';

    await route.fulfill({
      status: 200,
      contentType: 'application/json',
      body: JSON.stringify(
        locale === 'en'
          ? {
              id: 11,
              locale: 'en',
              summary: 'English summary for the literature item.',
              key_points: ['First English key point'],
              keywords: ['english', 'summary'],
              takeaways: ['English takeaway'],
              limitations: ['English limitation'],
              from_cache: false,
            }
          : {
              id: 11,
              locale: 'zh',
              summary: '中文摘要，用于 E2E 测试。',
              key_points: ['第一条中文要点'],
              keywords: ['中文', '摘要'],
              takeaways: ['中文结论'],
              limitations: ['中文局限'],
              from_cache: false,
            }
      ),
    });
  });

  await page.route('**/api/tools/1/literature/ai-summary/batch', async (route) => {
    await route.fulfill({
      status: 200,
      contentType: 'application/json',
      body: JSON.stringify({
        processed: 1,
        total: 1,
        cached: 0,
        results: [
          {
            id: 11,
            locale: 'zh',
            summary: '中文批量总结。',
            key_points: ['批量中文要点'],
            keywords: ['批量', '中文'],
            takeaways: ['批量结论'],
            limitations: ['批量限制'],
            from_cache: false,
          },
        ],
      }),
    });
  });

  await page.goto('/tools/1');

  await expect(page.getByRole('heading', { name: /绉戠爺鍔╂墜|绉戠爺鍔╂墜/ })).toBeVisible();
  await expect(page.getByRole('button', { name: 'AI 姒傛嫭' })).toBeVisible();
  await expect(page.getByRole('button', { name: '鎵归噺 AI 姒傛嫭' })).toBeVisible();

  await page.getByRole('button', { name: 'English' }).click();
  await page.getByRole('button', { name: 'AI 姒傛嫭' }).click();
  await expect(page.getByText('English summary for the literature item.')).toBeVisible();

  await page.getByRole('button', { name: '涓枃' }).click();
  await page.getByRole('button', { name: '鎵归噺 AI 姒傛嫭' }).click();
  await expect(page.getByText('涓枃鎵归噺鎬荤粨銆?')).toBeVisible();
});
