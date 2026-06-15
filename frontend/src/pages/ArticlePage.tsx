import { useParams } from 'react-router-dom'
import ReadingProgressBar from '../components/article/ReadingProgressBar'
import ArticleHeader from '../components/article/ArticleHeader'
import AISummaryBanner from '../components/article/AISummaryBanner'
import ArticleContent from '../components/article/ArticleContent'
import TableOfContents from '../components/article/TableOfContents'
import FloatingShare from '../components/article/FloatingShare'
import RelatedArticles from '../components/article/RelatedArticles'
import Spinner from '../components/ui/Spinner'
import ErrorState from '../components/ui/ErrorState'
import { useArticle } from '../hooks/useArticle'
import './ArticlePage.css'

export default function ArticlePage() {
  const { id } = useParams<{ id: string }>()
  const articleId = parseInt(id || '0', 10)
  const { article, isLoading, error } = useArticle(articleId)

  if (isLoading) return <Spinner />
  if (error || !article) return <ErrorState message={error || 'Article not found'} />

  const shareUrl = window.location.href

  return (
    <>
      <ReadingProgressBar />
      <article className="article-page container">
        <ArticleHeader
          title={article.title}
          category={article.category}
          author={article.author}
          published_at={article.published_at}
          read_time={article.read_time}
        />
        <AISummaryBanner summary={article.summary} />
        <div className="article-layout">
          <TableOfContents content={article.content} />
          <ArticleContent content={article.content} />
          <FloatingShare url={shareUrl} title={article.title} />
        </div>
        <RelatedArticles category={article.category} excludeId={article.id} />
      </article>
    </>
  )
}
