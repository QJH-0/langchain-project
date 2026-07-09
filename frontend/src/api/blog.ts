import apiClient from './client'

export interface Blog {
  id: number
  title: string
  slug: string
  summary?: string
  content: string
  category_id?: number
  category_name?: string
  tags: string[]
  cover_url?: string
  status: 'draft' | 'published' | 'archived'
  visible: boolean
  view_count: number
  reading_time: number
  seo_title?: string
  seo_description?: string
  published_at?: string
  created_by?: number
  created_at?: string
  updated_at?: string
}

export interface BlogListResponse {
  items: Blog[]
  total: number
  page: number
  page_size: number
}

export const blogApi = {
  // 获取博客列表
  getList: (params?: {
    page?: number
    page_size?: number
    category_id?: string
    tag?: string
    status?: string
  }) => {
    return apiClient.get<BlogListResponse>('/blogs', { params })
  },

  // 获取博客详情
  getDetail: (slug: string) => {
    return apiClient.get<Blog>(`/blogs/${slug}`)
  },

  // 获取热门博客
  getPopular: (limit: number = 5) => {
    return apiClient.get<Blog[]>('/blogs/popular', { params: { limit } })
  },

  // 获取最新博客
  getLatest: (limit: number = 5) => {
    return apiClient.get<Blog[]>('/blogs/latest', { params: { limit } })
  },

  // 获取相关博客
  getRelated: (blogId: number, limit: number = 3) => {
    return apiClient.get<Blog[]>(`/blogs/${blogId}/related`, { params: { limit } })
  }
}
