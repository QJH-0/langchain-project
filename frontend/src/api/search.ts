import apiClient from './client'

export interface SearchResult {
  id: string
  type: 'blog' | 'project' | 'news'
  title: string
  description: string
  url: string
  score: number
  highlight?: {
    title?: string
    description?: string
  }
}

export interface SearchResponse {
  items: SearchResult[]
  total: number
  page: number
  page_size: number
  query: string
}

export const searchApi = {
  // 搜索
  search: (params: {
    query: string
    page?: number
    page_size?: number
    type?: 'blog' | 'project' | 'news' | 'all'
  }) => {
    return apiClient.get<SearchResponse>('/search', { params })
  },

  // 获取搜索建议
  getSuggestions: (query: string) => {
    return apiClient.get<string[]>('/search/suggestions', { params: { query } })
  }
}
