import { Badge } from '../components/Badge'
import { Card, MetricCard } from '../components/Card'
import { formatTimestamp } from '../design/history'
import type { HistoryEntry } from '../design/history'
import type { ExampleProgram } from '../design/types'
import './screens.css'

interface DashboardScreenProps {
  userName: string
  programs: HistoryEntry[]
  examples: ExampleProgram[]
  onNewProgram: () => void
  onOpenProgram: (entry: HistoryEntry) => void
  onLoadExample: (example: ExampleProgram) => void
}

/** The main dashboard: workspace metrics, recent programs and examples. */
export function DashboardScreen({
  userName,
  programs,
  examples,
  onNewProgram,
  onOpenProgram,
  onLoadExample,
}: DashboardScreenProps) {
  const total = programs.length
  const compiled = programs.filter((entry) => entry.status === 'compiled').length
  const passRate = total === 0 ? 0 : Math.round((compiled / total) * 100)
  const recent = programs.slice(0, 3)

  return (
    <>
      <div className="page-head page-head-lg">
        <div className="stack-sm">
          <h1 className="text-headline-lg">Welcome back, {userName}</h1>
          <p className="text-body-md text-muted">
            Continue writing Roman Urdu programs or inspect your latest compilation
            diagnostics.
          </p>
        </div>
        <button type="button" className="btn btn-primary" onClick={onNewProgram}>
          <span className="material-symbols-outlined" aria-hidden="true">
            add
          </span>
          Create New Program
        </button>
      </div>

      <section className="grid grid-3">
        <Card elevation className="card-action">
          <div className="card-row">
            <div className="stack-sm">
              <h2 className="text-title-lg">Create New Program</h2>
              <p className="text-body-sm text-muted">Open a blank .alpha workspace</p>
            </div>
            <span className="card-icon" aria-hidden="true">
              <span className="material-symbols-outlined">edit_note</span>
            </span>
          </div>
          <div className="card-footer">
            <button type="button" className="link" onClick={onNewProgram}>
              Launch IDE →
            </button>
          </div>
        </Card>

        <MetricCard
          label="Total Programs"
          value={total}
          icon="folder_code"
          tone="subtle"
          hint="Saved in this browser"
        />

        <MetricCard
          label="Successfully Compiled"
          value={`${compiled} / ${total}`}
          icon="check_circle"
          tone="success"
          hint={total === 0 ? 'No programs yet' : `${passRate}% pass rate`}
        />
      </section>

      <section className="stack-sm">
        <div className="spread">
          <h2 className="text-headline-md">Recent Programs</h2>
          <a className="link" href="#/history">
            View all history →
          </a>
        </div>

        {recent.length === 0 ? (
          <Card>
            <div className="panel-empty">
              No saved programs yet. Write one in the workspace and press “Save Program”.
            </div>
          </Card>
        ) : (
          <div className="grid grid-3">
            {recent.map((entry) => (
              <button
                type="button"
                className="card card-elevated card-interactive"
                key={entry.id}
                onClick={() => onOpenProgram(entry)}
              >
                <div className="card-row">
                  <div className="stack-sm">
                    <h3 className="text-title-md">{entry.name}</h3>
                    <p className="text-code-sm text-muted">{entry.name}.alpha</p>
                  </div>
                  <Badge tone={entry.status === 'compiled' ? 'success' : 'error'}>
                    {entry.status === 'compiled' ? 'Compiled' : 'Error'}
                  </Badge>
                </div>
                <p className="text-body-sm text-muted">
                  Updated {formatTimestamp(entry.lastCompiled)} · {entry.lines} lines
                </p>
              </button>
            ))}
          </div>
        )}
      </section>

      <section className="stack-sm">
        <h2 className="text-headline-md">Quick Access to Example Programs</h2>
        <div className="grid grid-2">
          {examples.map((example) => (
            <Card key={example.name} className="card-row">
              <div className="stack-sm">
                <h3 className="text-title-md">{example.name}</h3>
                <p className="text-body-sm text-muted">{example.description}</p>
              </div>
              <button
                type="button"
                className="btn btn-secondary btn-sm"
                onClick={() => onLoadExample(example)}
              >
                Load Example
              </button>
            </Card>
          ))}
        </div>
      </section>
    </>
  )
}
