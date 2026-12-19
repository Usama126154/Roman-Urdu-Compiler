import { useState } from 'react'
import { Badge } from '../components/Badge'
import { Card } from '../components/Card'
import { DataTable } from '../components/DataTable'
import { formatTimestamp } from '../design/history'
import type { HistoryEntry, ProgramStatus } from '../design/history'
import './screens.css'

interface HistoryScreenProps {
  programs: HistoryEntry[]
  onOpenProgram: (entry: HistoryEntry) => void
  onDeleteProgram: (entry: HistoryEntry) => void
  onClearAll: () => void
  onNewProgram: () => void
}

type Filter = 'all' | ProgramStatus

/** The program history screen: search, filters and an interactive table. */
export function HistoryScreen({
  programs,
  onOpenProgram,
  onDeleteProgram,
  onClearAll,
  onNewProgram,
}: HistoryScreenProps) {
  const [query, setQuery] = useState('')
  const [filter, setFilter] = useState<Filter>('all')

  const compiledCount = programs.filter((entry) => entry.status === 'compiled').length
  const errorCount = programs.length - compiledCount

  const needle = query.trim().toLowerCase()
  const visible = programs.filter((entry) => {
    if (filter !== 'all' && entry.status !== filter) return false
    if (needle.length === 0) return true
    return (
      entry.name.toLowerCase().includes(needle) || entry.source.toLowerCase().includes(needle)
    )
  })

  const filters: { id: Filter; label: string }[] = [
    { id: 'all', label: `All (${programs.length})` },
    { id: 'compiled', label: `Compiled (${compiledCount})` },
    { id: 'error', label: `Errors (${errorCount})` },
  ]

  return (
    <>
      <div className="page-head page-head-lg">
        <div className="stack-sm">
          <h1 className="text-headline-lg">My Programs</h1>
          <p className="text-body-md text-muted">
            Programs are stored in this browser only — there is no server-side storage.
          </p>
        </div>
        <div className="row">
          {programs.length > 0 ? (
            <button type="button" className="btn btn-tertiary" onClick={onClearAll}>
              <span className="material-symbols-outlined" aria-hidden="true">
                delete_sweep
              </span>
              Clear history
            </button>
          ) : null}
          <button type="button" className="btn btn-primary" onClick={onNewProgram}>
            <span className="material-symbols-outlined" aria-hidden="true">
              add
            </span>
            New Program
          </button>
        </div>
      </div>

      <div className="workspace-toolbar">
        <div className="search-field">
          <label className="sr-only" htmlFor="history-search">
            Search programs
          </label>
          <div className="input-wrap">
            <span className="material-symbols-outlined" aria-hidden="true">
              search
            </span>
            <input
              id="history-search"
              className="input"
              type="search"
              value={query}
              placeholder="Search programs or source…"
              onChange={(event) => setQuery(event.target.value)}
            />
          </div>
        </div>

        <div className="filter-pills" role="group" aria-label="Filter programs">
          {filters.map((option) => (
            <button
              key={option.id}
              type="button"
              className={option.id === filter ? 'chip active' : 'chip'}
              aria-pressed={option.id === filter}
              onClick={() => setFilter(option.id)}
            >
              {option.label}
            </button>
          ))}
        </div>
      </div>

      {programs.length === 0 ? (
        <Card>
          <div className="panel-empty">
            No programs saved yet. Write a program in the workspace and choose “Save Program”.
          </div>
        </Card>
      ) : (
        <DataTable
          columns={[
            {
              key: 'name',
              label: 'Program Name',
              render: (entry: HistoryEntry) => (
                <div className="stack-sm">
                  <span className="bold">{entry.name}</span>
                  <span className="text-code-sm text-muted">{entry.name}.alpha</span>
                </div>
              ),
            },
            {
              key: 'lines',
              label: 'Lines',
              align: 'right',
              render: (entry: HistoryEntry) => <span className="num">{entry.lines}</span>,
            },
            {
              key: 'compiled',
              label: 'Last Compiled',
              render: (entry: HistoryEntry) => (
                <span className="text-body-sm text-muted">
                  {formatTimestamp(entry.lastCompiled)}
                </span>
              ),
            },
            {
              key: 'status',
              label: 'Status',
              render: (entry: HistoryEntry) => (
                <Badge
                  tone={entry.status === 'compiled' ? 'success' : 'error'}
                  icon={entry.status === 'compiled' ? 'check_circle' : 'error'}
                >
                  {entry.status === 'compiled' ? 'Compiled' : 'Error'}
                </Badge>
              ),
            },
            {
              key: 'actions',
              label: 'Actions',
              align: 'right',
              render: (entry: HistoryEntry) => (
                <div className="row" style={{ justifyContent: 'flex-end' }}>
                  <button
                    type="button"
                    className="btn btn-secondary btn-sm"
                    onClick={(event) => {
                      event.stopPropagation()
                      onOpenProgram(entry)
                    }}
                  >
                    Open
                  </button>
                  <button
                    type="button"
                    className="btn btn-tertiary btn-sm"
                    onClick={(event) => {
                      event.stopPropagation()
                      onDeleteProgram(entry)
                    }}
                  >
                    Delete
                  </button>
                </div>
              ),
            },
          ]}
          rows={visible}
          rowKey={(entry) => entry.id}
          onRowClick={onOpenProgram}
          emptyMessage="No programs match the current search or filter."
        />
      )}
    </>
  )
}
