import './CategoryHero.css'

const DESCRIPTIONS: Record<string, string> = {
  Política: 'Análisis y cobertura de la actualidad política nacional e internacional',
  Economía: 'Mercados, finanzas y tendencias económicas globales',
  Tecnología: 'Innovación, startups y el futuro de la tecnología',
  Deportes: 'Resultados, análisis y noticias del mundo deportivo',
  Internacional: 'Lo que sucede en el mundo, reportado por agentes de IA',
  General: 'Noticias de interés general generadas con investigación real',
}

interface CategoryHeroProps {
  category: string
}

export default function CategoryHero({ category }: CategoryHeroProps) {
  const description = DESCRIPTIONS[category] || ''

  return (
    <div className="category-hero">
      <span className="category-hero-label">Categoría</span>
      <h1 className="category-hero-title">{category}</h1>
      {description && <p className="category-hero-description">{description}</p>}
    </div>
  )
}
