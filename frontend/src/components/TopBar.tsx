import { useEffect, useState } from 'react'

const THEME_KEY = 'roman-urdu-compiler:theme'

type Theme = 'light' | 'dark'

function readTheme(): Theme {
  try {
    return window.localStorage.getItem(THEME_KEY) === 'dark' ? 'dark' : 'light'
  } catch {
    return 'light'
  }
}

/** The greeting header shown above every signed-in screen. */
export function TopBar() {
  const [theme, setTheme] = useState<Theme>(readTheme)

  useEffect(() => {
    document.documentElement.dataset.theme = theme
    try {
      window.localStorage.setItem(THEME_KEY, theme)
    } catch {
      /* Storage may be unavailable; the choice simply does not persist. */
    }
  }, [theme])

  const next: Theme = theme === 'dark' ? 'light' : 'dark'

  return (
    <header className="topbar">
      <div className="greeting">
        <span className="greeting-emoji" aria-hidden="true">
          👋
        </span>
        <span className="greeting-text">
          <span className="greeting-title">Assalam o Alaikum!</span>
          <span className="greeting-sub">Roman Urdu Compiler mein aap ka khush aamdeed hai.</span>
        </span>
      </div>

      <div className="topbar-right">
        <span className="status-pill">
          <span className="dot dot-success" aria-hidden="true" />
          Online
        </span>
        <span className="divider-v" aria-hidden="true" />
        <button
          type="button"
          className="icon-btn"
          onClick={() => setTheme(next)}
          aria-label={`Switch to ${next} theme`}
          title={`Switch to ${next} theme`}
        >
          <span className="material-symbols-outlined" aria-hidden="true">
            {theme === 'dark' ? 'light_mode' : 'dark_mode'}
          </span>
        </button>
      </div>
    </header>
  )
}
