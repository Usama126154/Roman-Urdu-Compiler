/* Shared types for the Roman Urdu Compiler frontend.
   These mirror the JSON contract produced by the Phase 6 backend API.
   Original enum / AST node names are preserved exactly as the backend
   serialises them; display renaming lives in `labels.ts`. */

export type CompilerStage =
  | 'lexer'
  | 'parser'
  | 'semantic'
  | 'codegen'
  | 'execution'
  | 'internal'

export interface TokenInfo {
  type: string
  lexeme: string
  literal: string | number | null
  line: number
  column: number
}

export interface AstNode {
  node: string
  line: number | null
  column: number | null
  [field: string]: unknown
}

export interface VariableInfo {
  name: string
  type: string
  kind: string
  line: number | null
  column: number | null
}

export interface ScopeInfo {
  id: number
  label: string
  kind: string
  parentId: number | null
  line: number | null
  column: number | null
  variables: VariableInfo[]
}

export interface FunctionParamInfo {
  name: string
  type: string
}

export interface FunctionInfo {
  name: string
  returnType: string
  arity: number
  params: FunctionParamInfo[]
  line: number | null
  column: number | null
}

export interface SymbolTableInfo {
  scopes: ScopeInfo[]
  functions: FunctionInfo[]
}

export interface TacOperand {
  kind: string
  name: string | null
  value: string | number | null
  text: string
}

export interface TacInstruction {
  index: number
  opcode: string
  op: string
  dest: TacOperand | null
  arg1: TacOperand | null
  arg2: TacOperand | null
  line: number
  column: number
  text: string
}

export interface TacFunctionInfo {
  name: string
  returnType: string
  params: string[]
  instructions: TacInstruction[]
  text: string
}

export interface TacInfo {
  main: TacFunctionInfo
  functions: Record<string, TacFunctionInfo>
}

export interface ExecutionInfo {
  output: string | null
  steps: number | null
  returnValue: string | number | null
  returnType: string | null
  partialOutputAvailable: boolean
  note: string | null
}

export interface CompilerErrorInfo {
  kind: string
  message: string
  line: number | null
  column: number | null
  isCompilerError: boolean
}

export interface CompileResponse {
  ok: boolean
  execute: boolean
  stage: CompilerStage
  tokens: TokenInfo[] | null
  ast: AstNode | null
  symbolTable: SymbolTableInfo | null
  tac: TacInfo | null
  execution: ExecutionInfo | null
  errors: CompilerErrorInfo[]
}

export interface HealthResponse {
  status: string
  service: string
  version: string
  stages: string[]
  maxSourceLength: number
}

export interface ApiErrorBody {
  error?: string
  path?: string
  maxSourceLength?: number
  length?: number
}

export interface CompileRequest {
  source: string
  stdin?: string | null
  execute?: boolean
}

/* ------------------------------------------------------------------ */
/* Frontend navigation & content                                       */
/* ------------------------------------------------------------------ */

export type Route =
  | 'landing'
  | 'login'
  | 'signup'
  | 'dashboard'
  | 'workspace'
  | 'results'
  | 'history'
  | 'docs'

export interface ExampleProgram {
  name: string
  description: string
  source: string
}
