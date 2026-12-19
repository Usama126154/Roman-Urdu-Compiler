import { Card } from '../components/Card'
import { CodeEditor } from '../components/CodeEditor'
import { CompilationResults } from '../components/CompilationResults'
import type { CompileResponse } from '../design/types'
import './screens.css'

interface DashboardScreenProps {
  source: string
  onSourceChange: (value: string) => void
  stdin: string
  onStdinChange: (value: string) => void
  result: CompileResponse | null
  busy: boolean
  apiError: string | null
  durationMs: number | null
  onCompile: () => void
  onRun: () => void
  onSave: () => void
  onClear: () => void
}

const FEATURES = [
  { icon: 'bolt', title: 'Fast Compilation', body: 'Get results in milliseconds' },
  { icon: 'verified_user', title: 'Accurate Analysis', body: 'Detect errors precisely' },
  { icon: 'menu_book', title: 'Rich Documentation', body: 'Learn with ease' },
  { icon: 'star', title: 'Developer Friendly', body: 'Built for your success' },
]

/** Reflects the real compiler response — never fabricated metrics. */
function ResultBanner({ result, busy }: { result: CompileResponse | null; busy: boolean }) {
  if (busy) {
    return (
      <div className="results-banner neutral">
        <span className="results-banner-icon" aria-hidden="true">
          <span className="material-symbols-outlined">hourglass_top</span>
        </span>
        <div>
          <p className="results-banner-title">Compiling…</p>
          <p className="results-banner-sub">Running the compiler pipeline.</p>
        </div>
      </div>
    )
  }

  if (result === null) {
    return (
      <div className="results-banner neutral">
        <span className="results-banner-icon" aria-hidden="true">
          <span className="material-symbols-outlined">edit_note</span>
        </span>
        <div>
          <p className="results-banner-title">Nothing compiled yet</p>
          <p className="results-banner-sub">Write a program, then press Compile or Run.</p>
        </div>
      </div>
    )
  }

  if (result.ok) {
    return (
      <div className="results-banner">
        <span className="results-banner-icon" aria-hidden="true">
          <span className="material-symbols-outlined">check_circle</span>
        </span>
        <div>
          <p className="results-banner-title">Compilation Successful!</p>
          <p className="results-banner-sub">
            {result.execute ? 'Program executed successfully.' : 'No errors found.'}
          </p>
        </div>
      </div>
    )
  }

  const count = result.errors.length
  return (
    <div className="results-banner error">
      <span className="results-banner-icon" aria-hidden="true">
        <span className="material-symbols-outlined">error</span>
      </span>
      <div>
        <p className="results-banner-title">Compilation Failed</p>
        <p className="results-banner-sub">
          {count} error{count === 1 ? '' : 's'} found. See the Error Handling tab.
        </p>
      </div>
    </div>
  )
}

/** The main dashboard: hero banner, live editor and compilation results. */
export function DashboardScreen({
  source,
  onSourceChange,
  stdin,
  onStdinChange,
  result,
  busy,
  apiError,
  durationMs,
  onCompile,
  onRun,
  onSave,
  onClear,
}: DashboardScreenProps) {
  return (
    <>
      <section className="hero-banner">
        <img className="hero-banner-art" src="/illustrations/hero-laptop.svg" alt="" />
        <div className="hero-banner-copy">
          <h1 className="hero-banner-title">
            Roman Urdu <span className="accent">Compiler</span>
          </h1>
          <p className="hero-banner-tagline">Likhiye • Compile kijiyee • Result dekhiye</p>
        </div>
        <p className="hero-banner-quote">“Apni zubaan mein programming ka maza lijiye!”</p>
      </section>

      <section className="dash-workspace">
        <Card className="dash-card">
          <div className="dash-card-head">
            <div className="dash-card-title">
              <span className="material-symbols-outlined" aria-hidden="true">
                code
              </span>
              Code Editor
            </div>
            <div className="row">
              <a className="btn btn-secondary btn-sm" href="#/history">
                <span className="material-symbols-outlined" aria-hidden="true">
                  folder_open
                </span>
                Open File
              </a>
              <button type="button" className="btn btn-secondary btn-sm" onClick={onSave}>
                <span className="material-symbols-outlined" aria-hidden="true">
                  save
                </span>
                Save
              </button>
              <a
                className="icon-btn"
                href="#/workspace"
                aria-label="Open in workspace"
                title="Open in workspace"
              >
                <span className="material-symbols-outlined" aria-hidden="true">
                  open_in_full
                </span>
              </a>
            </div>
          </div>

          <CodeEditor
            id="dashboard-source-editor"
            value={source}
            onChange={onSourceChange}
            showHeader={false}
          />

          <div className="row dash-editor-actions">
            <button type="button" className="btn btn-primary" onClick={onCompile} disabled={busy}>
              <span className="material-symbols-outlined" aria-hidden="true">
                build
              </span>
              Compile
            </button>
            <button type="button" className="btn btn-secondary" onClick={onRun} disabled={busy}>
              <span className="material-symbols-outlined" aria-hidden="true">
                play_arrow
              </span>
              Run
            </button>
            <button type="button" className="btn btn-tertiary" onClick={onClear}>
              <span className="material-symbols-outlined" aria-hidden="true">
                delete_outline
              </span>
              Clear
            </button>
          </div>
        </Card>

        <Card className="dash-card">
          <div className="dash-card-head">
            <div className="dash-card-title">
              <span className="material-symbols-outlined" aria-hidden="true">
                bar_chart
              </span>
              Compilation Results
            </div>
          </div>

          {apiError !== null ? (
            <div className="results-banner error">
              <span className="results-banner-icon" aria-hidden="true">
                <span className="material-symbols-outlined">cloud_off</span>
              </span>
              <div>
                <p className="results-banner-title">API request failed</p>
                <p className="results-banner-sub">{apiError}</p>
              </div>
            </div>
          ) : (
            <ResultBanner result={result} busy={busy} />
          )}

          <CompilationResults
            result={result}
            busy={busy}
            stdin={stdin}
            onStdinChange={onStdinChange}
            onRun={onRun}
          />

          {result !== null && durationMs !== null ? (
            <p className="text-body-sm text-muted tabular">Round-trip: {durationMs} ms</p>
          ) : null}
        </Card>
      </section>

      <section className="feature-grid">
        {FEATURES.map((feature) => (
          <Card key={feature.title} elevation className="feature-tile">
            <span className="card-icon subtle" aria-hidden="true">
              <span className="material-symbols-outlined">{feature.icon}</span>
            </span>
            <div className="stack-sm feature-tile-copy">
              <h3 className="text-title-md">{feature.title}</h3>
              <p className="feature-tile-body">{feature.body}</p>
            </div>
            <span className="feature-chevron" aria-hidden="true">
              <span className="material-symbols-outlined">chevron_right</span>
            </span>
          </Card>
        ))}
      </section>
    </>
  )
}
