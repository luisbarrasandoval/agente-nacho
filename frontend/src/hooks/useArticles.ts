import { useState, useEffect, useCallback } from 'react'
import { getArticles, type ArticleSummary, type NewsListResponse } from '../api/articles'

interface UseArticlesParams {
  category?: string
  page?: number
  per_page?: number
  search?: string
}

interface UseArticlesResult {
  articles: ArticleSummary[]
  total: number
  totalPages: number
  currentPage: number
  isLoading: boolean
  error: string | null
  refetch: () => void
}

export function useArticles(params: UseArticlesParams = {}): UseArticlesResult {
  const [articles, setArticles] = useState<ArticleSummary[]>([])
  const [total, setTotal] = useState(0)
  const [totalPages, setTotalPages] = useState(0)
  const [isLoading, setIsLoading] = useState(true)
  const [error, setError] = useState<string | null>(null)

  const fetchData = useCallback(async () => {
    setIsLoading(true)
    setError(null)
    try {
      const data: NewsListResponse = await getArticles(params)
      setArticles(data.articles)
      setTotal(data.total)
      setTotalPages(data.total_pages)
    } catch (e) {
      setError(e instanceof Error ? e.message : 'Error loading articles')
    } finally {
      setIsLoading(false)
    }
  }, [params.category, params.page, params.per_page, params.search])

  useEffect(() => {
    fetchData()
  }, [fetchData])

  return {
    articles,
    total,
    totalPages,
    currentPage: params.page || 1,
    isLoading,
    error,
    refetch: fetchData,
  }
}
