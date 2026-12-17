import { useState } from 'react'
import { Link, useLocation } from 'react-router-dom'
import { Compass, Menu, X } from 'lucide-react'
import '../styles/navbar.css'

const NAV_LINKS = [
  { label: 'Home', to: '/' },
  { label: 'Plan a Trip', to: '/#plan' },
  { label: 'About', to: '/about' },
]

function isLinkActive(link, location) {
  if (link.to.includes('#')) {
    return location.pathname === '/' && location.hash === '#plan'
  }
  if (link.to === '/') {
    return location.pathname === '/' && location.hash !== '#plan'
  }
  return location.pathname.startsWith(link.to)
}

function Navbar() {
  const location = useLocation()
  // The menu is tied to the current route key, so it closes on any navigation.
  const [openKey, setOpenKey] = useState(null)
  const menuOpen = openKey === location.key

  const closeMenu = () => setOpenKey(null)
  const toggleMenu = () => setOpenKey(menuOpen ? null : location.key)

  return (
    <header className="site-header no-print">
      <div className="container site-header-inner">
        <Link to="/" className="brand" onClick={closeMenu} aria-label="TripMate home">
          <span className="brand-mark" aria-hidden="true">
            <Compass size={20} strokeWidth={2} />
          </span>
          <span className="brand-name">TripMate</span>
        </Link>

        <nav className="nav-desktop" aria-label="Primary">
          <ul className="nav-list">
            {NAV_LINKS.map((link) => {
              const active = isLinkActive(link, location)
              return (
                <li key={link.to}>
                  <Link
                    to={link.to}
                    className={active ? 'nav-link is-active' : 'nav-link'}
                    aria-current={active ? 'page' : undefined}
                  >
                    {link.label}
                  </Link>
                </li>
              )
            })}
          </ul>
          <Link to="/#plan" className="btn btn-primary">
            Plan Your Trip
          </Link>
        </nav>

        <button
          type="button"
          className="nav-toggle"
          aria-expanded={menuOpen}
          aria-controls="mobile-navigation"
          aria-label={menuOpen ? 'Close menu' : 'Open menu'}
          onClick={toggleMenu}
        >
          {menuOpen ? <X size={22} /> : <Menu size={22} />}
        </button>
      </div>

      {menuOpen && (
        <nav id="mobile-navigation" className="nav-mobile-wrap no-print" aria-label="Mobile">
          <ul className="container nav-mobile">
            {NAV_LINKS.map((link) => {
              const active = isLinkActive(link, location)
              return (
                <li key={link.to}>
                  <Link
                    to={link.to}
                    className={active ? 'nav-link is-active' : 'nav-link'}
                    aria-current={active ? 'page' : undefined}
                    onClick={closeMenu}
                  >
                    {link.label}
                  </Link>
                </li>
              )
            })}
            <li>
              <Link to="/#plan" className="btn btn-primary btn-block" onClick={closeMenu}>
                Plan Your Trip
              </Link>
            </li>
          </ul>
        </nav>
      )}
    </header>
  )
}

export default Navbar
