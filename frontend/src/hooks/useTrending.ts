import { useState, useEffect } from 'react'
import { getTrending, type TrendingArticle } from '../api/articles'

export function useTrending(limit = 5) {
  const [articles, setArticles] = useState<TrendingArticle[]>([])
  const [isLoading, setIsLoading] = useState(true)

  useEffect(() => {
    getTrending(limit)
      .then(setArticles)
      .catch(() => {})
      .finally(() => setIsLoading(false))
  }, [limit])

  return { articles, isLoading }
}
