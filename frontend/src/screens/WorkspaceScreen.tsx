import { Badge } from '../components/Badge'
import { CompilationResults } from '../components/CompilationResults'
import { countLines } from '../design/history'
import type { CompileResponse } from '../design/types'
import './screens.css'

interface WorkspaceScreenProps {
  programName: string
  onProgramNameChange: (value: string) => void
  source: string
  onSourceChange: (value: string) => void
  stdin: string
  onStdinChange: (value: string) => void
  result: CompileResponse | null
  busy: boolean
  notice: string | null
  onCompile: () => void
  onRun: () => void
  onSave: () => void
  onClear: () => void
}

function StatusBadge({ result, busy }: { result: CompileResponse | null; busy: boolean }) {
  if (busy) {
    return (
      <Badge tone="accent" icon="hourglass_top">
        Compiling…
      </Badge>
    )
  }
  if (result === null) {
    return (
      <Badge tone="neutral" icon="edit">
        Not compiled
      </Badge>
    )
  }
  if (result.ok) {
    return (
      <Badge tone="success" icon="check_circle">
        {result.execute ? 'Executed' : 'Compiled'}
      </Badge>
    )
  }
  return (
    <Badge tone="error" icon="error">
      {result.errors.length} error{result.errors.length === 1 ? '' : 's'}
    </Badge>
  )
}

/** The compiler workspace: program title, editor toolbar, source editor and results. */
export function WorkspaceScreen({
  programName,
  onProgramNameChange,
  source,
  onSourceChange,
  stdin,
  onStdinChange,
  result,
  busy,
  notice,
  onCompile,
  onRun,
  onSave,
  onClear,
}: WorkspaceScreenProps) {
  const lineCount = Math.max(countLines(source), 1)

  return (
    <>
      <section className="workspace-toolbar">
        <div className="row">
          <label className="sr-only" htmlFor="program-title">
            Program name
          </label>
          <input
            id="program-title"
            className="program-title"
            type="text"
            value={programName}
            onChange={(event) => onProgramNameChange(event.target.value)}
          />
          <StatusBadge result={result} busy={busy} />
        </div>

        <div className="row">
          <button type="button" className="btn btn-primary" onClick={onRun} disabled={busy}>
            <span className="material-symbols-outlined" aria-hidden="true">
              play_arrow
            </span>
            Run
          </button>
          <button type="button" className="btn btn-secondary" onClick={onCompile} disabled={busy}>
            <span className="material-symbols-outlined text-primary" aria-hidden="true">
              build
            </span>
            Compile
          </button>
          <button type="button" className="btn btn-secondary" onClick={onSave}>
            <span className="material-symbols-outlined" aria-hidden="true">
              save
            </span>
            Save Program
          </button>
          <button type="button" className="btn btn-tertiary" onClick={onClear}>
            <span className="material-symbols-outlined" aria-hidden="true">
              delete_outline
            </span>
            Clear
          </button>
        </div>
      </section>

      {notice !== null ? (
        <div className="badge badge-neutral" role="status">
          <span className="material-symbols-outlined" aria-hidden="true">
            info
          </span>
          {notice}
        </div>
      ) : null}

      <section className="editor-card" aria-label="Roman Urdu code editor">
        <div className="editor-head">
          <div className="editor-meta">
            <span className="text-label-sm text-muted">Roman Urdu source</span>
            <span className="text-code-sm text-muted tabular">
              UTF-8 · {lineCount} line{lineCount === 1 ? '' : 's'}
            </span>
          </div>
          <span className="text-label-sm text-syntax-keyword">
            Keywords: shuru, adad, jumla, dohrao, agar, warna_agar, warna, dikhao, khatam
          </span>
        </div>
        <div className="editor-surface">
          <div className="editor-gutter" aria-hidden="true">
            {Array.from({ length: lineCount }, (_unused, index) => (
              <div key={index}>{index + 1}</div>
            ))}
          </div>
          <textarea
            id="source-editor"
            className="editor-textarea"
            aria-label="Roman Urdu source code"
            spellCheck={false}
            value={source}
            onChange={(event) => onSourceChange(event.target.value)}
          />
        </div>
      </section>

      <CompilationResults
        result={result}
        busy={busy}
        stdin={stdin}
        onStdinChange={onStdinChange}
        onRun={onRun}
      />
    </>
  )
}
