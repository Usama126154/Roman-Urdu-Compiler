import { useCallback, useMemo, useRef, useState } from 'react'
import type { ChangeEvent, ReactNode, UIEvent } from 'react'
import { highlightToHtml } from '../design/highlight'

interface CodeEditorProps {
  value: string
  onChange: (value: string) => void
  id?: string
  ariaLabel?: string
  title?: string
  /** Optional extra text shown in the header, e.g. the keyword legend. */
  hint?: ReactNode
  /** Minimum editor height in pixels (content shorter than this is padded). */
  minHeight?: number
  /** Maximum editor height in pixels (content taller than this scrolls). */
  maxHeight?: number
  /** Render the built-in header row (title + meta). Set false to supply a
   *  custom header elsewhere, e.g. inside a dashboard card. */
  showHeader?: boolean
  spellCheck?: boolean
  className?: string
}

const LINE_HEIGHT = 26
const VERTICAL_PADDING = 32

function countLines(value: string): number {
  if (value.length === 0) return 1
  return value.split('\n').length
}

function caretPosition(value: string, index: number): { line: number; column: number } {
  const upto = value.slice(0, index)
  const line = upto.split('\n').length
  const lastBreak = upto.lastIndexOf('\n')
  return { line, column: index - lastBreak }
}

/**
 * Dark code editor with a synchronized highlight layer, line-number gutter and
 * transparent textarea. Reusable across the workspace and (future) dashboard.
 */
export function CodeEditor({
  value,
  onChange,
  id = 'code-editor',
  ariaLabel = 'Roman Urdu source code',
  title = 'Roman Urdu source',
  hint,
  minHeight = 280,
  maxHeight = 560,
  showHeader = true,
  spellCheck = false,
  className,
}: CodeEditorProps) {
  const textareaRef = useRef<HTMLTextAreaElement>(null)
  const preRef = useRef<HTMLPreElement>(null)
  const gutterRef = useRef<HTMLDivElement>(null)
  const [caret, setCaret] = useState({ line: 1, column: 1 })

  const lineCount = countLines(value)
  const html = useMemo(() => highlightToHtml(value), [value])
  const height = Math.min(Math.max(lineCount * LINE_HEIGHT + VERTICAL_PADDING, minHeight), maxHeight)

  const syncScroll = useCallback((event: UIEvent<HTMLTextAreaElement>) => {
    const el = event.currentTarget
    if (preRef.current) {
      preRef.current.scrollTop = el.scrollTop
      preRef.current.scrollLeft = el.scrollLeft
    }
    if (gutterRef.current) gutterRef.current.scrollTop = el.scrollTop
  }, [])

  const updateCaret = useCallback((): void => {
    const el = textareaRef.current
    if (el) setCaret(caretPosition(el.value, el.selectionStart))
  }, [])

  const handleChange = useCallback(
    (event: ChangeEvent<HTMLTextAreaElement>): void => {
      onChange(event.target.value)
      setCaret(caretPosition(event.target.value, event.target.selectionStart))
    },
    [onChange],
  )

  return (
    <div className={className ? `code-editor ${className}` : 'code-editor'} dir="ltr">
      {showHeader ? (
        <div className="code-editor-head">
          <div className="code-editor-title">
            <span className="material-symbols-outlined" aria-hidden="true">
              code
            </span>
            {title}
          </div>
          <div className="code-editor-meta">
            {hint !== undefined ? <span>{hint} · </span> : null}
            <span>
              UTF-8 · {lineCount} {lineCount === 1 ? 'line' : 'lines'}
            </span>
          </div>
        </div>
      ) : null}

      <div className="code-editor-body" style={{ height }}>
        <div className="code-editor-gutter" ref={gutterRef} aria-hidden="true">
          {Array.from({ length: lineCount }, (_unused, index) => (
            <div key={index}>{index + 1}</div>
          ))}
        </div>
        <div className="code-editor-stack">
          <pre className="code-editor-pre" ref={preRef} aria-hidden="true">
            <code dangerouslySetInnerHTML={{ __html: html }} />
          </pre>
          <textarea
            id={id}
            ref={textareaRef}
            className="code-editor-input"
            dir="ltr"
            aria-label={ariaLabel}
            spellCheck={spellCheck}
            value={value}
            onChange={handleChange}
            onScroll={syncScroll}
            onSelect={updateCaret}
            onClick={updateCaret}
            onKeyUp={updateCaret}
          />
        </div>
      </div>

      <div className="code-editor-status">
        <span>
          Ln {caret.line}, Col {caret.column}
        </span>
        <span>
          {lineCount} {lineCount === 1 ? 'line' : 'lines'} · UTF-8
        </span>
      </div>
    </div>
  )
}
