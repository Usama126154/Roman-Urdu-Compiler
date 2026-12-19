import type { ExampleProgram, Route } from '../design/types'
import type { HistoryEntry } from '../design/history'

interface SidebarProps {
  active: Route
  userName: string
  recent: HistoryEntry[]
  examples: ExampleProgram[]
  onNewProgram: () => void
  onOpenProgram: (entry: HistoryEntry) => void
  onLoadExample: (example: ExampleProgram) => void
}

interface NavItem {
  label: string
  icon: string
  href: string
  /** Routes that should highlight this item. */
  match: Route[]
}

const NAV: NavItem[] = [
  { label: 'Dashboard', icon: 'dashboard', href: '#/dashboard', match: ['dashboard'] },
  { label: 'Compiler', icon: 'code', href: '#/workspace', match: ['workspace'] },
  { label: 'Results', icon: 'analytics', href: '#/results', match: ['results'] },
  { label: 'History', icon: 'history', href: '#/history', match: ['history'] },
  { label: 'Documentation', icon: 'menu_book', href: '#/docs', match: ['docs'] },
  { label: 'Settings', icon: 'settings', href: '#/docs', match: [] },
]

function initials(name: string): string {
  const parts = name.trim().split(/\s+/).filter(Boolean)
  if (parts.length === 0) return 'RU'
  if (parts.length === 1) return parts[0].slice(0, 2).toUpperCase()
  return (parts[0][0] + parts[1][0]).toUpperCase()
}

/** The teal sidebar: branding, navigation, saved programs and the user card. */
export function Sidebar({
  active,
  userName,
  recent,
  examples,
  onNewProgram,
  onOpenProgram,
  onLoadExample,
}: SidebarProps) {
  return (
    <aside className="sidebar">
      <div className="sidebar-top">
        <a className="sidebar-brand" href="#/dashboard">
          <img className="sidebar-logo" src="/brand/logo.svg" alt="" aria-hidden="true" />
          <span className="sidebar-brand-name">Roman Urdu Compiler</span>
        </a>

        <nav className="sidebar-nav" aria-label="Sidebar">
          {NAV.map((item) => (
            <a
              key={item.label}
              href={item.href}
              className={item.match.includes(active) ? 'sidebar-link active' : 'sidebar-link'}
            >
              <span className="material-symbols-outlined" aria-hidden="true">
                {item.icon}
              </span>
              {item.label}
            </a>
          ))}
        </nav>

        <div className="sidebar-section">
          <span className="sidebar-section-title">Recent Projects</span>
          {recent.length === 0 ? (
            <span className="sidebar-empty">No saved programs yet.</span>
          ) : (
            recent.slice(0, 5).map((entry) => (
              <button
                key={entry.id}
                type="button"
                className="sidebar-item"
                onClick={() => onOpenProgram(entry)}
                title={`Open ${entry.name}`}
              >
                <span>{entry.name}</span>
                <span
                  className={entry.status === 'compiled' ? 'dot dot-success' : 'dot dot-error'}
                  aria-label={entry.status === 'compiled' ? 'Compiled' : 'Error'}
                />
              </button>
            ))
          )}
        </div>

        <div className="sidebar-section">
          <span className="sidebar-section-title">Examples</span>
          {examples.map((example) => (
            <button
              key={example.name}
              type="button"
              className="sidebar-item"
              onClick={() => onLoadExample(example)}
              title={`Load ${example.name}`}
            >
              <span>{example.name}</span>
            </button>
          ))}
        </div>
      </div>

      <div className="sidebar-foot">
        <img
          className="sidebar-illustration"
          src="/illustrations/sidebar-compiler.svg"
          alt=""
          aria-hidden="true"
        />

        <button type="button" className="sidebar-new" onClick={onNewProgram}>
          <span className="material-symbols-outlined" aria-hidden="true">
            add
          </span>
          New Program
        </button>

        <div className="sidebar-user">
          <span className="sidebar-avatar" aria-hidden="true">
            {initials(userName)}
          </span>
          <span className="greeting-text">
            <span className="sidebar-user-name">{userName}</span>
            <span className="sidebar-user-role">Student</span>
          </span>
        </div>
      </div>
    </aside>
  )
}
