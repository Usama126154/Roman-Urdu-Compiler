import { useCallback, useEffect, useState } from 'react'
import { compile } from './api/client'
import { Sidebar } from './components/Sidebar'
import { TopBar } from './components/TopBar'
import {
  clearPrograms,
  deleteProgram,
  listPrograms,
  saveProgram,
} from './design/history'
import type { HistoryEntry } from './design/history'
import type { CompileResponse, ExampleProgram, Route } from './design/types'
import { DashboardScreen } from './screens/DashboardScreen'
import { DocumentationScreen } from './screens/DocumentationScreen'
import { HistoryScreen } from './screens/HistoryScreen'
import { LandingScreen } from './screens/LandingScreen'
import { LoginScreen } from './screens/LoginScreen'
import { ResultsScreen } from './screens/ResultsScreen'
import { SignupScreen } from './screens/SignupScreen'
import { WorkspaceScreen } from './screens/WorkspaceScreen'
import './App.css'

const USER_NAME = 'Usama Burki'

/* Example programs taken from `docs/grammar.md` and verified against the
   compiler pipeline so that each one compiles cleanly. */
const EXAMPLES: ExampleProgram[] = [
  {
    name: 'Grade Evaluator',
    description: 'Classifies marks with agar / warna branches.',
    source: `shuru [
    // Student marks check
    adad marks = 84
    jumla nateeja = "Koshish jari rakhein"

    agar (marks >= 80) [
        nateeja = "Mumtaz (Distinction)"
    ]
    warna [
        nateeja = "Koshish jari rakhein"
    ]

    dikhao(nateeja)
]
khatam
`,
  },
  {
    name: 'Sum 1 to 5',
    description: 'Counted ginti loop that accumulates a total.',
    source: `shuru [
    // Sum the numbers 1 to 5
    adad total = 0
    ginti (adad i = 1; i <= 5; i = i + 1) [
        total = total + i
    ]
    dikhao(total)
]
khatam
`,
  },
  {
    name: 'Function Call',
    description: 'Declares a kaam function that returns a value.',
    source: `kaam adad jama(adad a, adad b) [
    wapas a + b
]

shuru [
    adad nateeja = jama(3, 4)
    dikhao(nateeja)
]
khatam
`,
  },
  {
    name: 'Countdown',
    description: 'Condition-based dohrao loop counting down.',
    source: `shuru [
    // Count down with a dohrao loop
    adad i = 3
    dohrao (i > 0) [
        dikhao(i)
        i = i - 1
    ]
]
khatam
`,
  },
  {
    name: 'Read Input',
    description: 'Reads a number with lo — supply stdin before running.',
    source: `shuru [
    adad umar = lo("Apni umar likhein: ")
    dikhao(umar)
]
khatam
`,
  },
]

/** Map the current hash fragment to a screen route. */
function routeFromHash(): Route {
  const raw = window.location.hash.replace(/^#\/?/, '').split('?')[0]
  switch (raw) {
    case 'login':
      return 'login'
    case 'signup':
      return 'signup'
    case 'dashboard':
      return 'dashboard'
    case 'workspace':
      return 'workspace'
    case 'results':
      return 'results'
    case 'history':
      return 'history'
    case 'docs':
      return 'docs'
    default:
      return 'landing'
  }
}

function go(route: Route): void {
  window.location.hash = route === 'landing' ? '#/' : `#/${route}`
}

function App() {
  const [route, setRoute] = useState<Route>(() => routeFromHash())
  const [programs, setPrograms] = useState<HistoryEntry[]>(() => listPrograms())

  const [programName, setProgramName] = useState('untitled')
  const [source, setSource] = useState('')
  const [stdin, setStdin] = useState('')
  const [activeId, setActiveId] = useState<string | null>(null)

  const [result, setResult] = useState<CompileResponse | null>(null)
  const [busy, setBusy] = useState(false)
  const [apiError, setApiError] = useState<string | null>(null)
  const [durationMs, setDurationMs] = useState<number | null>(null)
  const [notice, setNotice] = useState<string | null>(null)

  useEffect(() => {
    const onHashChange = () => setRoute(routeFromHash())
    window.addEventListener('hashchange', onHashChange)
    return () => window.removeEventListener('hashchange', onHashChange)
  }, [])

  const refreshPrograms = useCallback(() => {
    setPrograms(listPrograms())
  }, [])

  const startNewProgram = useCallback(() => {
    setProgramName('untitled')
    setSource('')
    setStdin('')
    setActiveId(null)
    setResult(null)
    setApiError(null)
    setDurationMs(null)
    setNotice(null)
    go('workspace')
  }, [])

  const openProgram = useCallback((entry: HistoryEntry) => {
    setProgramName(entry.name)
    setSource(entry.source)
    setStdin('')
    setActiveId(entry.id)
    setResult(null)
    setApiError(null)
    setDurationMs(null)
    setNotice(null)
    go('workspace')
  }, [])

  const loadExample = useCallback((example: ExampleProgram) => {
    setProgramName(example.name)
    setSource(example.source)
    setStdin('')
    setActiveId(null)
    setResult(null)
    setApiError(null)
    setDurationMs(null)
    setNotice(null)
    go('workspace')
  }, [])

  const runCompile = useCallback(
    async (execute: boolean) => {
      setBusy(true)
      setApiError(null)
      setNotice(null)
      const started = Date.now()
      try {
        const response = await compile({
          source,
          stdin: stdin.length > 0 ? stdin : null,
          execute,
        })
        setResult(response)
        setDurationMs(Date.now() - started)
      } catch (error) {
        setApiError(error instanceof Error ? error.message : String(error))
      } finally {
        setBusy(false)
      }
    },
    [source, stdin],
  )

  const saveCurrentProgram = useCallback(() => {
    const name = programName.trim().length > 0 ? programName.trim() : 'untitled'
    const entry = saveProgram({
      id: activeId,
      name,
      source,
      status: result !== null && result.ok ? 'compiled' : 'error',
    })
    setActiveId(entry.id)
    setProgramName(name)
    refreshPrograms()
    setNotice(`Saved “${name}” to this browser.`)
  }, [activeId, programName, source, result, refreshPrograms])

  const clearSource = useCallback(() => {
    setSource('')
    setResult(null)
    setApiError(null)
    setDurationMs(null)
    setNotice(null)
  }, [])

  const removeProgram = useCallback(
    (entry: HistoryEntry) => {
      deleteProgram(entry.id)
      if (activeId === entry.id) setActiveId(null)
      refreshPrograms()
    },
    [activeId, refreshPrograms],
  )

  const removeAllPrograms = useCallback(() => {
    clearPrograms()
    setActiveId(null)
    refreshPrograms()
  }, [refreshPrograms])

  if (route === 'landing') return <LandingScreen />
  if (route === 'login') return <LoginScreen />
  if (route === 'signup') return <SignupScreen />

  let screen
  switch (route) {
    case 'dashboard':
      screen = (
        <DashboardScreen
          source={source}
          onSourceChange={setSource}
          stdin={stdin}
          onStdinChange={setStdin}
          result={result}
          busy={busy}
          apiError={apiError}
          durationMs={durationMs}
          onCompile={() => void runCompile(false)}
          onRun={() => void runCompile(true)}
          onSave={saveCurrentProgram}
          onClear={clearSource}
        />
      )
      break
    case 'workspace':
      screen = (
        <WorkspaceScreen
          programName={programName}
          onProgramNameChange={setProgramName}
          source={source}
          onSourceChange={setSource}
          stdin={stdin}
          onStdinChange={setStdin}
          result={result}
          busy={busy}
          notice={notice}
          onCompile={() => void runCompile(false)}
          onRun={() => void runCompile(true)}
          onSave={saveCurrentProgram}
          onClear={clearSource}
        />
      )
      break
    case 'results':
      screen = (
        <ResultsScreen
          programName={programName}
          result={result}
          busy={busy}
          durationMs={durationMs}
          apiError={apiError}
          stdin={stdin}
          onStdinChange={setStdin}
          onRun={() => void runCompile(true)}
        />
      )
      break
    case 'history':
      screen = (
        <HistoryScreen
          programs={programs}
          onOpenProgram={openProgram}
          onDeleteProgram={removeProgram}
          onClearAll={removeAllPrograms}
          onNewProgram={startNewProgram}
        />
      )
      break
    case 'docs':
      screen = <DocumentationScreen />
      break
    default:
      screen = null
  }

  return (
    <div className="app">
      <TopBar />
      <div className="shell">
        <Sidebar
          active={route}
          userName={USER_NAME}
          recent={programs}
          examples={EXAMPLES}
          onNewProgram={startNewProgram}
          onOpenProgram={openProgram}
          onLoadExample={loadExample}
        />
        <main className="main">{screen}</main>
      </div>
    </div>
  )
}

export default App
