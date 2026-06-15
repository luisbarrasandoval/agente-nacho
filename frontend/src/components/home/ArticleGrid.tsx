import type { ReactNode } from 'react'
import './ArticleGrid.css'

interface ArticleGridProps {
  children: ReactNode
}

export default function ArticleGrid({ children }: ArticleGridProps) {
  return <div className="article-grid">{children}</div>
}
