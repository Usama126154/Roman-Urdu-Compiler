import type { ExampleProgram, Route } from '../design/types'
import type { HistoryEntry } from '../design/history'

interface SidebarProps {
  active: Route
  recent: HistoryEntry[]
  examples: ExampleProgram[]
  onNewProgram: () => void
  onOpenProgram: (entry: HistoryEntry) => void
  onLoadExample: (example: ExampleProgram) => void
}

const NAV: { route: Route; label: string; icon: string }[] = [
  { route: 'history', label: 'My Programs', icon: 'folder_open' },
  { route: 'workspace', label: 'Compiler Workspace', icon: 'code' },
  { route: 'results', label: 'Compilation Results', icon: 'analytics' },
  { route: 'docs', label: 'Compiler Documentation', icon: 'menu_book' },
]

/** The application sidebar: new program, navigation, recent programs and examples. */
export function Sidebar({
  active,
  recent,
  examples,
  onNewProgram,
  onOpenProgram,
  onLoadExample,
}: SidebarProps) {
  return (
    <aside className="sidebar">
      <div className="sidebar-top">
        <button type="button" className="btn btn-primary btn-block" onClick={onNewProgram}>
          <span className="material-symbols-outlined" aria-hidden="true">
            add
          </span>
          New Program
        </button>

        <nav className="sidebar-nav" aria-label="Sidebar">
          {NAV.map((item) => (
            <a
              key={item.label}
              href={`#/${item.route}`}
              className={item.route === active ? 'sidebar-link active' : 'sidebar-link'}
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
              className="sidebar-link"
              onClick={() => onLoadExample(example)}
            >
              <span className="material-symbols-outlined" aria-hidden="true">
                lightbulb
              </span>
              {example.name}
            </button>
          ))}
        </div>
      </div>

      <a className="sidebar-link" href="#/docs">
        <span className="material-symbols-outlined" aria-hidden="true">
          settings
        </span>
        Settings
      </a>
    </aside>
  )
}
