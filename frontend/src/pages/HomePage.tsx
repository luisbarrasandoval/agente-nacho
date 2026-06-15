import { useState } from 'react'
import { useSearchParams } from 'react-router-dom'
import HeroSection from '../components/home/HeroSection'
import ArticleGrid from '../components/home/ArticleGrid'
import ArticleCard from '../components/home/ArticleCard'
import Sidebar from '../components/layout/Sidebar'
import Pagination from '../components/ui/Pagination'
import SkeletonCard from '../components/ui/SkeletonCard'
import SkeletonHero from '../components/ui/SkeletonHero'
import EmptyState from '../components/ui/EmptyState'
import ErrorState from '../components/ui/ErrorState'
import { useArticles } from '../hooks/useArticles'
import './HomePage.css'

export default function HomePage() {
  const [searchParams, setSearchParams] = useSearchParams()
  const category = searchParams.get('category') || undefined
  const search = searchParams.get('search') || undefined
  const page = parseInt(searchParams.get('page') || '1', 10)

  const { articles, totalPages, currentPage, isLoading, error, refetch } = useArticles({
    category,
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
    <div className="home-page container">
      {isLoading ? (
        <SkeletonHero />
      ) : articles.length > 0 ? (
        <HeroSection article={articles[0]} />
      ) : null}

      <div className="home-layout">
        <div className="home-main">
          {isLoading ? (
            <div className="article-grid">
              {Array.from({ length: 6 }).map((_, i) => <SkeletonCard key={i} />)}
            </div>
          ) : articles.length === 0 ? (
            <EmptyState
              title="No hay artículos aún"
              description="Genera tu primer artículo con IA y aparecerá aquí."
            />
          ) : (
            <>
              <ArticleGrid>
                {articles.slice(1).map(article => (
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
        <Sidebar />
      </div>
    </div>
  )
}
