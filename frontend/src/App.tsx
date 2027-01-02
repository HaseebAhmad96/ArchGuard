import { lazy, Suspense, useEffect, useState } from 'react'
import {
  HashRouter,
  Routes,
  Route,
  NavLink,
  Link,
  useLocation,
  useNavigate,
  Navigate,
} from 'react-router-dom'
import {
  ArrowUpRight,
  ChartColumn,
  ChevronRight,
  CircleHelp,
  FileSearch,
  Files,
  GitCompareArrows,
  House,
  Menu,
  Moon,
  Plus,
  RefreshCw,
  Sun,
  X,
} from 'lucide-react'
import { useCapabilities } from './api'
import { library, repository, type Entry } from './data/library'
import type { Snapshot } from './contracts'
import { Home, Examples, About } from './pages/Explore'
import Audit from './pages/Audit'
import ReportPage from './pages/Report'
import Compare from './pages/Compare'
const Evaluation = lazy(() => import('./pages/Evaluation'))
const nav = [
  ['/', 'Overview', House],
  ['/audit', 'New audit', Plus],
  ['/reports', 'Reports', FileSearch],
  ['/compare', 'Compare', GitCompareArrows],
  ['/examples', 'Examples', Files],
  ['/evaluation', 'Evaluation', ChartColumn],
  ['/about', 'About', CircleHelp],
] as const
function Workspace() {
  const { pathname, search } = useLocation()
  const navigate = useNavigate()
  const [light, setLight] = useState(false)
  const [open, setOpen] = useState(false)
  const { config, refresh } = useCapabilities()
  const [session, setSession] = useState<Entry[]>([])
  const entries = session.concat(library)
  const title =
    nav.find(([path]) => path === pathname || pathname.startsWith(path + '/'))?.[1] ?? 'Overview'
  useEffect(() => {
    document.title = title + ' · ArchGuard'
    window.scrollTo(0, 0)
    document.querySelector('main')?.focus({ preventScroll: true })
  }, [pathname, search, title])
  useEffect(() => {
    if (!session.length) return
    const warn = (e: BeforeUnloadEvent) => {
      e.preventDefault()
      e.returnValue = true
    }
    window.addEventListener('beforeunload', warn)
    return () => window.removeEventListener('beforeunload', warn)
  }, [session.length])
  function save(snapshot: Snapshot, source: 'Imported' | 'Session') {
    const id = crypto.randomUUID()
    const name =
      source +
      ' ' +
      (session.length + 1) +
      ' · ' +
      (snapshot.proposal.requirements?.application_type ||
        snapshot.proposal.description.slice(0, 40))
    setSession((old) => [{ id, name, source, snapshot }, ...old])
    return id
  }
  const selected = new URLSearchParams(search).get('from')
  useEffect(() => {
    if (!open) return
    document.querySelector<HTMLElement>('aside .brand')?.focus()
    const desktop = window.matchMedia('(min-width: 951px)')
    const close = () => setOpen(false)
    desktop.addEventListener('change', close)
    return () => desktop.removeEventListener('change', close)
  }, [open])
  function closeMenu() {
    setOpen(false)
    requestAnimationFrame(() => document.querySelector<HTMLElement>('header .mobile')?.focus())
  }
  return (
    <div
      className={'workspace ' + (light ? 'light' : '')}
      onKeyDown={(e) => {
        if (open && e.key === 'Escape') closeMenu()
      }}
    >
      <aside className={open ? 'open' : ''}>
        <Link className="brand" to="/" onClick={() => setOpen(false)}>
          <img src="/mark.svg" alt="" width="34" />
          ArchGuard
        </Link>
        <nav aria-label="Main">
          {nav.map(([to, text, Icon], i) => (
            <div key={to}>
              {(i === 0 || i === 4) && <h4>{i ? 'Resources' : 'Workspace'}</h4>}
              <NavLink end={i === 0} to={to} onClick={() => setOpen(false)}>
                <Icon size={18} />
                {text}
              </NavLink>
            </div>
          ))}
        </nav>
        <a href={repository} target="_blank" rel="noreferrer" className="github">
          <svg width="19" height="19" fill="currentColor" viewBox="0 0 24 24" aria-hidden>
            <path d="M12 1a11 11 0 0 0-3.5 21.4c.55.1.75-.24.75-.53v-2.1c-3.06.66-3.7-1.3-3.7-1.3-.5-1.28-1.22-1.62-1.22-1.62-1-.68.08-.67.08-.67 1.1.08 1.68 1.14 1.68 1.14.98 1.68 2.57 1.2 3.2.92.1-.71.38-1.2.7-1.47-2.44-.28-5-1.22-5-5.44 0-1.2.42-2.19 1.13-2.96-.11-.28-.49-1.4.1-2.92 0 0 .93-.3 3.03 1.13a10.5 10.5 0 0 1 5.52 0c2.1-1.43 3.02-1.13 3.02-1.13.6 1.52.23 2.64.12 2.92.7.77 1.12 1.75 1.12 2.96 0 4.23-2.57 5.16-5.02 5.43.4.34.75 1 .75 2.03v3.08c0 .3.2.64.76.53A11 11 0 0 0 12 1" />
          </svg>{' '}
          GitHub <ArrowUpRight size={15} className="ml-auto" />
        </a>
      </aside>
      {open && <button className="overlay" onClick={closeMenu} aria-label="Close navigation" />}
      <div className="body" inert={open}>
        <header>
          <button
            className="icon mobile"
            onClick={() => setOpen(!open)}
            aria-expanded={open}
            aria-label="Toggle navigation"
          >
            {open ? <X /> : <Menu />}
          </button>
          <span className="crumb">Workspace</span>
          <ChevronRight size={14} className="crumb" />
          <strong>{title}</strong>
          <button
            className="connection ml-auto"
            onClick={refresh}
            title="Refresh API configuration"
          >
            <i className={config?.live ? 'live' : ''} />
            {config === undefined
              ? 'Checking'
              : config === null
                ? 'API offline'
                : config.live
                  ? 'Live enabled'
                  : 'Demo mode'}
            <RefreshCw size={13} />
          </button>
          <button
            className="icon"
            onClick={() => setLight(!light)}
            aria-label={light ? 'Use dark theme' : 'Use light theme'}
          >
            {light ? <Moon /> : <Sun />}
          </button>
        </header>
        <main tabIndex={-1}>
          <Suspense fallback={<p role="status">Loading dashboard…</p>}>
            <Routes>
              <Route path="/" element={<Home />} />
              <Route
                path="/audit"
                element={
                  <Audit
                    key={search}
                    config={config}
                    from={entries.find((e) => e.id === selected)}
                    onSave={(snapshot, previous) => {
                      const id = save(snapshot, 'Session')
                      navigate('/reports/' + id + (previous ? '?from=' + previous : ''))
                    }}
                  />
                }
              />
              <Route
                path="/reports/:id?"
                element={<ReportPage key={pathname} entries={entries} />}
              />
              <Route
                path="/compare"
                element={
                  <Compare
                    key={search}
                    entries={entries}
                    config={config}
                    onImport={(s) => save(s, 'Imported')}
                  />
                }
              />
              <Route path="/examples" element={<Examples />} />
              <Route path="/evaluation" element={<Evaluation />} />
              <Route path="/about" element={<About />} />
              <Route path="*" element={<Navigate replace to="/" />} />
            </Routes>
          </Suspense>
        </main>
      </div>
    </div>
  )
}
export default function App() {
  return (
    <HashRouter>
      <Workspace />
    </HashRouter>
  )
}
