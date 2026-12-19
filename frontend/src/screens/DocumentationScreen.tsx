import type { ReactNode } from 'react'
import { DataTable } from '../components/DataTable'
import './screens.css'

interface KeywordRow {
  id: string
  keywords: ReactNode
  category: string
  purpose: ReactNode
}

const KEYWORD_ROWS: KeywordRow[] = [
  {
    id: 'delimiters',
    keywords: <span className="text-syntax-keyword bold">shuru, khatam</span>,
    category: 'Block delimiters',
    purpose: 'Marks the start and end of the main program. Code blocks use square brackets [ ].',
  },
  {
    id: 'types',
    keywords: <span className="text-syntax-type bold">adad, jumla, harf, khali</span>,
    category: 'Data types',
    purpose: (
      <>
        Integer (<code className="text-code-sm">adad</code>), string (
        <code className="text-code-sm">jumla</code>), character (
        <code className="text-code-sm">harf</code>) and void (
        <code className="text-code-sm">khali</code>) return type.
      </>
    ),
  },
  {
    id: 'conditionals',
    keywords: <span className="text-syntax-keyword bold">agar, warna_agar, warna</span>,
    category: 'Conditionals',
    purpose: (
      <>
        Conditional branching — <code className="text-code-sm">if</code>,{' '}
        <code className="text-code-sm">else if</code> and{' '}
        <code className="text-code-sm">else</code>.
      </>
    ),
  },
  {
    id: 'loops',
    keywords: <span className="text-syntax-keyword bold">dohrao, ginti</span>,
    category: 'Loops',
    purpose: (
      <>
        Condition-based loop (<code className="text-code-sm">dohrao</code>) and counted loop (
        <code className="text-code-sm">ginti</code>).
      </>
    ),
  },
  {
    id: 'io',
    keywords: <span className="text-syntax-builtin bold">lo, dikhao</span>,
    category: 'Input / output',
    purpose: (
      <>
        Reads input according to the declared type (<code className="text-code-sm">lo</code>) and
        prints an expression (<code className="text-code-sm">dikhao</code>).
      </>
    ),
  },
  {
    id: 'functions',
    keywords: <span className="text-syntax-keyword bold">kaam, wapas</span>,
    category: 'Functions',
    purpose: (
      <>
        Declares a function (<code className="text-code-sm">kaam</code>) and returns a value (
        <code className="text-code-sm">wapas</code>).
      </>
    ),
  },
  {
    id: 'logical',
    keywords: <span className="text-syntax-keyword bold">aur, ya, nahi</span>,
    category: 'Logical operators',
    purpose: (
      <>
        Logical AND (<code className="text-code-sm">aur</code>), OR (
        <code className="text-code-sm">ya</code>) and NOT (<code className="text-code-sm">nahi</code>
        ). Conditions evaluate internally to 1 or 0.
      </>
    ),
  },
]

const EXAMPLE_LINES: ReactNode[] = [
  <span key="1">
    <span className="text-syntax-keyword bold">shuru</span> [
  </span>,
  <span key="2">
    {'  '}
    <span className="text-syntax-type bold">adad</span> total ={' '}
    <span className="text-syntax-number">0</span>
  </span>,
  <span key="3">
    {'  '}
    <span className="text-syntax-keyword bold">ginti</span> (
    <span className="text-syntax-type bold">adad</span> i ={' '}
    <span className="text-syntax-number">1</span>; i &lt;={' '}
    <span className="text-syntax-number">5</span>; i = i +{' '}
    <span className="text-syntax-number">1</span>) [
  </span>,
  <span key="4">
    {'    '}total = total + i
  </span>,
  <span key="5">{'  ]'}</span>,
  <span key="6">
    {'  '}
    <span className="text-syntax-builtin bold">dikhao</span>(total)
  </span>,
  <span key="7">{']'}</span>,
  <span key="8">
    <span className="text-syntax-keyword bold">khatam</span>
  </span>,
]

/** The documentation screen: keyword reference, a worked example and help. */
export function DocumentationScreen() {
  return (
    <>
      <div className="page-head page-head-lg">
        <div className="stack-sm">
          <h1 className="text-headline-lg">Roman Urdu Language Reference</h1>
          <p className="text-body-lg text-muted">
            Learn the Roman Urdu keywords, data types, control structures and compiler stages
            supported by the Roman Urdu Compiler.
          </p>
        </div>
        <a className="btn btn-primary" href="#/workspace">
          <span className="material-symbols-outlined" aria-hidden="true">
            play_arrow
          </span>
          Open Compiler IDE
        </a>
      </div>

      <section className="stack-sm">
        <h2 className="text-headline-md">Roman Urdu keywords (18 reserved)</h2>
        <DataTable
          columns={[
            {
              key: 'keywords',
              label: 'Keywords',
              className: 'code',
              render: (row: KeywordRow) => row.keywords,
            },
            {
              key: 'category',
              label: 'Category',
              render: (row: KeywordRow) => <span className="text-muted">{row.category}</span>,
            },
            {
              key: 'purpose',
              label: 'Purpose',
              render: (row: KeywordRow) => row.purpose,
            },
          ]}
          rows={KEYWORD_ROWS}
          rowKey={(row) => row.id}
        />
      </section>

      <section className="stack-sm">
        <h2 className="text-headline-md">Quick example: counted loop and output</h2>
        <p className="text-body-md text-muted">
          Every keyword is case-sensitive. The program below sums the numbers 1 to 5 and prints the
          result:
        </p>
        <div className="code-surface">
          <div className="split-code">
            <div className="line-numbers" aria-hidden="true">
              {EXAMPLE_LINES.map((_line, index) => (
                <div key={index}>{index + 1}</div>
              ))}
            </div>
            <pre aria-label="Roman Urdu example program">
              {EXAMPLE_LINES.map((line, index) => (
                <div key={index}>{line}</div>
              ))}
            </pre>
          </div>
        </div>
        <p className="text-body-sm text-muted">
          Output: <span className="text-code-sm text-success bold">15</span>
        </p>
      </section>

      <section className="stack-sm">
        <h2 className="text-headline-md">Language notes</h2>
        <div className="grid grid-2">
          <div className="card stack-sm">
            <h3 className="text-title-md">Structure and scope</h3>
            <p className="text-body-sm text-muted">
              There is exactly one main program wrapped in shuru … khatam, and nothing may follow
              khatam. Functions are declared with kaam before shuru. Every square-bracket block
              opens a new scope, and there are no global variables.
            </p>
          </div>
          <div className="card stack-sm">
            <h3 className="text-title-md">Types and operators</h3>
            <p className="text-body-sm text-muted">
              Four types are available: adad, jumla, harf and khali. Division is integer division,
              and there is no separate boolean type — conditions evaluate to 1 or 0.
            </p>
          </div>
        </div>
      </section>

      <section className="card card-row">
        <div className="stack-sm">
          <h2 className="text-title-lg">Need help with a compiler error?</h2>
          <p className="text-body-md text-muted">
            Every lexical, syntax and semantic diagnostic includes the exact line and column plus
            the expected Roman Urdu token.
          </p>
        </div>
        <a className="btn btn-secondary" href="#/workspace">
          <span className="material-symbols-outlined" aria-hidden="true">
            tools
          </span>
          Open Compiler Workspace
        </a>
      </section>
    </>
  )
}
