import apiClient from './client'

export interface Blog {
  id: string
  title: string
  slug: string
  content: string
  excerpt: string
  cover_image?: string
  author_id: string
  author_name: string
  category_id?: string
  category_name?: string
  tags: string[]
  status: 'draft' | 'published' | 'archived'
  view_count: number
  reading_time: number
  published_at?: string
  created_at: string
  updated_at: string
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
  getRelated: (blogId: string, limit: number = 3) => {
    return apiClient.get<Blog[]>(`/blogs/${blogId}/related`, { params: { limit } })
  }
}
