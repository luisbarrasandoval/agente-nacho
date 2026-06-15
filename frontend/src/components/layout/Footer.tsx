export default function Footer() {
  return (
    <footer
      style={{
        borderTop: '1px solid var(--color-border)',
        padding: 'var(--space-4) var(--space-3)',
        textAlign: 'center',
      }}
    >
      <div
        style={{
          maxWidth: 1280,
          margin: '0 auto',
          display: 'flex',
          flexDirection: 'column',
          gap: 'var(--space-1)',
        }}
      >
        <p style={{ color: 'var(--color-text-secondary)', fontSize: 'var(--text-sm)' }}>
          &copy; {new Date().getFullYear()} Agente Nacho
        </p>
        <p style={{ color: 'var(--color-text-tertiary)', fontSize: 'var(--text-xs)' }}>
          Generado con IA &middot; Fuentes reales &middot; Sin intervenci&oacute;n humana
        </p>
      </div>
    </footer>
  )
}
