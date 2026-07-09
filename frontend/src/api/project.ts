import apiClient from './client'

export interface Project {
  id: number
  title: string
  slug: string
  description: string
  content?: string
  tech_stack: string[]
  github_url?: string
  demo_url?: string
  cover_url?: string
  status: 'draft' | 'published' | 'archived'
  visible: boolean
  featured: boolean
  order_index: number
  stars: number
  start_date?: string
  end_date?: string
  published_at?: string
  created_at?: string
  updated_at?: string
}

export interface ProjectListResponse {
  items: Project[]
  total: number
  page: number
  page_size: number
}

export const projectApi = {
  // 获取项目列表
  getList: (params?: {
    page?: number
    page_size?: number
    tech_stack?: string
    is_featured?: boolean
  }) => {
    return apiClient.get<ProjectListResponse>('/projects', { params })
  },

  // 获取项目详情
  getDetail: (slug: string) => {
    return apiClient.get<Project>(`/projects/${slug}`)
  },

  // 获取精选项目
  getFeatured: (limit: number = 6) => {
    return apiClient.get<Project[]>('/projects/featured', { params: { limit } })
  }
}
