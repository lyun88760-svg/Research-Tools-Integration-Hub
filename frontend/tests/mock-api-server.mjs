import http from 'node:http';

const port = Number(process.env.PORT || '8001');

const tool = {
  id: 1,
  category_id: 1,
  github_repo: 'example/research-assistant',
  official_url: 'https://example.com/research-assistant',
  logo_url: 'https://example.com/logo.png',
  current_version: '1.0.0',
  github_stars: 321,
  github_forks: 42,
  view_count: 999,
  rating_avg: 4.8,
  status: 'approved',
  name: 'Research Assistant',
  name_en: 'Research Assistant',
  name_zh: '科研助手',
  description: 'A platform for organizing literature and research workflows.',
  description_en: 'A platform for organizing literature and research workflows.',
  description_zh: '用于整理文献与科研工作流的平台。',
  created_at: '2026-04-01T00:00:00Z',
  updated_at: '2026-04-08T00:00:00Z',
};

const literatureReference = {
  id: 11,
  tool_id: 1,
  title: 'Attention Is All You Need',
  authors: 'Ashish Vaswani, Noam Shazeer, Niki Parmar',
  year: 2017,
  venue: 'NeurIPS',
  doi: '10.5555/3295222.3295349',
  url: 'https://arxiv.org/abs/1706.03762',
  abstract: 'We propose a new simple network architecture, the Transformer, based solely on attention mechanisms.',
  tags: JSON.stringify(['transformer', 'attention', 'source:arxiv']),
  created_by: 1,
  created_by_username: 'tester',
  created_at: '2026-04-08T00:00:00Z',
  updated_at: '2026-04-08T00:00:00Z',
};

function sendJson(res, statusCode, payload) {
  res.writeHead(statusCode, {
    'Content-Type': 'application/json; charset=utf-8',
    'Access-Control-Allow-Origin': '*',
    'Access-Control-Allow-Headers': 'Content-Type, Authorization',
    'Access-Control-Allow-Methods': 'GET,POST,PUT,PATCH,DELETE,OPTIONS',
  });
  res.end(JSON.stringify(payload));
}

function readBody(req) {
  return new Promise((resolve) => {
    const chunks = [];
    req.on('data', (chunk) => chunks.push(chunk));
    req.on('end', () => {
      const raw = Buffer.concat(chunks).toString('utf8');
      if (!raw) {
        resolve({});
        return;
      }
      try {
        resolve(JSON.parse(raw));
      } catch {
        resolve({});
      }
    });
  });
}

const server = http.createServer(async (req, res) => {
  if (!req.url) {
    sendJson(res, 400, { detail: 'Bad request' });
    return;
  }

  const url = new URL(req.url, `http://${req.headers.host || '127.0.0.1'}`);
  const { pathname } = url;
  const method = req.method || 'GET';

  if (method === 'OPTIONS') {
    sendJson(res, 204, {});
    return;
  }

  if (method === 'GET' && pathname === '/api/tools/1') {
    sendJson(res, 200, tool);
    return;
  }

  if (method === 'GET' && pathname === '/api/tools/1/comments') {
    sendJson(res, 200, { comments: [], total: 0 });
    return;
  }

  if (method === 'GET' && pathname === '/api/tools/1/literature') {
    sendJson(res, 200, { references: [literatureReference], total: 1 });
    return;
  }

  if (method === 'POST' && pathname === '/api/history/1') {
    sendJson(res, 200, { status: 'success', message: 'History recorded' });
    return;
  }

  if (method === 'POST' && pathname === '/api/literature/11/ai-summary') {
    const body = await readBody(req);
    const locale = body.locale === 'en' ? 'en' : 'zh';
    sendJson(res, 200, {
      reference_id: 11,
      locale,
      summary: locale === 'en' ? 'English summary for the literature item.' : '中文概括：这篇文献主要介绍了 Transformer 架构。',
      key_points: locale === 'en' ? ['Attention-only architecture', 'Strong empirical results'] : ['基于注意力机制', '实验效果显著'],
      keywords: locale === 'en' ? ['transformer', 'attention'] : ['Transformer', '注意力'],
      takeaways: locale === 'en' ? ['A good baseline for sequence modeling.'] : ['适合作为序列建模基线。'],
      limitations: locale === 'en' ? ['Requires substantial data and compute.'] : ['需要较多数据与算力。'],
      model_name: 'mock-model',
      generated_at: '2026-04-08T00:00:00Z',
    });
    return;
  }

  if (method === 'POST' && pathname === '/api/tools/1/literature/ai-summary/batch') {
    const body = await readBody(req);
    const locale = body.locale === 'en' ? 'en' : 'zh';
    sendJson(res, 200, {
      locale,
      total: 1,
      processed: 1,
      cached: 0,
      items: [
        {
          reference_id: 11,
          cached: false,
          summary: {
            reference_id: 11,
            locale,
            summary: locale === 'en' ? 'English batch summary.' : '中文批量总结。',
            key_points: locale === 'en' ? ['Batch point'] : ['批量要点'],
            keywords: locale === 'en' ? ['batch'] : ['批量'],
            takeaways: locale === 'en' ? ['Batch takeaway'] : ['批量结论'],
            limitations: locale === 'en' ? ['Batch limitation'] : ['批量限制'],
            model_name: 'mock-model',
            generated_at: '2026-04-08T00:00:00Z',
          },
        },
      ],
    });
    return;
  }

  sendJson(res, 404, { detail: `No mock route for ${method} ${pathname}` });
});

server.listen(port, '127.0.0.1', () => {
  console.log(`Mock API server listening on http://127.0.0.1:${port}`);
});
