import { useState, useEffect, useCallback } from 'react'
import './TableOfContents.css'

interface TocItem {
  id: string
  text: string
  level: number
}

function slugify(text: string): string {
  return text
    .toLowerCase()
    .replace(/[^a-z0-9áéíóúñüa-z]+/g, '-')
    .replace(/^-+|-+$/g, '')
}

interface TableOfContentsProps {
  content: string
}

export default function TableOfContents({ content }: TableOfContentsProps) {
  const [headings, setHeadings] = useState<TocItem[]>([])
  const [activeId, setActiveId] = useState<string>('')

  useEffect(() => {
    const lines = content.split('\n')
    const items: TocItem[] = []
    const headingCount: Record<string, number> = {}

    lines.forEach(line => {
      const h2Match = line.match(/^## (.+)$/)
      const h3Match = line.match(/^### (.+)$/)
      const match = h2Match || h3Match
      if (match) {
        const text = match[1].replace(/[*`]/g, '').trim()
        let slug = slugify(text)
        headingCount[slug] = (headingCount[slug] || 0) + 1
        if (headingCount[slug] > 1) slug = `${slug}-${headingCount[slug]}`
        items.push({ id: slug, text, level: h2Match ? 2 : 3 })
      }
    })

    setHeadings(items)
  }, [content])

  useEffect(() => {
    if (headings.length === 0) return

    const observer = new IntersectionObserver(
      (entries) => {
        entries.forEach(entry => {
          if (entry.isIntersecting) {
            setActiveId(entry.target.id)
          }
        })
      },
      { rootMargin: '-80px 0px -80% 0px' }
    )

    headings.forEach(({ id }) => {
      const el = document.getElementById(id)
      if (el) observer.observe(el)
    })

    return () => observer.disconnect()
  }, [headings])

  const scrollToHeading = useCallback((id: string) => {
    const el = document.getElementById(id)
    if (el) {
      el.scrollIntoView({ behavior: 'smooth', block: 'start' })
    }
  }, [])

  if (headings.length === 0) return null

  return (
    <nav className="toc">
      <h3 className="toc-title">Tabla de contenidos</h3>
      <ul className="toc-list">
        {headings.map(heading => (
          <li key={heading.id}>
            <button
              className={`toc-link${heading.level === 3 ? ' toc-link-h3' : ''}${activeId === heading.id ? ' toc-link-active' : ''}`}
              onClick={() => scrollToHeading(heading.id)}
            >
              {heading.text}
            </button>
          </li>
        ))}
      </ul>
    </nav>
  )
}
