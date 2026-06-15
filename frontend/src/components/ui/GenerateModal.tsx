import { useState } from 'react'
import { useSSE } from '../../hooks/useSSE'
import { apiPost } from '../../api/client'
import type { ArticleFull } from '../../api/articles'
import Spinner from './Spinner'
import './GenerateModal.css'

const CATEGORIES = [
  'Auto-detectar',
  'Política',
  'Economía',
  'Tecnología',
  'Deportes',
  'Internacional',
  'General',
]

const TONES = [
  'Divulgativo',
  'Formal',
  'Informal',
  'Técnico',
  'Periodístico',
]

const EXTENSIONS = [
  'Breve (~300 palabras)',
  'Media (~600 palabras)',
  'Larga (~1000 palabras)',
  'Sin límite',
]

interface GenerateModalProps {
  isOpen: boolean
  onClose: () => void
  onArticleCreated: (article: ArticleFull) => void
}

export default function GenerateModal({ isOpen, onClose, onArticleCreated }: GenerateModalProps) {
  const [topic, setTopic] = useState('')
  const [category, setCategory] = useState('Auto-detectar')
  const [tone, setTone] = useState('Divulgativo')
  const [extension, setExtension] = useState('Media (~600 palabras)')
  const [showAdvanced, setShowAdvanced] = useState(false)
  const [customRequirements, setCustomRequirements] = useState('')
  const { isGenerating, statusLog, partialText, finalArticle, error, startGeneration, reset } = useSSE()
  const [isSaving, setIsSaving] = useState(false)

  const buildRequirements = (): string => {
    const parts = [`Categoría: ${category}`, `Tono: ${tone}`, `Extensión: ${extension}`]
    const selectorReq = parts.join(' | ')
    if (showAdvanced && customRequirements.trim()) {
      return selectorReq + '\n\n' + customRequirements.trim()
    }
    return selectorReq
  }

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault()
    if (!topic.trim()) return
    const req = buildRequirements()
    await startGeneration(topic, req)
  }

  const handlePublish = async () => {
    if (!finalArticle) return
    setIsSaving(true)
    try {
      const lines = finalArticle.split('\n')
      const titleMatch = lines.find(l => l.startsWith('# '))
      const title = titleMatch ? titleMatch.replace(/^# /, '').trim() : topic
      const contentStart = lines.findIndex(l => l.trim() && !l.startsWith('#'))
      const summary = contentStart >= 0 ? lines[contentStart].trim().substring(0, 200) : ''

      // Use selected category, or infer if "Auto-detectar"
      const resolvedCategory = category !== 'Auto-detectar' ? category : inferCategory(topic)
      const readTime = Math.max(1, Math.ceil(finalArticle.length / 1000))

      const article = await apiPost<ArticleFull>('/news', {
        title,
        content: finalArticle,
        summary,
        category: resolvedCategory,
        read_time: readTime,
        is_featured: false,
        sources: [],
      })

      onArticleCreated(article)
      handleClose()
    } catch (e) {
      // Error saving — article remains in modal for retry
    } finally {
      setIsSaving(false)
    }
  }

  const handleClose = () => {
    reset()
    setTopic('')
    setCategory('Auto-detectar')
    setTone('Divulgativo')
    setExtension('Media (~600 palabras)')
    setShowAdvanced(false)
    setCustomRequirements('')
    onClose()
  }

  if (!isOpen) return null

  return (
    <div className="modal-overlay" onClick={handleClose}>
      <div className="modal-content" onClick={e => e.stopPropagation()}>
        <button className="modal-close" onClick={handleClose} aria-label="Cerrar">✕</button>

        <h2 className="modal-title">Generar Artículo</h2>
        <p className="modal-subtitle">Asistente editorial con IA</p>

        {!isGenerating && !finalArticle && !error && (
          <form onSubmit={handleSubmit} className="generate-form">
            <div className="form-group">
              <label htmlFor="topic">Tema</label>
              <input
                id="topic"
                type="text"
                value={topic}
                onChange={e => setTopic(e.target.value)}
                placeholder="Ej: El impacto de la IA en la educación"
                required
                autoFocus
              />
            </div>

            <div className="form-row">
              <div className="form-group">
                <label htmlFor="category">Categoría</label>
                <select
                  id="category"
                  value={category}
                  onChange={e => setCategory(e.target.value)}
                >
                  {CATEGORIES.map(c => (
                    <option key={c} value={c}>{c}</option>
                  ))}
                </select>
              </div>

              <div className="form-group">
                <label htmlFor="tone">Tono</label>
                <select
                  id="tone"
                  value={tone}
                  onChange={e => setTone(e.target.value)}
                >
                  {TONES.map(t => (
                    <option key={t} value={t}>{t}</option>
                  ))}
                </select>
              </div>

              <div className="form-group">
                <label htmlFor="extension">Extensión</label>
                <select
                  id="extension"
                  value={extension}
                  onChange={e => setExtension(e.target.value)}
                >
                  {EXTENSIONS.map(ex => (
                    <option key={ex} value={ex}>{ex}</option>
                  ))}
                </select>
              </div>
            </div>

            <button
              type="button"
              className="advanced-toggle"
              onClick={() => setShowAdvanced(prev => !prev)}
            >
              <span className="advanced-toggle-icon">⚙️</span>
              {showAdvanced ? 'Ocultar opciones avanzadas' : 'Opciones avanzadas'}
            </button>

            {showAdvanced && (
              <div className="form-group advanced-group">
                <label htmlFor="customRequirements">Requisitos adicionales (formato libre)</label>
                <textarea
                  id="customRequirements"
                  value={customRequirements}
                  onChange={e => setCustomRequirements(e.target.value)}
                  placeholder="Ej: Incluir citas de expertos, enfoque en América Latina..."
                  rows={3}
                />
              </div>
            )}

            <button type="submit" className="btn-generate" disabled={!topic.trim()}>
              Generar Artículo
            </button>
          </form>
        )}

        {isGenerating && (
          <div className="generation-progress">
            <Spinner />
            <div className="status-log">
              {statusLog.map((log, i) => (
                <div key={i} className="status-entry">{log}</div>
              ))}
            </div>
            {partialText && (
              <div className="partial-preview">
                <h4 className="partial-heading">Vista previa</h4>
                <div className="partial-content">{partialText.substring(0, 500)}...</div>
              </div>
            )}
          </div>
        )}

        {error && (
          <div className="generation-error">
            <p className="error-message">Error: {error}</p>
            <button onClick={handleClose} className="btn-secondary">Cerrar</button>
          </div>
        )}

        {finalArticle && (
          <div className="generation-result">
            <h3 className="result-heading">Artículo generado</h3>
            <div className="result-preview">
              {finalArticle.substring(0, 1000)}
              {finalArticle.length > 1000 && '...'}
            </div>
            <div className="result-actions">
              <button onClick={handlePublish} disabled={isSaving} className="btn-publish">
                {isSaving ? 'Publicando...' : 'Publicar artículo'}
              </button>
              <button onClick={reset} className="btn-secondary">
                Generar de nuevo
              </button>
              <button onClick={handleClose} className="btn-secondary">
                Descartar
              </button>
            </div>
          </div>
        )}
      </div>
    </div>
  )
}

function inferCategory(topic: string): string {
  const lower = topic.toLowerCase()
  if (lower.match(/polit|gobierno|elección|presidente|ministro|partido|ley|congreso|senado/i)) return 'Política'
  if (lower.match(/economía|finanza|mercado|bolsa|pib|inflación|banco|dólar|euro|cripto/i)) return 'Economía'
  if (lower.match(/tech|tecnología|software|hardware|ia|app|startup|internet|digital|robot/i)) return 'Tecnología'
  if (lower.match(/deporte|fútbol|tenis|baloncesto|liga|campeón|mundial|olímpico/i)) return 'Deportes'
  if (lower.match(/internacional|onu|eeuu|china|europa|guerra|conflicto|tratado/i)) return 'Internacional'
  return 'General'
}
