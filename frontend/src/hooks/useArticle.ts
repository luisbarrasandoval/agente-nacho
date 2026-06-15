import { useState, useEffect } from 'react'
import { getArticle, type ArticleFull } from '../api/articles'

interface UseArticleResult {
  article: ArticleFull | null
  isLoading: boolean
  error: string | null
}

export function useArticle(id: number): UseArticleResult {
  const [article, setArticle] = useState<ArticleFull | null>(null)
  const [isLoading, setIsLoading] = useState(true)
  const [error, setError] = useState<string | null>(null)

  useEffect(() => {
    setIsLoading(true)
    setError(null)
    getArticle(id)
      .then(setArticle)
      .catch(e => setError(e instanceof Error ? e.message : 'Not found'))
      .finally(() => setIsLoading(false))
  }, [id])

  return { article, isLoading, error }
}
