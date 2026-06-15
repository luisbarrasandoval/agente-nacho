import { Link } from 'react-router-dom'
import { type ArticleSummary } from '../../api/articles'
import './HeroSection.css'

interface HeroSectionProps {
  article: ArticleSummary
}

export default function HeroSection({ article }: HeroSectionProps) {
  const formattedDate = new Date(article.published_at).toLocaleDateString('es-ES', {
    day: 'numeric',
    month: 'long',
    year: 'numeric',
  })

  return (
    <Link to={`/article/${article.id}`} className="hero-section">
      <div className="hero-text">
        <span className="hero-category">{article.category}</span>
        <h1 className="hero-title">{article.title}</h1>
        <p className="hero-meta">
          <span>{formattedDate}</span>
          <span className="hero-read-time">{article.read_time} min de lectura</span>
        </p>
      </div>
      <div className="hero-image-wrapper">
        {article.image_url ? (
          <img
            src={article.image_url}
            alt={article.title}
            className="hero-image"
          />
        ) : (
          <div className="hero-image-fallback" />
        )}
      </div>
    </Link>
  )
}
