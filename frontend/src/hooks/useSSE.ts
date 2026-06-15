import { useState, useRef, useCallback } from 'react'
import { generateArticleSSE, type SSEEvent } from '../api/news'

interface UseSSEResult {
  isGenerating: boolean
  statusLog: string[]
  partialText: string
  finalArticle: string | null
  error: string | null
  startGeneration: (topic: string, requirements: string) => Promise<void>
  reset: () => void
}

export function useSSE(): UseSSEResult {
  const [isGenerating, setIsGenerating] = useState(false)
  const [statusLog, setStatusLog] = useState<string[]>([])
  const [partialText, setPartialText] = useState('')
  const [finalArticle, setFinalArticle] = useState<string | null>(null)
  const [error, setError] = useState<string | null>(null)
  const abortRef = useRef<AbortController | null>(null)

  const startGeneration = useCallback(async (topic: string, requirements: string) => {
    setIsGenerating(true)
    setStatusLog([])
    setPartialText('')
    setFinalArticle(null)
    setError(null)

    const controller = new AbortController()
    abortRef.current = controller

    try {
      for await (const event of generateArticleSSE(topic, requirements, controller.signal)) {
        switch (event.type) {
          case 'status':
            setStatusLog(prev => [...prev, event.data])
            break
          case 'partial':
            setPartialText(prev => prev + event.data)
            break
          case 'final':
            setFinalArticle(event.data)
            break
          case 'error':
            setError(event.data)
            break
          case 'source':
            // Sources are informational, shown in status
            break
          case 'done':
            break
        }
      }
    } catch (e: any) {
      if (e.name !== 'AbortError') {
        setError(e.message || 'Generation failed')
      }
    } finally {
      setIsGenerating(false)
    }
  }, [])

  const reset = useCallback(() => {
    setStatusLog([])
    setPartialText('')
    setFinalArticle(null)
    setError(null)
    if (abortRef.current) abortRef.current.abort()
  }, [])

  return { isGenerating, statusLog, partialText, finalArticle, error, startGeneration, reset }
}
