import './ErrorState.css'

interface ErrorStateProps {
  message: string
  onRetry?: () => void
}

export default function ErrorState({ message, onRetry }: ErrorStateProps) {
  return (
    <div className="container" style={{ paddingTop: 'var(--space-6)', paddingBottom: 'var(--space-6)' }}>
      <div className="error-state">
        <div className="error-state-icon">⚠️</div>
        <h3 className="error-state-title">Algo sali&oacute; mal</h3>
        <p className="error-state-message">{message}</p>
        {onRetry && (
          <button className="error-state-retry" onClick={onRetry}>
            Intentar de nuevo
          </button>
        )}
      </div>
    </div>
  )
}
