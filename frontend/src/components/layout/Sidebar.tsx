import TrendingWidget from '../home/TrendingWidget'
import NewsletterWidget from '../home/NewsletterWidget'
import './Sidebar.css'

export default function Sidebar() {
  return (
    <aside className="sidebar">
      <TrendingWidget />
      <NewsletterWidget />
    </aside>
  )
}
