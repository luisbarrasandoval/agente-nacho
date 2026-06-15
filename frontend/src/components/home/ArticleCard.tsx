import { useState } from 'react'
import { Link } from 'react-router-dom'
import { type ArticleSummary } from '../../api/articles'
import './ArticleCard.css'

interface ArticleCardProps {
  article: ArticleSummary
}

const CATEGORY_COLORS: Record<string, string> = {
  política: '#C41E3A',
  economia: '#C41E3A',
  tecnologia: '#C41E3A',
  deportes: '#C41E3A',
  internacional: '#C41E3A',
}

export default function ArticleCard({ article }: ArticleCardProps) {
  const [imgError, setImgError] = useState(false)
  const formattedDate = new Date(article.published_at).toLocaleDateString('es-ES', {
    day: 'numeric',
    month: 'long',
    year: 'numeric',
  })

  const showPlaceholder = imgError || !article.image_url
  const categoryColor = CATEGORY_COLORS[article.category?.toLowerCase()] || 'var(--color-accent)'

  return (
    <Link to={`/article/${article.id}`} className="article-card">
      <div className="article-card-image">
        {showPlaceholder ? (
          <div className="article-card-image-fallback" style={{ background: categoryColor }} />
        ) : (
          <img
            src={article.image_url}
            alt={article.title}
            loading="lazy"
            onError={() => setImgError(true)}
          />
        )}
      </div>
      <div className="article-card-body">
        <span className="article-card-category">{article.category}</span>
        <h3 className="article-card-title">{article.title}</h3>
        {article.summary && <p className="article-card-summary">{article.summary}</p>}
        <div className="article-card-meta">
          <span>{article.author}</span>
          <span>{formattedDate}</span>
        </div>
      </div>
    </Link>
  )
}
