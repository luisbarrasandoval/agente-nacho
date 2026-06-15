import './SkeletonHero.css'

export default function SkeletonHero() {
  return (
    <div className="skeleton-hero">
      <div className="skeleton" style={{ width: '100%', height: 400 }} />
      <div className="skeleton-hero-content">
        <div className="skeleton" style={{ width: 100, height: 24 }} />
        <div className="skeleton" style={{ width: '70%', height: 48, marginTop: 16 }} />
        <div className="skeleton" style={{ width: '50%', height: 48, marginTop: 8 }} />
        <div className="skeleton" style={{ width: 200, height: 16, marginTop: 16 }} />
      </div>
    </div>
  )
}
