import { Badge } from '../components/Badge'
import { Card } from '../components/Card'
import { CompilationResults } from '../components/CompilationResults'
import type { AstNode, CompileResponse } from '../design/types'
import './screens.css'

interface ResultsScreenProps {
  programName: string
  result: CompileResponse | null
  busy: boolean
  durationMs: number | null
  apiError: string | null
  stdin: string
  onStdinChange: (value: string) => void
  onRun: () => void
}

function isAstNodeLike(value: unknown): boolean {
  return (
    typeof value === 'object' &&
    value !== null &&
    typeof (value as { node?: unknown }).node === 'string'
  )
}

function countValue(value: unknown): number {
  if (value === null || value === undefined) return 0
  if (Array.isArray(value)) return value.reduce<number>((sum, item) => sum + countValue(item), 0)
  if (isAstNodeLike(value)) return countAstNodes(value as AstNode)
  return 0
}

function countAstNodes(node: AstNode): number {
  let count = 1
  for (const [key, value] of Object.entries(node)) {
    if (key === 'node' || key === 'line' || key === 'column') continue
    count += countValue(value)
  }
  return count
}

function tacInstructionCount(result: CompileResponse): number {
  if (result.tac === null) return 0
  const fnCount = Object.values(result.tac.functions).reduce(
    (sum, fn) => sum + fn.instructions.length,
    0,
  )
  return result.tac.main.instructions.length + fnCount
}

function Metric({ label, value, hint }: { label: string; value: string; hint: string }) {
  return (
    <Card elevation className="stack-sm">
      <span className="text-label-sm text-muted">{label}</span>
      <p className="text-headline-md tabular">{value}</p>
      <span className="text-body-sm text-muted">{hint}</span>
    </Card>
  )
}

/** The compilation results screen: pipeline metrics plus the phase detail tabs. */
export function ResultsScreen({
  programName,
  result,
  busy,
  durationMs,
  apiError,
  stdin,
  onStdinChange,
  onRun,
}: ResultsScreenProps) {
  const tokenCount = result?.tokens?.length ?? 0
  const astCount = result?.ast != null ? countAstNodes(result.ast) : 0
  const tacCount = result !== null ? tacInstructionCount(result) : 0
  const steps = result?.execution?.steps ?? null

  return (
    <>
      <div className="page-head page-head-lg">
        <div className="stack-sm">
          <div className="row">
            <h1 className="text-headline-lg">Compilation Results</h1>
            {busy ? (
              <Badge tone="accent" icon="hourglass_top">
                Compiling…
              </Badge>
            ) : result === null ? (
              <Badge tone="neutral" icon="edit">
                Nothing compiled yet
              </Badge>
            ) : result.ok ? (
              <Badge tone="success" icon="check_circle">
                {result.execute ? 'Execution succeeded' : 'Build succeeded'}
              </Badge>
            ) : (
              <Badge tone="error" icon="error">
                {result.errors.length} error{result.errors.length === 1 ? '' : 's'}
              </Badge>
            )}
          </div>
          <p className="text-body-md text-muted">
            Inspecting <span className="text-code-sm bold">{programName}</span>
            {durationMs !== null ? ` · rounded in ${durationMs} ms` : ''}
          </p>
        </div>
        <a className="btn btn-secondary" href="#/workspace">
          <span className="material-symbols-outlined" aria-hidden="true">
            code
          </span>
          Back to Editor
        </a>
      </div>

      {apiError !== null ? (
        <div className="error-row">
          <div className="error-head">
            <Badge tone="error" icon="cloud_off">
              API request failed
            </Badge>
          </div>
          <p className="error-msg">{apiError}</p>
          <p className="error-msg">
            Start the backend with <code className="text-code-sm">python -m roman_urdu.api</code>{' '}
            and try again.
          </p>
        </div>
      ) : null}

      {result === null && apiError === null ? (
        <Card>
          <div className="panel-empty">
            Nothing has been compiled yet. Open the workspace, then press Compile or Run.
          </div>
        </Card>
      ) : null}

      {result !== null ? (
        <>
          <section className="grid grid-4">
            <Metric
              label="Lexical Tokens"
              value={String(tokenCount)}
              hint={result.stage === 'lexer' ? 'Partial (lexical error)' : 'All lexemes scanned'}
            />
            <Metric
              label="AST Nodes"
              value={String(astCount)}
              hint={result.ast !== null ? 'Grammar verified' : 'Not produced'}
            />
            <Metric
              label="TAC Instructions"
              value={String(tacCount)}
              hint={result.tac !== null ? 'Three-address code' : 'Not produced'}
            />
            <Metric
              label="Execution Steps"
              value={steps === null ? '—' : String(steps)}
              hint={result.execute ? 'Interpreter steps' : 'Compile only'}
            />
          </section>

          <CompilationResults
            result={result}
            busy={busy}
            stdin={stdin}
            onStdinChange={onStdinChange}
            onRun={onRun}
          />
        </>
      ) : null}
    </>
  )
}
