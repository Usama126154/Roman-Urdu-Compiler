import { useState } from 'react'
import type { ReactNode } from 'react'
import type {
  AstNode,
  CompileResponse,
  CompilerErrorInfo,
  ExecutionInfo,
  FunctionInfo,
  ScopeInfo,
  SymbolTableInfo,
  TacFunctionInfo,
  TacInfo,
  TokenInfo,
} from '../design/types'
import {
  fieldLabel,
  isControlNode,
  nodeLabel,
  scopeKindLabel,
  stageLabel,
  tokenDisplay,
  tokenValue,
  variableKindLabel,
} from '../design/labels'
import type { SyntaxTone } from '../design/labels'
import { Badge } from './Badge'
import { Button } from './Button'
import { DataTable } from './DataTable'
import { Tabs } from './Tabs'

interface CompilationResultsProps {
  result: CompileResponse | null
  busy: boolean
  stdin: string
  onStdinChange: (value: string) => void
  onRun: () => void
}

const TONE_BADGE: Record<SyntaxTone, string> = {
  keyword: 'badge-accent',
  type: 'badge-neutral',
  builtin: 'badge-neutral',
  string: 'badge-success',
  number: 'badge-warning',
  plain: 'badge-neutral',
}

const TONE_TEXT: Record<SyntaxTone, string> = {
  keyword: 'text-syntax-keyword',
  type: 'text-syntax-type',
  builtin: 'text-syntax-builtin',
  string: 'text-syntax-string',
  number: 'text-syntax-number',
  plain: 'text-muted',
}

function tabForStage(result: CompileResponse): string {
  if (!result.ok) {
    if (result.stage === 'lexer') return 'lexical'
    if (result.stage === 'parser') return 'syntax'
    if (result.stage === 'semantic') return 'semantic'
    if (result.stage === 'codegen') return 'tac'
    if (result.stage === 'execution') return 'execution'
    return 'errors'
  }
  return result.execute ? 'execution' : 'tac'
}

function PanelHead({ title, status }: { title: string; status: ReactNode }) {
  return (
    <div className="spread">
      <span className="text-body-sm text-muted">{title}</span>
      {status}
    </div>
  )
}

function PassBadge({ ok, pass, fail }: { ok: boolean; pass: string; fail: string }) {
  return ok ? (
    <Badge tone="success" icon="check_circle">
      {pass}
    </Badge>
  ) : (
    <Badge tone="error" icon="error">
      {fail}
    </Badge>
  )
}

function MissingArtifact({ message }: { message: string }) {
  return <div className="panel-empty">{message}</div>
}

/* ------------------------------------------------------------------ */
/* Lexical analysis                                                    */
/* ------------------------------------------------------------------ */
function TokenTable({ tokens }: { tokens: TokenInfo[] }) {
  return (
    <DataTable
      columns={[
        {
          key: 'type',
          label: 'Token type',
          render: (token) => {
            const display = tokenDisplay(token)
            return (
              <div className="row">
                <span className={`badge ${TONE_BADGE[display.tone]}`}>{display.category}</span>
                <span className="text-code-sm text-muted">{token.type}</span>
              </div>
            )
          },
        },
        {
          key: 'lexeme',
          label: 'Lexeme',
          render: (token) => {
            const display = tokenDisplay(token)
            return (
              <span className={`text-code-sm bold ${TONE_TEXT[display.tone]}`}>
                {token.lexeme || '—'}
              </span>
            )
          },
        },
        {
          key: 'literal',
          label: 'Value',
          render: (token) => <span className="text-code-sm text-muted">{tokenValue(token)}</span>,
        },
        {
          key: 'position',
          label: 'Line · Col',
          render: (token) => (
            <span className="text-code-sm text-muted tabular">
              {token.line} · {token.column}
            </span>
          ),
        },
      ]}
      rows={tokens}
      rowKey={(token) => `${token.line}:${token.column}:${token.type}`}
      emptyMessage="No tokens were produced."
    />
  )
}

function LexicalPanel({ result }: { result: CompileResponse | null }) {
  if (result === null) return <MissingArtifact message="Compile a program to see its tokens." />
  const tokens = result.tokens
  if (tokens === null) return <MissingArtifact message="No tokens were produced." />
  const ok = result.stage !== 'lexer'
  return (
    <div className="stack-sm">
      <PanelHead
        title={
          ok
            ? `${tokens.length} tokens scanned`
            : `${tokens.length} tokens scanned before the lexical error (partial)`
        }
        status={<PassBadge ok={ok} pass="Lexical phase passed" fail="Lexical error" />}
      />
      <TokenTable tokens={tokens} />
    </div>
  )
}

/* ------------------------------------------------------------------ */
/* Syntax analysis (AST)                                               */
/* ------------------------------------------------------------------ */
function isAstNode(value: unknown): value is AstNode {
  return (
    typeof value === 'object' &&
    value !== null &&
    typeof (value as { node?: unknown }).node === 'string'
  )
}

function formatPrimitive(value: unknown): string {
  if (typeof value === 'string') return value
  if (typeof value === 'number' || typeof value === 'boolean') return String(value)
  return JSON.stringify(value)
}

interface AstChild {
  label: string
  node: AstNode
}

interface AstValue {
  label: string
  text: string
}

function collectFields(
  label: string,
  value: unknown,
  children: AstChild[],
  values: AstValue[],
): void {
  if (value === null || value === undefined) return
  if (isAstNode(value)) {
    children.push({ label, node: value })
    return
  }
  if (Array.isArray(value)) {
    const items = value.filter((item) => item !== null && item !== undefined)
    if (items.length === 0) return
    if (items.every(isAstNode)) {
      items.forEach((item, index) => {
        children.push({
          label: items.length > 1 ? `${label} ${index + 1}` : label,
          node: item as AstNode,
        })
      })
      return
    }
    if (items.every((item) => Array.isArray(item))) {
      items.forEach((item, index) => collectFields(`${label} ${index + 1}`, item, children, values))
      return
    }
    values.push({ label, text: items.map(formatPrimitive).join(', ') })
    return
  }
  values.push({ label, text: formatPrimitive(value) })
}

function AstTreeNode({ node, root = false }: { node: AstNode; root?: boolean }) {
  const children: AstChild[] = []
  const values: AstValue[] = []
  for (const [key, value] of Object.entries(node)) {
    if (key === 'node' || key === 'line' || key === 'column') continue
    collectFields(fieldLabel(key), value, children, values)
  }

  const tagClass = root ? 'ast-tag root' : isControlNode(node.node) ? 'ast-tag control' : 'ast-tag'

  return (
    <div className="ast-tree">
      <div className="ast-node">
        <span className={tagClass}>{node.node}</span>
        <span className="ast-label">{nodeLabel(node.node)}</span>
        {node.line !== null ? <span className="ast-pos">Ln {node.line}</span> : null}
      </div>
      {values.map((value) => (
        <div className="ast-children" key={`${value.label}-${value.text}`}>
          <div className="ast-node">
            <span className="ast-label text-muted">{value.label}:</span>
            <span className="ast-label">{value.text}</span>
          </div>
        </div>
      ))}
      {children.map((child, index) => (
        <div className="ast-children" key={`${child.label}-${index}`}>
          <div className="ast-node">
            <span className="ast-label text-muted">{child.label}</span>
          </div>
          <AstTreeNode node={child.node} />
        </div>
      ))}
    </div>
  )
}

function SyntaxPanel({ result }: { result: CompileResponse | null }) {
  if (result === null) return <MissingArtifact message="Compile a program to see its AST." />
  const tree = result.ast
  if (tree === null) return <MissingArtifact message="No AST was produced." />
  const ok = result.stage !== 'parser'
  return (
    <div className="stack-sm">
      <PanelHead
        title={`Abstract syntax tree · root ${tree.node}`}
        status={<PassBadge ok={ok} pass="Syntax valid" fail="Parse error" />}
      />
      <AstTreeNode node={tree} root />
    </div>
  )
}

/* ------------------------------------------------------------------ */
/* Semantic analysis                                                   */
/* ------------------------------------------------------------------ */
function SemanticPanel({ result }: { result: CompileResponse | null }) {
  if (result === null) return <MissingArtifact message="Compile a program to check semantics." />
  const table: SymbolTableInfo | null = result.symbolTable
  if (table === null) return <MissingArtifact message="Semantic analysis did not run." />
  const ok = result.stage !== 'semantic'
  const variableCount = table.scopes.reduce((total, scope) => total + scope.variables.length, 0)

  return (
    <div className="stack-sm">
      <PanelHead
        title={`${table.scopes.length} scopes · ${variableCount} variables · ${table.functions.length} functions`}
        status={<PassBadge ok={ok} pass="Semantic check passed" fail="Semantic errors" />}
      />

      {table.functions.length > 0 ? (
        <DataTable
          columns={[
            {
              key: 'name',
              label: 'Function',
              render: (fn: FunctionInfo) => <span className="text-code-sm bold">{fn.name}</span>,
            },
            {
              key: 'params',
              label: 'Parameters',
              render: (fn: FunctionInfo) => (
                <span className="text-code-sm text-muted">
                  {fn.params.length === 0
                    ? '—'
                    : fn.params.map((param) => `${param.type} ${param.name}`).join(', ')}
                </span>
              ),
            },
            {
              key: 'return',
              label: 'Returns',
              render: (fn: FunctionInfo) => (
                <span className="text-code-sm text-syntax-type bold">{fn.returnType}</span>
              ),
            },
          ]}
          rows={table.functions}
          rowKey={(fn) => fn.name}
        />
      ) : null}

      <DataTable
        columns={[
          {
            key: 'scope',
            label: 'Scope',
            render: (scope: ScopeInfo) => (
              <div className="row">
                <span className="text-code-sm bold">{scope.label}</span>
                {scope.line !== null ? (
                  <span className="text-code-sm text-muted">Ln {scope.line}</span>
                ) : null}
              </div>
            ),
          },
          {
            key: 'kind',
            label: 'Kind',
            render: (scope: ScopeInfo) => (
              <span className="text-code-sm text-muted">{scopeKindLabel(scope.kind)}</span>
            ),
          },
          {
            key: 'parent',
            label: 'Parent',
            render: (scope: ScopeInfo) => (
              <span className="text-code-sm text-muted tabular">
                {scope.parentId === null ? '—' : `#${scope.parentId}`}
              </span>
            ),
          },
          {
            key: 'variables',
            label: 'Variables',
            render: (scope: ScopeInfo) =>
              scope.variables.length === 0 ? (
                <span className="text-code-sm text-muted">—</span>
              ) : (
                <div className="row">
                  {scope.variables.map((variable) => (
                    <span
                      className="badge badge-neutral"
                      key={`${scope.id}-${variable.name}`}
                      title={variableKindLabel(variable.kind)}
                    >
                      {variable.name}: {variable.type}
                    </span>
                  ))}
                </div>
              ),
          },
        ]}
        rows={table.scopes}
        rowKey={(scope) => String(scope.id)}
      />
    </div>
  )
}

/* ------------------------------------------------------------------ */
/* Code generation (TAC)                                               */
/* ------------------------------------------------------------------ */
function CodeBlock({ text, empty }: { text: string; empty: string }) {
  const lines = text.length === 0 ? [] : text.split('\n')
  if (lines.length === 0) return <MissingArtifact message={empty} />
  return (
    <div className="code-surface">
      <div className="split-code">
        <div className="line-numbers">
          {lines.map((_line, index) => (
            <div key={index}>{index + 1}</div>
          ))}
        </div>
        <pre>{text}</pre>
      </div>
    </div>
  )
}

function TacFunctionBlock({ fn }: { fn: TacFunctionInfo }) {
  return (
    <div className="stack-sm">
      <div className="spread">
        <span className="text-title-md">{fn.name}</span>
        <span className="text-code-sm text-muted tabular">
          {fn.returnType} · {fn.instructions.length} instructions ·{' '}
          {fn.params.length === 0 ? 'no parameters' : fn.params.join(', ')}
        </span>
      </div>
      <CodeBlock text={fn.text} empty="No instructions generated for this function." />
    </div>
  )
}

function CodegenPanel({ result }: { result: CompileResponse | null }) {
  if (result === null) return <MissingArtifact message="Compile a program to see its TAC." />
  const tac: TacInfo | null = result.tac
  if (tac === null) return <MissingArtifact message="No three-address code was produced." />
  return (
    <div className="stack-sm">
      <PanelHead
        title={`Three-address code · ${Object.keys(tac.functions).length + 1} functions`}
        status={<Badge tone="success" icon="check_circle">Code generated</Badge>}
      />
      <TacFunctionBlock fn={tac.main} />
      {Object.values(tac.functions).map((fn) => (
        <TacFunctionBlock key={fn.name} fn={fn} />
      ))}
    </div>
  )
}

/* ------------------------------------------------------------------ */
/* Execution                                                           */
/* ------------------------------------------------------------------ */
function ExecutionPanel({
  result,
  stdin,
  onStdinChange,
  onRun,
  busy,
}: {
  result: CompileResponse | null
  stdin: string
  onStdinChange: (value: string) => void
  onRun: () => void
  busy: boolean
}) {
  const execution: ExecutionInfo | null = result?.execution ?? null
  const failed =
    result !== null && result.stage === 'execution' && result.errors.length > 0

  return (
    <div className="stack-sm">
      <PanelHead
        title="Program input and execution result"
        status={
          execution === null ? (
            <Badge tone="neutral" icon="info">
              Not executed
            </Badge>
          ) : failed ? (
            <Badge tone="error" icon="error">
              Runtime error
            </Badge>
          ) : (
            <Badge tone="success" icon="check_circle">
              Executed
            </Badge>
          )
        }
      />

      <div className="field">
        <label className="field-label" htmlFor="stdin-input">
          Program input (stdin)
        </label>
        <textarea
          id="stdin-input"
          className="textarea"
          rows={4}
          value={stdin}
          placeholder={'One value per line, in the order the program calls lo(...)'}
          onChange={(event) => onStdinChange(event.target.value)}
        />
        <span className="field-hint">
          Each line is consumed by the next <code className="text-code-sm">lo(...)</code> call.
        </span>
      </div>

      <div className="row">
        <Button variant="primary" icon="play_arrow" onClick={onRun} disabled={busy || result === null}>
          {busy ? 'Running…' : 'Run program'}
        </Button>
      </div>

      {execution === null ? (
        <MissingArtifact message="Compile only — run the program to see its output." />
      ) : (
        <>
          {execution.output !== null ? (
            <div className="output-box">{execution.output.length === 0 ? '(no output)' : execution.output}</div>
          ) : (
            <div className="error-row">
              <div className="error-head">
                <Badge tone="error" icon="warning">
                  Output unavailable
                </Badge>
              </div>
              <p className="error-msg">
                {execution.note ??
                  'Execution stopped with a runtime error; partial output is not available.'}
              </p>
            </div>
          )}
          <div className="row">
            <Badge tone="neutral">
              {execution.steps === null ? 'steps: —' : `steps: ${execution.steps}`}
            </Badge>
            {execution.returnType !== null ? (
              <Badge tone="neutral">
                returns {execution.returnType}
                {execution.returnValue !== null ? `: ${execution.returnValue}` : ''}
              </Badge>
            ) : null}
          </div>
        </>
      )}
    </div>
  )
}

/* ------------------------------------------------------------------ */
/* Error handling                                                      */
/* ------------------------------------------------------------------ */
function ErrorRow({ error }: { error: CompilerErrorInfo }) {
  const where =
    error.line === null
      ? 'no position'
      : error.column === null
        ? `line ${error.line}`
        : `line ${error.line}, column ${error.column}`
  return (
    <div className="error-row">
      <div className="error-head">
        <Badge tone="error" icon="error">
          {error.kind}
        </Badge>
        <span className="text-code-sm text-muted">{where}</span>
      </div>
      <p className="error-msg">{error.message}</p>
    </div>
  )
}

function ErrorPanel({ result }: { result: CompileResponse | null }) {
  if (result === null) return <MissingArtifact message="Compile a program to see diagnostics." />
  if (result.errors.length === 0) {
    return (
      <div className="stack-sm">
        <PanelHead
          title="No errors reported"
          status={<Badge tone="success" icon="check_circle">Clean</Badge>}
        />
        <div className="output-box empty">The program compiled without any errors.</div>
      </div>
    )
  }
  return (
    <div className="stack-sm">
      <PanelHead
        title={`${result.errors.length} error(s) reported during ${stageLabel(result.stage)}`}
        status={
          <Badge tone="error" icon="error">
            {stageLabel(result.stage)}
          </Badge>
        }
      />
      {result.errors.map((error, index) => (
        <ErrorRow error={error} key={`${error.kind}-${index}`} />
      ))}
    </div>
  )
}

/* ------------------------------------------------------------------ */
/* Container                                                           */
/* ------------------------------------------------------------------ */
/** The 6-tab compiler phase panel shared by the workspace and results screens. */
export function CompilationResults({
  result,
  busy,
  stdin,
  onStdinChange,
  onRun,
}: CompilationResultsProps) {
  const [active, setActive] = useState('lexical')
  const [seenResult, setSeenResult] = useState<CompileResponse | null>(result)

  // Follow the phase that produced a fresh result without an effect:
  // adjust state during render when the `result` prop changes.
  if (result !== seenResult) {
    setSeenResult(result)
    if (result !== null) setActive(tabForStage(result))
  }

  const tokenCount = result?.tokens?.length ?? 0
  const errorCount = result?.errors.length ?? 0

  const tabs = [
    { id: 'lexical', label: `Lexical Analysis (${tokenCount})` },
    { id: 'syntax', label: 'Syntax Analysis (AST)' },
    { id: 'semantic', label: 'Semantic Analysis' },
    { id: 'tac', label: 'Code Generation (TAC)' },
    { id: 'execution', label: 'Execution' },
    { id: 'errors', label: `Error Handling (${errorCount})` },
  ]

  return (
    <Tabs tabs={tabs} active={active} onSelect={setActive}>
      {active === 'lexical' ? <LexicalPanel result={result} /> : null}
      {active === 'syntax' ? <SyntaxPanel result={result} /> : null}
      {active === 'semantic' ? <SemanticPanel result={result} /> : null}
      {active === 'tac' ? <CodegenPanel result={result} /> : null}
      {active === 'execution' ? (
        <ExecutionPanel
          result={result}
          stdin={stdin}
          onStdinChange={onStdinChange}
          onRun={onRun}
          busy={busy}
        />
      ) : null}
      {active === 'errors' ? <ErrorPanel result={result} /> : null}
    </Tabs>
  )
}
