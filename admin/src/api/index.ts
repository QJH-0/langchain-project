/** Admin API 模块 — 封装所有后台管理 API 调用 */

import request from '@/utils/request'

// ==================== 认证 ====================
export const authApi = {
  login: (data: { username: string; password: string }) =>
    request.post('/auth/login', data),
  getMe: () => request.get('/auth/me'),
  logout: () => request.post('/auth/logout'),
  refresh: (refreshToken: string) =>
    request.post('/auth/refresh', { refresh_token: refreshToken }),
}

// ==================== 博客 ====================
export const blogApi = {
  list: (params?: any) => request.get('/blogs', { params }),
  detail: (slug: string) => request.get(`/blogs/${slug}`),
  create: (data: any) => request.post('/blogs', data),
  update: (id: number, data: any) => request.put(`/blogs/${id}`, data),
  delete: (id: number) => request.delete(`/blogs/${id}`),
  updateStatus: (id: number, status: string) =>
    request.patch(`/blogs/${id}/status`, { status }),
}

// ==================== 项目 ====================
export const projectApi = {
  list: (params?: any) => request.get('/projects', { params }),
  detail: (slug: string) => request.get(`/projects/${slug}`),
  create: (data: any) => request.post('/projects', data),
  update: (id: number, data: any) => request.put(`/projects/${id}`, data),
  delete: (id: number) => request.delete(`/projects/${id}`),
}

// ==================== 分类 ====================
export const categoryApi = {
  list: (params?: any) => request.get('/categories', { params }),
  detail: (idOrSlug: string) => request.get(`/categories/${idOrSlug}`),
  create: (data: any) => request.post('/categories', data),
  update: (id: number, data: any) => request.put(`/categories/${id}`, data),
  delete: (id: number) => request.delete(`/categories/${id}`),
}

// ==================== 标签 ====================
export const tagApi = {
  list: (params?: any) => request.get('/tags', { params }),
  popular: (limit?: number) => request.get('/tags/popular', { params: { limit } }),
  create: (data: any) => request.post('/tags', data),
  delete: (id: number) => request.delete(`/tags/${id}`),
}

// ==================== 新闻采集 ====================
export const newsApi = {
  // 数据源
  listSources: (params?: any) => request.get('/news/sources', { params }),
  createSource: (data: any) => request.post('/news/sources', data),
  updateSource: (id: number, data: any) => request.put(`/news/sources/${id}`, data),
  deleteSource: (id: number) => request.delete(`/news/sources/${id}`),
  triggerCrawl: (id: number) => request.post(`/news/sources/${id}/crawl`),

  // 文章
  listArticles: (params?: any) => request.get('/news/articles', { params }),
  getArticle: (id: number) => request.get(`/news/articles/${id}`),
  triggerProcess: (id: number) => request.post(`/news/articles/${id}/process`),
  publishArticle: (id: number) => request.post(`/news/articles/${id}/publish`),
}

// ==================== AI 处理 ====================
export const aiApi = {
  // 模型配置
  listModels: (params?: any) => request.get('/ai/models', { params }),
  createModel: (data: any) => request.post('/ai/models', data),
  updateModel: (id: number, data: any) => request.put(`/ai/models/${id}`, data),
  deleteModel: (id: number) => request.delete(`/ai/models/${id}`),

  // Prompt 模板
  listPrompts: (params?: any) => request.get('/ai/prompts', { params }),
  createPrompt: (data: any) => request.post('/ai/prompts', data),
  updatePrompt: (id: number, data: any) => request.put(`/ai/prompts/${id}`, data),
  renderPrompt: (id: number, variables: any) =>
    request.post(`/ai/prompts/${id}/render`, { variables }),

  // 内容生成和审核
  generate: (data: any) => request.post('/ai/generate', data),
  review: (data: any) => request.post('/ai/review', data),
}

// ==================== 工作流 ====================
export const workflowApi = {
  list: (params?: any) => request.get('/workflows', { params }),
  detail: (id: number) => request.get(`/workflows/${id}`),
  create: (data: any) => request.post('/workflows', data),
  update: (id: number, data: any) => request.put(`/workflows/${id}`, data),
  delete: (id: number) => request.delete(`/workflows/${id}`),
  trigger: (id: number, data: any) => request.post(`/workflows/${id}/trigger`, data),
  control: (id: number, data: any) => request.post(`/workflows/${id}/control`, data),
  executions: (id: number, params?: any) =>
    request.get(`/workflows/${id}/executions`, { params }),
  executionDetail: (id: number) => request.get(`/workflows/executions/${id}`),
  templates: () => request.get('/workflows/templates'),
}

// ==================== MCP ====================
export const mcpApi = {
  // Server 管理
  listServers: (params?: any) => request.get('/mcp/servers', { params }),
  getServer: (id: number) => request.get(`/mcp/servers/${id}`),
  createServer: (data: any) => request.post('/mcp/servers', data),
  updateServer: (id: number, data: any) => request.put(`/mcp/servers/${id}`, data),
  deleteServer: (id: number) => request.delete(`/mcp/servers/${id}`),
  enableServer: (id: number) => request.post(`/mcp/servers/${id}/enable`),
  disableServer: (id: number) => request.post(`/mcp/servers/${id}/disable`),
  connectServer: (id: number) => request.post(`/mcp/servers/${id}/connect`),
  disconnectServer: (id: number) => request.post(`/mcp/servers/${id}/disconnect`),
  reconnectServer: (id: number) => request.post(`/mcp/servers/${id}/reconnect`),
  getServerStatus: (id: number) => request.get(`/mcp/servers/${id}/status`),

  // 工具管理
  listServerTools: (id: number, params?: any) =>
    request.get(`/mcp/servers/${id}/tools`, { params }),
  discoverTools: (id: number) => request.post(`/mcp/servers/${id}/tools/discover`),
  callTool: (data: any) => request.post('/mcp/tools/call', data),

  // 日志
  listLogs: (params?: any) => request.get('/mcp/logs', { params }),
  getLog: (id: number) => request.get(`/mcp/logs/${id}`),

  // JSON 配置导入/导出
  importServers: (data: any) => request.post('/mcp/import', data),
  importServersFile: (file: File) => {
    const formData = new FormData()
    formData.append('file', file)
    return request.post('/mcp/import/file', formData, {
      headers: { 'Content-Type': 'multipart/form-data' },
    })
  },
  exportServers: () => request.get('/mcp/export'),
}

// ==================== 搜索 ====================
export const searchApi = {
  search: (params: any) => request.get('/search', { params }),
  suggestions: (params: any) => request.get('/search/suggestions', { params }),
}

// ==================== 系统 ====================
export const systemApi = {
  health: () => request.get('/health', { baseURL: '' }),
}

export default {
  authApi,
  blogApi,
  projectApi,
  categoryApi,
  tagApi,
  newsApi,
  aiApi,
  workflowApi,
  mcpApi,
  searchApi,
  systemApi,
}
