import { apiGet, apiPost } from './client'

export interface ArticleSummary {
  id: number
  title: string
  summary: string
  category: string
  image_url: string
  author: string
  published_at: string
  read_time: number
  is_featured: boolean
}

export interface ArticleFull extends ArticleSummary {
  content: string
  sources: Array<{ title: string; url: string }>
  created_at: string
}

export interface NewsListResponse {
  articles: ArticleSummary[]
  total: number
  page: number
  per_page: number
  total_pages: number
}

export interface TrendingArticle {
  id: number
  title: string
  read_time: number
  published_at: string
  category: string
}

export function getArticles(params: {
  category?: string
  page?: number
  per_page?: number
  search?: string
}): Promise<NewsListResponse> {
  const searchParams = new URLSearchParams()
  if (params.category) searchParams.set('category', params.category)
  if (params.page) searchParams.set('page', String(params.page))
  if (params.per_page) searchParams.set('per_page', String(params.per_page))
  if (params.search) searchParams.set('search', params.search)
  const qs = searchParams.toString()
  return apiGet(`/news${qs ? '?' + qs : ''}`)
}

export function getArticle(id: number): Promise<ArticleFull> {
  return apiGet(`/news/${id}`)
}

export function getTrending(limit = 5): Promise<TrendingArticle[]> {
  return apiGet(`/news/trending?limit=${limit}`)
}

export function createArticle(data: Partial<ArticleFull>): Promise<ArticleFull> {
  return apiPost('/news', data)
}

export function getCategories(): Promise<string[]> {
  return apiGet('/categories')
}
