import './AISummaryBanner.css'

interface AISummaryBannerProps {
  summary: string
}

export default function AISummaryBanner({ summary }: AISummaryBannerProps) {
  return (
    <div className="ai-summary-banner">
      <div className="ai-summary-header">
        <span className="ai-summary-icon">🤖</span>
        <span className="ai-summary-label">Resumen generado por IA basado en investigación real</span>
      </div>
      <p className="ai-summary-text">{summary}</p>
    </div>
  )
}
