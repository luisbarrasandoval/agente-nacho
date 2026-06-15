import { useState } from 'react'
import { Link, useLocation } from 'react-router-dom'
import { useTheme } from '../../context/ThemeContext'
import SearchBar from '../navigation/SearchBar'
import GenerateModal from '../ui/GenerateModal'
import './Header.css'

const categories = [
  { label: 'Política', slug: 'politica' },
  { label: 'Economía', slug: 'economia' },
  { label: 'Tecnología', slug: 'tecnologia' },
  { label: 'Deportes', slug: 'deportes' },
  { label: 'Internacional', slug: 'internacional' },
]

export default function Header() {
  const { theme, toggle } = useTheme()
  const location = useLocation()
  const [isModalOpen, setIsModalOpen] = useState(false)

  // Determine active category slug from current path
  const activeCategory = location.pathname.startsWith('/category/')
    ? location.pathname.replace('/category/', '')
    : null

  const isHome = location.pathname === '/'

  return (
    <>

    <header className="header-sticky"
      style={{
        position: 'sticky',
        top: 0,
        zIndex: 1000,
        height: 56,
        borderBottom: '1px solid var(--color-border)',
        backdropFilter: 'blur(12px)',
        WebkitBackdropFilter: 'blur(12px)',
        display: 'flex',
        alignItems: 'center',
        padding: '0 var(--space-3)',
      }}
    >
      <div
        style={{
          maxWidth: 1280,
          width: '100%',
          margin: '0 auto',
          display: 'flex',
          alignItems: 'center',
          justifyContent: 'space-between',
          gap: 'var(--space-3)',
        }}
      >
        {/* Logo */}
        <Link
          to="/"
          style={{
            fontFamily: 'var(--font-serif)',
            fontSize: 'var(--text-xl)',
            fontWeight: 800,
            color: 'var(--color-text)',
            textDecoration: 'none',
            whiteSpace: 'nowrap',
            flexShrink: 0,
          }}
        >
          Agente Nacho<span className="logo-dot">.</span>
        </Link>

        {/* Category nav */}
        <nav className="header-nav">
          <Link
            to="/"
            className={`header-nav-link${isHome ? ' header-nav-link--active' : ''}`}
          >
            Todos
          </Link>
          {categories.map((cat) => (
            <Link
              key={cat.slug}
              to={`/category/${cat.slug}`}
              className={`header-nav-link${activeCategory === cat.slug ? ' header-nav-link--active' : ''}`}
            >
              {cat.label}
            </Link>
          ))}
        </nav>

        {/* Right side: search, generate, dark mode */}
        <div className="header-actions">
          <SearchBar />

          <button
            onClick={() => setIsModalOpen(true)}
            className="header-generate-btn"
            aria-label="Generar artículo"
          >
            ✨ Generar
          </button>

          <button
            onClick={toggle}
            className="header-theme-toggle"
            aria-label="Cambiar tema"
          >
            {theme === 'light' ? '\u{2600}\u{FE0F}' : '\u{1F319}'}
          </button>
        </div>
      </div>
    </header>

      <GenerateModal
        isOpen={isModalOpen}
        onClose={() => setIsModalOpen(false)}
        onArticleCreated={(article) => {
          window.location.href = `/article/${article.id}`
        }}
      />
    </>
  )
}
