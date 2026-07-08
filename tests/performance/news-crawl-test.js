import http from 'k6/http';
import { check, sleep } from 'k6';
import { Rate } from 'k6/metrics';

const errorRate = new Rate('errors');

export const options = {
  stages: [
    { duration: '1m', target: 5 },    // 1 分钟内逐步增加到 5 并发采集
    { duration: '5m', target: 5 },    // 维持 5 并发 5 分钟
    { duration: '1m', target: 10 },   // 增加到 10 并发
    { duration: '5m', target: 10 },   // 维持 10 并发 5 分钟
    { duration: '1m', target: 0 },    // 降到 0
  ],
  thresholds: {
    http_req_duration: ['p(95)<10000', 'p(99)<30000'], // 采集允许较长时间
    http_req_failed: ['rate<0.1'], // 错误率 < 10%
    errors: ['rate<0.1'],
  },
};

const BASE_URL = __ENV.API_URL || 'http://localhost:8000';

export function setup() {
  const loginRes = http.post(`${BASE_URL}/api/v1/auth/login`, JSON.stringify({
    username: 'admin',
    password: 'admin123',
  }), {
    headers: { 'Content-Type': 'application/json' },
  });

  check(loginRes, {
    'login successful': (r) => r.status === 200,
  });

  const token = loginRes.json('access_token');
  
  // 创建测试数据源
  const sourceRes = http.post(`${BASE_URL}/api/v1/news/sources`, JSON.stringify({
    name: 'Test RSS Source',
    url: 'https://example.com/feed',
    type: 'rss',
    config: {},
    is_active: true,
  }), {
    headers: {
      'Content-Type': 'application/json',
      'Authorization': `Bearer ${token}`,
    },
  });

  return { token, sourceId: sourceRes.json('id') };
}

export default function (data) {
  const headers = {
    'Content-Type': 'application/json',
    'Authorization': `Bearer ${data.token}`,
  };

  // 触发采集任务
  let crawlRes = http.post(`${BASE_URL}/api/v1/news/crawl`, JSON.stringify({
    source_ids: [data.sourceId],
  }), { headers });

  check(crawlRes, {
    'crawl trigger status 200': (r) => r.status === 200,
    'crawl trigger has task_id': (r) => r.json('task_id') !== undefined,
  }) || errorRate.add(1);

  sleep(10); // 采集间隔
}

export function teardown(data) {
  // 清理测试数据源
  const headers = {
    'Content-Type': 'application/json',
    'Authorization': `Bearer ${data.token}`,
  };

  http.del(`${BASE_URL}/api/v1/news/sources/${data.sourceId}`, null, { headers });
}
