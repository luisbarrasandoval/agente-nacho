import { useParams, useSearchParams } from 'react-router-dom'
import ArticleGrid from '../components/home/ArticleGrid'
import ArticleCard from '../components/home/ArticleCard'
import CategoryHero from '../components/category/CategoryHero'
import Pagination from '../components/ui/Pagination'
import SkeletonCard from '../components/ui/SkeletonCard'
import EmptyState from '../components/ui/EmptyState'
import ErrorState from '../components/ui/ErrorState'
import { useArticles } from '../hooks/useArticles'
import './HomePage.css'
import './CategoryPage.css'

const SLUG_TO_LABEL: Record<string, string> = {
  politica: 'Política',
  economia: 'Economía',
  tecnologia: 'Tecnología',
  deportes: 'Deportes',
  internacional: 'Internacional',
}

function capitalizeSlug(slug: string): string {
  return SLUG_TO_LABEL[slug] || slug.charAt(0).toUpperCase() + slug.slice(1)
}

export default function CategoryPage() {
  const { slug } = useParams<{ slug: string }>()
  const [searchParams, setSearchParams] = useSearchParams()
  const categoryName = slug ? capitalizeSlug(slug) : ''
  const page = parseInt(searchParams.get('page') || '1', 10)
  const search = searchParams.get('search') || undefined

  const { articles, totalPages, currentPage, isLoading, error, refetch } = useArticles({
    category: categoryName,
    page,
    search,
  })

  const handlePageChange = (newPage: number) => {
    const params = new URLSearchParams(searchParams)
    params.set('page', String(newPage))
    setSearchParams(params)
    window.scrollTo({ top: 0, behavior: 'smooth' })
  }

  if (error) return <ErrorState message={error} onRetry={refetch} />

  return (
    <div className="category-page container">
      <CategoryHero category={categoryName} />

      <div className="home-layout">
        <div className="home-main">
          {isLoading ? (
            <div className="article-grid">
              {Array.from({ length: 6 }).map((_, i) => <SkeletonCard key={i} />)}
            </div>
          ) : articles.length === 0 ? (
            <EmptyState
              title={`No hay artículos en ${categoryName}`}
              description="Los artículos aparecerán aquí cuando estén disponibles."
            />
          ) : (
            <>
              <ArticleGrid>
                {articles.map(article => (
                  <ArticleCard key={article.id} article={article} />
                ))}
              </ArticleGrid>
              {totalPages > 1 && (
                <Pagination
                  currentPage={currentPage}
                  totalPages={totalPages}
                  onPageChange={handlePageChange}
                />
              )}
            </>
          )}
        </div>
      </div>
    </div>
  )
}
