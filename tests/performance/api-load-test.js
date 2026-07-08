import http from 'k6/http';
import { check, sleep } from 'k6';
import { Rate } from 'k6/metrics';

// 自定义指标
const errorRate = new Rate('errors');

// 测试配置
export const options = {
  stages: [
    { duration: '2m', target: 10 },   // 2 分钟内逐步增加到 10 用户
    { duration: '5m', target: 10 },   // 维持 10 用户 5 分钟
    { duration: '2m', target: 50 },   // 2 分钟内增加到 50 用户
    { duration: '5m', target: 50 },   // 维持 50 用户 5 分钟
    { duration: '2m', target: 100 },  // 2 分钟内增加到 100 用户
    { duration: '5m', target: 100 },  // 维持 100 用户 5 分钟
    { duration: '2m', target: 0 },    // 2 分钟内降到 0
  ],
  thresholds: {
    http_req_duration: ['p(95)<500', 'p(99)<1000'], // P95 < 500ms, P99 < 1000ms
    http_req_failed: ['rate<0.05'], // 错误率 < 5%
    errors: ['rate<0.05'],
  },
};

const BASE_URL = __ENV.API_URL || 'http://localhost:8000';

export function setup() {
  // 登录获取 token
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
  return { token };
}

export default function (data) {
  const headers = {
    'Content-Type': 'application/json',
    'Authorization': `Bearer ${data.token}`,
  };

  // 测试健康检查端点
  let healthRes = http.get(`${BASE_URL}/health`);
  check(healthRes, {
    'health check status 200': (r) => r.status === 200,
  }) || errorRate.add(1);

  sleep(1);

  // 测试博客列表 API
  let blogsRes = http.get(`${BASE_URL}/api/v1/blogs?page=1&page_size=10`, { headers });
  check(blogsRes, {
    'blogs list status 200': (r) => r.status === 200,
    'blogs list has data': (r) => r.json('items') !== undefined,
  }) || errorRate.add(1);

  sleep(1);

  // 测试项目列表 API
  let projectsRes = http.get(`${BASE_URL}/api/v1/projects?page=1&page_size=10`, { headers });
  check(projectsRes, {
    'projects list status 200': (r) => r.status === 200,
    'projects list has data': (r) => r.json('items') !== undefined,
  }) || errorRate.add(1);

  sleep(1);

  // 测试搜索 API
  let searchRes = http.get(`${BASE_URL}/api/v1/search?q=test&page=1&page_size=10`, { headers });
  check(searchRes, {
    'search status 200': (r) => r.status === 200,
  }) || errorRate.add(1);

  sleep(2);
}

export function teardown(data) {
  // 清理操作
}
