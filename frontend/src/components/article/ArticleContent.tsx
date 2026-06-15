import ReactMarkdown from 'react-markdown'
import remarkGfm from 'remark-gfm'
import './ArticleContent.css'

function slugify(text: string): string {
  return text
    .toLowerCase()
    .replace(/[^a-z0-9áéíóúñüa-z]+/g, '-')
    .replace(/^-+|-+$/g, '')
}

interface ArticleContentProps {
  content: string
}

export default function ArticleContent({ content }: ArticleContentProps) {
  const slugCounts: Record<string, number> = {}

  return (
    <div id="article-content" className="article-content">
      <ReactMarkdown
        remarkPlugins={[remarkGfm]}
        urlTransform={(url) => (/^https?:/.test(url) ? url : '')}
        components={{
          h2: ({ children, ...props }) => {
            const text = String(children)
            let slug = slugify(text)
            slugCounts[slug] = (slugCounts[slug] || 0) + 1
            if (slugCounts[slug] > 1) slug = `${slug}-${slugCounts[slug]}`
            return <h2 id={slug} {...props}>{children}</h2>
          },
          h3: ({ children, ...props }) => {
            const text = String(children)
            let slug = slugify(text)
            slugCounts[slug] = (slugCounts[slug] || 0) + 1
            if (slugCounts[slug] > 1) slug = `${slug}-${slugCounts[slug]}`
            return <h3 id={slug} {...props}>{children}</h3>
          },
        }}
      >
        {content}
      </ReactMarkdown>
    </div>
  )
}
