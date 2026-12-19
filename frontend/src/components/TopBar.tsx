import type { Route } from '../design/types'

interface TopBarProps {
  active: Route
  userName: string
}

const NAV: { route: Route; label: string; match: Route[] }[] = [
  { route: 'dashboard', label: 'Dashboard', match: ['dashboard', 'workspace', 'results', 'history'] },
  { route: 'docs', label: 'Documentation', match: ['docs'] },
  { route: 'docs', label: 'Help', match: [] },
]

function initials(name: string): string {
  const parts = name.trim().split(/\s+/).filter(Boolean)
  if (parts.length === 0) return 'RU'
  if (parts.length === 1) return parts[0].slice(0, 2).toUpperCase()
  return (parts[0][0] + parts[1][0]).toUpperCase()
}

/** The application top bar: brand, primary navigation and the user chip. */
export function TopBar({ active, userName }: TopBarProps) {
  return (
    <header className="topbar">
      <div className="topbar-left">
        <a className="brand" href="#/dashboard">
          <span className="brand-mark" aria-hidden="true">
            <span className="material-symbols-outlined">terminal</span>
          </span>
          <span className="brand-name">Roman Urdu Compiler</span>
        </a>
        <nav className="topbar-nav" aria-label="Top navigation">
          {NAV.map((item, index) => (
            <a
              key={`${item.label}-${index}`}
              href={`#/${item.route}`}
              className={item.match.includes(active) ? 'active' : undefined}
            >
              {item.label}
            </a>
          ))}
        </nav>
      </div>

      <div className="row">
        <div className="user-chip">
          <span className="avatar" aria-hidden="true">
            {initials(userName)}
          </span>
          <span className="text-label-md">{userName}</span>
        </div>
      </div>
    </header>
  )
}
