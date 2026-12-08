import { StrictMode, useEffect, useState } from 'react'
import { createRoot } from 'react-dom/client'
import Landing from './Landing.jsx'
import Workspace from './Workspace.jsx'
import Review from './Review.jsx'
import './styles.css'

function useHash() {
  const [hash, setHash] = useState(window.location.hash || '#/')
  useEffect(() => {
    const on = () => {
      const h = window.location.hash || '#/'
      setHash(h)
      const anchor = h.split('#')[2]  // "#/#how" -> section id on the landing page
      setTimeout(() => (anchor ? document.getElementById(anchor)?.scrollIntoView({ behavior: 'smooth' }) : window.scrollTo(0, 0)), 0)
    }
    window.addEventListener('hashchange', on)
    return () => window.removeEventListener('hashchange', on)
  }, [])
  return hash
}

function App() {
  const hash = useHash()
  const doc = hash.match(/^#\/doc\/(\w+)/)
  if (doc) return <Review id={doc[1]} />
  if (hash.startsWith('#/app')) return <Workspace />
  return <Landing />
}

createRoot(document.getElementById('root')).render(
  <StrictMode>
    <App />
  </StrictMode>,
)
