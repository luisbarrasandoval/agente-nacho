import './ArticleHeader.css'

interface ArticleHeaderProps {
  title: string
  category: string
  author: string
  published_at: string
  read_time: number
}

export default function ArticleHeader({ title, category, author, published_at, read_time }: ArticleHeaderProps) {
  const formattedDate = new Date(published_at).toLocaleDateString('es-ES', {
    day: 'numeric',
    month: 'long',
    year: 'numeric',
  })

  return (
    <header className="article-header">
      <span className="article-header-category">{category}</span>
      <h1 className="article-header-title">{title}</h1>
      <div className="article-byline">
        <strong>{author}</strong>
        <span>{formattedDate}</span>
        <span>{read_time} min de lectura</span>
      </div>
    </header>
  )
}
