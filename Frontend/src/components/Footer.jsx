import { Link } from 'react-router-dom'
import { Compass } from 'lucide-react'
import '../styles/footer.css'

const CURRENT_YEAR = new Date().getFullYear()

function Footer() {
  return (
    <footer className="site-footer no-print">
      <div className="container">
        <div className="footer-grid">
          <div className="footer-brand">
            <Link to="/" className="brand" aria-label="TripMate home">
              <span className="brand-mark" aria-hidden="true">
                <Compass size={20} strokeWidth={2} />
              </span>
              <span className="brand-name">TripMate</span>
            </Link>
            <p>
              An AI-powered travel planner. Get flights, hotels, weather and a daily itinerary
              in one clear plan.
            </p>
          </div>

          <div>
            <h3 className="footer-heading">Explore</h3>
            <ul className="footer-links">
              <li>
                <Link to="/">Home</Link>
              </li>
              <li>
                <Link to="/#plan">Plan a Trip</Link>
              </li>
              <li>
                <Link to="/about">About</Link>
              </li>
            </ul>
          </div>

          <div>
            <h3 className="footer-heading">Good to know</h3>
            <p className="footer-note">
              Trip details come from AI agents and live data sources. Always check prices,
              availability and travel rules before you book.
            </p>
          </div>
        </div>

        <div className="footer-bottom">
          <span>© {CURRENT_YEAR} TripMate. All rights reserved.</span>
          <span>Made for better trips.</span>
        </div>
      </div>
    </footer>
  )
}

export default Footer
