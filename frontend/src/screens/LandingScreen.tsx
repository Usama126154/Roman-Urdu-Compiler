import './screens.css'

const PIPELINE = [
  {
    icon: 'token',
    title: 'Lexical & Syntax Analysis',
    body: 'Tokenises Roman Urdu identifiers, operators and keywords with exact line and column positions, then builds a clean abstract syntax tree.',
  },
  {
    icon: 'account_tree',
    title: 'Semantic Analysis & Scopes',
    body: 'Verifies types, declarations and every nested scope — including agar branches, dohrao and ginti loops and function parameters.',
  },
  {
    icon: 'memory',
    title: 'Code Generation & Execution',
    body: 'Lowers the program to three-address code and runs it, showing exactly which instruction produced each line of output.',
  },
]

const KEYWORDS = [
  { words: 'adad · jumla · harf · khali', role: 'Data types' },
  { words: 'agar · warna_agar · warna', role: 'Conditional branching' },
  { words: 'dohrao · ginti', role: 'Loops' },
  { words: 'kaam · wapas', role: 'Functions' },
  { words: 'lo · dikhao', role: 'Input and output' },
  { words: 'shuru · khatam', role: 'Program delimiters' },
  { words: 'aur · ya · nahi', role: 'Logical operators' },
]

const PREVIEW_LINES = [
  <span key="1" className="text-syntax-keyword bold">
    shuru
  </span>,
  <span key="2">
    {'  '}
    <span className="text-syntax-comment">// Student marks check in Roman Urdu</span>
  </span>,
  <span key="3">
    {'  '}
    <span className="text-syntax-type bold">adad</span> marks ={' '}
    <span className="text-syntax-number">84</span>
  </span>,
  <span key="4">
    {'  '}
    <span className="text-syntax-type bold">jumla</span> nateeja ={' '}
    <span className="text-syntax-string">"Mumtaz (Distinction)"</span>
  </span>,
  <span key="5">{' '}</span>,
  <span key="6">
    {'  '}
    <span className="text-syntax-keyword bold">agar</span> (marks &gt;={' '}
    <span className="text-syntax-number">80</span>) [
  </span>,
  <span key="7">
    {'    '}
    <span className="text-syntax-builtin bold">dikhao</span>(nateeja)
  </span>,
  <span key="8">
    {'  '}
    <span className="text-syntax-keyword bold">warna</span> [
  </span>,
  <span key="9">
    {'    '}
    <span className="text-syntax-builtin bold">dikhao</span>(
    <span className="text-syntax-string">"Koshish jari rakhein"</span>)
  </span>,
  <span key="10">{'  ]'}</span>,
  <span key="11">
    <span className="text-syntax-keyword bold">khatam</span>
  </span>,
]

/** The public landing / welcome screen. */
export function LandingScreen() {
  return (
    <div className="app">
      <header className="landing-top">
        <div className="landing-top-inner">
          <a className="brand" href="#/">
            <span className="brand-mark lg" aria-hidden="true">
              <span className="material-symbols-outlined">terminal</span>
            </span>
            <span className="stack-sm">
              <span className="brand-name">Roman Urdu Compiler</span>
              <span className="brand-sub">Compiler Design · Final Year Project</span>
            </span>
          </a>

          <nav className="landing-nav" aria-label="Primary">
            <a href="#features">Compiler Pipeline</a>
            <a href="#syntax">Roman Urdu Syntax</a>
            <a href="#/docs">Documentation</a>
          </nav>

          <div className="landing-actions">
            <a className="landing-action" href="#/login">
              Log in
            </a>
            <a className="btn btn-primary" href="#/workspace">
              Open Compiler
            </a>
          </div>
        </div>
      </header>

      <main className="landing-main">
        <div className="landing-inner">
          <section className="hero">
            <div className="hero-copy">
              <span className="eyebrow">
                <span className="material-symbols-outlined" aria-hidden="true">
                  school
                </span>
                <span className="text-label-md">Built for CS students &amp; compiler design</span>
              </span>

              <h1 className="text-display-lg">Write, compile, and debug code in Roman Urdu.</h1>

              <p className="text-body-lg text-muted">
                The Roman Urdu Compiler turns intuitive keywords like{' '}
                <code className="text-code-md text-syntax-keyword bold">shuru</code>,{' '}
                <code className="text-code-md text-syntax-keyword bold">agar</code> and{' '}
                <code className="text-code-md text-syntax-builtin bold">dikhao</code> into
                verified lexical tokens, syntax trees and three-address code in seconds.
              </p>

              <div className="row">
                <a className="btn btn-primary btn-lg" href="#/workspace">
                  <span className="material-symbols-outlined" aria-hidden="true">
                    play_arrow
                  </span>
                  Launch Compiler IDE
                </a>
                <a className="btn btn-secondary btn-lg" href="#/signup">
                  Create Student Account
                </a>
              </div>

              <div className="hero-stats">
                <div>
                  <p className="hero-stat-value tabular">6 Phases</p>
                  <p className="text-body-sm text-muted">Lexical to execution</p>
                </div>
                <div>
                  <p className="hero-stat-value tabular">18 Keywords</p>
                  <p className="text-body-sm text-muted">Native Roman Urdu</p>
                </div>
                <div>
                  <p className="hero-stat-value tabular">25 Opcodes</p>
                  <p className="text-body-sm text-muted">Three-address code</p>
                </div>
              </div>
            </div>

            <div className="preview-card">
              <div className="preview-head">
                <span className="row">
                  <span className="material-symbols-outlined text-primary" aria-hidden="true">
                    description
                  </span>
                  <span className="text-code-sm bold">grade_evaluator.alpha</span>
                </span>
                <span className="badge badge-success">
                  <span className="material-symbols-outlined" aria-hidden="true">
                    check_circle
                  </span>
                  Compiled
                </span>
              </div>

              <div className="preview-body">
                <div className="preview-gutter">
                  {PREVIEW_LINES.map((_line, index) => (
                    <div key={index}>{index + 1}</div>
                  ))}
                </div>
                <div className="preview-code">
                  {PREVIEW_LINES.map((line, index) => (
                    <div key={index}>{line}</div>
                  ))}
                </div>
              </div>

              <div className="preview-foot">
                <span className="row">
                  <span className="text-label-sm text-muted">Output:</span>
                  <span className="text-code-sm text-success bold">Mumtaz (Distinction)</span>
                </span>
                <a className="link" href="#/workspace">
                  Try in IDE →
                </a>
              </div>
            </div>
          </section>
        </div>

        <section className="section-band" id="features">
          <div className="landing-inner">
            <div className="section-head section-lead">
              <h2 className="text-headline-lg">Transparent multi-stage compilation</h2>
              <p className="text-body-lg text-muted">
                Inspect every compiler phase interactively — ideal for learning compiler
                construction and presenting final-year projects.
              </p>
            </div>
            <div className="grid grid-3">
              {PIPELINE.map((feature) => (
                <article className="card card-elevated feature-card" key={feature.title}>
                  <span className="card-icon" aria-hidden="true">
                    <span className="material-symbols-outlined">{feature.icon}</span>
                  </span>
                  <h3 className="text-title-lg">{feature.title}</h3>
                  <p className="text-body-md text-muted">{feature.body}</p>
                </article>
              ))}
            </div>
          </div>
        </section>

        <section className="landing-inner section-block" id="syntax">
          <div className="section-head section-lead">
            <h2 className="text-headline-lg">One language, eighteen keywords</h2>
            <p className="text-body-lg text-muted">
              Every keyword is case-sensitive and defined once in the language specification.
            </p>
          </div>
          <div className="grid grid-3">
            {KEYWORDS.map((group) => (
              <div className="card" key={group.role}>
                <p className="text-label-md text-muted">{group.role}</p>
                <p className="docs-keyword">{group.words}</p>
              </div>
            ))}
          </div>
        </section>
      </main>

      <footer className="landing-foot">
        <div className="landing-foot-inner">
          <span className="text-body-sm text-muted">
            Roman Urdu Compiler · Lexer → Parser → AST → Semantic Analysis → TAC → Execution
          </span>
          <a className="link" href="#/docs">
            Read the documentation
          </a>
        </div>
      </footer>
    </div>
  )
}
