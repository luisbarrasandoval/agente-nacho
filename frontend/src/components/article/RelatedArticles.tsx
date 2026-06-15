import { useArticles } from '../../hooks/useArticles'
import ArticleCard from '../home/ArticleCard'
import './RelatedArticles.css'

interface RelatedArticlesProps {
  category: string
  excludeId: number
}

export default function RelatedArticles({ category, excludeId }: RelatedArticlesProps) {
  const { articles, isLoading } = useArticles({ category, per_page: 4 })
  const filtered = articles.filter(a => a.id !== excludeId).slice(0, 3)

  if (isLoading) return null
  if (filtered.length === 0) return null

  return (
    <section className="related-articles">
      <h2 className="related-articles-title">M&aacute;s en {category}</h2>
      <div className="related-articles-grid">
        {filtered.map(article => (
          <ArticleCard key={article.id} article={article} />
        ))}
      </div>
    </section>
  )
}
