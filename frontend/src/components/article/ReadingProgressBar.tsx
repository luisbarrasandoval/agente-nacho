import { useState, useEffect } from 'react'

export default function ReadingProgressBar() {
  const [progress, setProgress] = useState(0)

  useEffect(() => {
    const handleScroll = () => {
      const articleEl = document.getElementById('article-content')
      if (!articleEl) return
      const rect = articleEl.getBoundingClientRect()
      const articleHeight = articleEl.offsetHeight
      const viewportHeight = window.innerHeight
      const scrolled = -rect.top + viewportHeight
      const pct = Math.min(100, Math.max(0, (scrolled / articleHeight) * 100))
      setProgress(pct)
    }
    window.addEventListener('scroll', handleScroll, { passive: true })
    return () => window.removeEventListener('scroll', handleScroll)
  }, [])

  return <div className="reading-progress" style={{ width: `${progress}%` }} />
}
