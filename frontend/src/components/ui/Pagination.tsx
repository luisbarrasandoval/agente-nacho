import './Pagination.css'

interface PaginationProps {
  currentPage: number
  totalPages: number
  onPageChange: (page: number) => void
}

export default function Pagination({ currentPage, totalPages, onPageChange }: PaginationProps) {
  if (totalPages <= 1) return null

  const pages: number[] = []
  const startPage = Math.max(1, currentPage - 2)
  const endPage = Math.min(totalPages, currentPage + 2)

  for (let i = startPage; i <= endPage; i++) {
    pages.push(i)
  }

  return (
    <nav className="pagination" aria-label="Paginaci&oacute;n">
      <button
        className="pagination-button"
        onClick={() => onPageChange(currentPage - 1)}
        disabled={currentPage === 1}
        aria-label="P&aacute;gina anterior"
      >
        Anterior
      </button>

      {startPage > 1 && (
        <>
          <button className="pagination-button" onClick={() => onPageChange(1)} aria-label="P&aacute;gina 1">
            1
          </button>
          {startPage > 2 && <span className="pagination-ellipsis" aria-hidden="true">&hellip;</span>}
        </>
      )}

      {pages.map(page => (
        <button
          key={page}
          className={`pagination-button${page === currentPage ? ' pagination-active' : ''}`}
          onClick={() => onPageChange(page)}
          aria-label={`P&aacute;gina ${page}`}
          aria-current={page === currentPage ? 'page' : undefined}
        >
          {page}
        </button>
      ))}

      {endPage < totalPages && (
        <>
          {endPage < totalPages - 1 && <span className="pagination-ellipsis" aria-hidden="true">&hellip;</span>}
          <button
            className="pagination-button"
            onClick={() => onPageChange(totalPages)}
            aria-label={`P&aacute;gina ${totalPages}`}
          >
            {totalPages}
          </button>
        </>
      )}

      <button
        className="pagination-button"
        onClick={() => onPageChange(currentPage + 1)}
        disabled={currentPage === totalPages}
        aria-label="P&aacute;gina siguiente"
      >
        Siguiente
      </button>
    </nav>
  )
}
