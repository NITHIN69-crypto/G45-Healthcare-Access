import { AnimatePresence, motion } from 'motion/react'
import { ArrowUpRight, Menu, X } from 'lucide-react'
import { useEffect, useState } from 'react'
import { Link, NavLink, Outlet, useLocation } from 'react-router-dom'
import { useReducedMotion } from '../hooks'

const navItems = [
  { label: 'Home', to: '/' },
  { label: 'Clusters', to: '/clusters' },
  { label: 'Geography', to: '/geography' },
  { label: 'Interventions', to: '/interventions' },
  { label: 'Model insights', to: '/model-insights' },
  { label: 'Research', to: '/research' },
]

export function AppShell() {
  const location = useLocation()
  const reduced = useReducedMotion()
  const [menuOpen, setMenuOpen] = useState(false)
  const [hidden, setHidden] = useState(false)

  useEffect(() => {
    setMenuOpen(false)
    window.scrollTo({ top: 0, behavior: reduced ? 'auto' : 'smooth' })
  }, [location.pathname, reduced])

  useEffect(() => {
    let previous = window.scrollY
    const onScroll = () => {
      const current = window.scrollY
      setHidden(current > 100 && current > previous)
      previous = current
    }
    window.addEventListener('scroll', onScroll, { passive: true })
    return () => window.removeEventListener('scroll', onScroll)
  }, [])

  return <div className="app-shell">
    <header className={`site-header ${hidden ? 'header-hidden' : ''}`}>
      <Link to="/" className="brand" aria-label="G45 home"><span className="brand-mark"><i /><i /><i /></span><span><strong>G45</strong><small>Healthcare access intelligence</small></span></Link>
      <nav className="desktop-nav" aria-label="Primary navigation">{navItems.map((item) => <NavLink key={item.to} to={item.to} end={item.to === '/'} className={({ isActive }) => isActive ? 'nav-link active' : 'nav-link'}>{item.label}</NavLink>)}</nav>
      <div className="header-actions"><Link to="/#analyze" className="button button-small button-primary header-cta">Analyze a household <ArrowUpRight size={14} /></Link><button className="menu-button" aria-label={menuOpen ? 'Close menu' : 'Open menu'} aria-expanded={menuOpen} onClick={() => setMenuOpen((value) => !value)}>{menuOpen ? <X size={19} /> : <Menu size={19} />}</button></div>
    </header>

    <AnimatePresence>{menuOpen && <motion.div className="mobile-menu" initial={{ opacity: 0, y: -12 }} animate={{ opacity: 1, y: 0 }} exit={{ opacity: 0, y: -12 }} transition={{ duration: reduced ? 0 : 0.2 }}><nav aria-label="Mobile navigation">{navItems.map((item) => <NavLink key={item.to} to={item.to} end={item.to === '/'} className="mobile-nav-link">{item.label}<ArrowUpRight size={15} /></NavLink>)}</nav><Link to="/#analyze" className="button button-primary button-wide">Analyze a household <ArrowUpRight size={15} /></Link></motion.div>}</AnimatePresence>

    <main><AnimatePresence mode="wait"><motion.div key={location.pathname} initial={{ opacity: 0, y: reduced ? 0 : 12 }} animate={{ opacity: 1, y: 0 }} exit={{ opacity: 0, y: reduced ? 0 : -8 }} transition={{ duration: reduced ? 0 : 0.35, ease: 'easeOut' }}><Outlet /></motion.div></AnimatePresence></main>
    <footer className="site-footer"><div className="footer-brand"><span className="brand-mark"><i /><i /><i /></span><span><strong>G45</strong><small>Making healthcare barriers visible.</small></span></div><div className="footer-note">Research platform · Maharashtra rural household access patterns</div><div className="mono footer-meta">REFERENCE BUILD / 2026</div></footer>
  </div>
}
