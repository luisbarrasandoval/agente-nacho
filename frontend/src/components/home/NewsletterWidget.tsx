import './NewsletterWidget.css'

export default function NewsletterWidget() {
  return (
    <div className="newsletter-widget">
      <h3 className="newsletter-title">&nbsp;Newsletter</h3>
      <p className="newsletter-description">
        Recibe las noticias generadas por IA cada semana
      </p>
      <form
        className="newsletter-form"
        onSubmit={(e) => e.preventDefault()}
      >
        <input
          type="email"
          placeholder="tu@email.com"
          className="newsletter-input"
          required
        />
        <button type="submit" className="newsletter-button">
          Suscribirme
        </button>
      </form>
    </div>
  )
}
