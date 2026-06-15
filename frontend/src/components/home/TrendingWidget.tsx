import { Link } from 'react-router-dom'
import { useTrending } from '../../hooks/useTrending'
import './TrendingWidget.css'

export default function TrendingWidget() {
  const { articles, isLoading } = useTrending(5)

  return (
    <div className="trending-widget">
      <h3 className="trending-title">&nbsp;Tendencias</h3>
      <div className="trending-list">
        {isLoading
          ? Array.from({ length: 5 }).map((_, i) => (
              <div key={i} className="trending-item">
                <span className="trending-number">{String(i + 1).padStart(2, '0')}</span>
                <div className="trending-item-content">
                  <div className="skeleton" style={{ height: 16, width: '80%' }} />
                  <div className="skeleton" style={{ height: 12, width: '40%', marginTop: 8 }} />
                </div>
              </div>
            ))
          : articles.map((article, index) => (
              <Link
                key={article.id}
                to={`/article/${article.id}`}
                className="trending-item"
              >
                <span className="trending-number">
                  {String(index + 1).padStart(2, '0')}
                </span>
                <div className="trending-item-content">
                  <h4 className="trending-item-title">{article.title}</h4>
                  <div className="trending-item-meta">
                    <span className="trending-item-category">{article.category}</span>
                    <span>{article.read_time} min de lectura</span>
                  </div>
                </div>
              </Link>
            ))}
      </div>
    </div>
  )
}
