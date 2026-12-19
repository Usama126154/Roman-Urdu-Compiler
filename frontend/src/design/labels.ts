/* Design-friendly labels for compiler artifacts.
   The backend always sends the original enum / node names (for example
   `KW_SHURU`, `VarDecl`); this module only decides how those names are
   *displayed*. The original names are never altered in the underlying data. */

import type { TokenInfo } from './types'

export type SyntaxTone =
  | 'keyword'
  | 'type'
  | 'builtin'
  | 'string'
  | 'number'
  | 'plain'

export interface TokenDisplay {
  /** Short, readable label for the token category. */
  category: string
  /** Colour tone from the syntax palette. */
  tone: SyntaxTone
}

const TYPE_KEYWORDS = new Set(['KW_ADAD', 'KW_JUMLA', 'KW_HARF', 'KW_KHALI'])
const BUILTIN_KEYWORDS = new Set(['KW_LO', 'KW_DIKHAO'])

const KEYWORD_CATEGORY: Record<string, string> = {
  KW_ADAD: 'type: adad',
  KW_JUMLA: 'type: jumla',
  KW_HARF: 'type: harf',
  KW_KHALI: 'type: khali',
  KW_AGAR: 'keyword: agar',
  KW_WARNA_AGAR: 'keyword: warna_agar',
  KW_WARNA: 'keyword: warna',
  KW_DOHRAO: 'keyword: dohrao',
  KW_GINTI: 'keyword: ginti',
  KW_LO: 'builtin: lo',
  KW_DIKHAO: 'builtin: dikhao',
  KW_KAAM: 'keyword: kaam',
  KW_WAPAS: 'keyword: wapas',
  KW_SHURU: 'keyword: shuru',
  KW_KHATAM: 'keyword: khatam',
  KW_AUR: 'keyword: aur',
  KW_YA: 'keyword: ya',
  KW_NAHI: 'keyword: nahi',
}

const SIMPLE_CATEGORY: Record<string, string> = {
  INT: 'integer literal',
  STRING: 'string literal',
  CHAR: 'character literal',
  IDENTIFIER: 'identifier',
  PLUS: 'operator +',
  MINUS: 'operator -',
  STAR: 'operator *',
  SLASH: 'operator /',
  PERCENT: 'operator %',
  ASSIGN: 'operator =',
  EQ: 'operator ==',
  NEQ: 'operator !=',
  LT: 'operator <',
  GT: 'operator >',
  LTE: 'operator <=',
  GTE: 'operator >=',
  LBRACKET: 'punctuation [',
  RBRACKET: 'punctuation ]',
  LPAREN: 'punctuation (',
  RPAREN: 'punctuation )',
  COMMA: 'punctuation ,',
  SEMICOLON: 'punctuation ;',
  EOF: 'end of file',
}

/** Return the design-friendly category and colour tone for a token. */
export function tokenDisplay(token: TokenInfo): TokenDisplay {
  const type = token.type
  if (type in KEYWORD_CATEGORY) {
    let tone: SyntaxTone = 'keyword'
    if (TYPE_KEYWORDS.has(type)) tone = 'type'
    else if (BUILTIN_KEYWORDS.has(type)) tone = 'builtin'
    return { category: KEYWORD_CATEGORY[type], tone }
  }
  if (type === 'INT') return { category: SIMPLE_CATEGORY.INT, tone: 'number' }
  if (type === 'STRING' || type === 'CHAR') {
    return { category: SIMPLE_CATEGORY[type], tone: 'string' }
  }
  return { category: SIMPLE_CATEGORY[type] ?? type.toLowerCase(), tone: 'plain' }
}

/** The value of a token, formatted for display. */
export function tokenValue(token: TokenInfo): string {
  if (token.type === 'STRING') return `"${String(token.literal ?? '')}"`
  if (token.type === 'CHAR') return `'${String(token.literal ?? '')}'`
  if (token.type === 'INT') return String(token.literal ?? token.lexeme)
  if (token.type === 'EOF') return '—'
  return token.lexeme
}

const NODE_LABELS: Record<string, string> = {
  Program: 'Program',
  FunctionDef: 'Function definition',
  Block: 'Block',
  Param: 'Parameter',
  VarDecl: 'Variable declaration',
  Assignment: 'Assignment',
  OutputStmt: 'Print — dikhao',
  IfStmt: 'Conditional — agar',
  WhileStmt: 'While loop — dohrao',
  ForStmt: 'For loop — ginti',
  ReturnStmt: 'Return — wapas',
  CallStmt: 'Call statement',
  IntLiteral: 'Integer literal',
  StringLiteral: 'String literal',
  CharLiteral: 'Character literal',
  Identifier: 'Identifier',
  Call: 'Function call',
  Input: 'Input — lo',
  Unary: 'Unary operation',
  Binary: 'Binary operation',
}

/** Design-friendly label for an AST node class name. */
export function nodeLabel(nodeName: string): string {
  return NODE_LABELS[nodeName] ?? nodeName
}

/** AST node names that represent control flow (used for accent styling). */
export function isControlNode(nodeName: string): boolean {
  return (
    nodeName === 'IfStmt' ||
    nodeName === 'WhileStmt' ||
    nodeName === 'ForStmt' ||
    nodeName === 'ReturnStmt'
  )
}

const FIELD_LABELS: Record<string, string> = {
  var_type: 'type',
  return_type: 'return type',
  param_type: 'type',
  then_block: 'then',
  else_block: 'else',
  elifs: 'else-if chains',
}

/** Design-friendly label for an AST node field name. */
export function fieldLabel(field: string): string {
  return FIELD_LABELS[field] ?? field.replace(/_/g, ' ')
}

const SCOPE_KIND_LABELS: Record<string, string> = {
  global: 'Global scope',
  function: 'Function parameters',
  'function-body': 'Function body',
  main: 'Main program',
  branch: 'Branch block',
  loop: 'Loop scope',
  'loop-body': 'Loop body',
  block: 'Block',
}

/** Design-friendly label for a recorded scope kind. */
export function scopeKindLabel(kind: string): string {
  return SCOPE_KIND_LABELS[kind] ?? kind
}

const STAGE_LABELS: Record<string, string> = {
  lexer: 'Lexical analysis',
  parser: 'Syntax analysis',
  semantic: 'Semantic analysis',
  codegen: 'Code generation',
  execution: 'Execution',
  internal: 'Internal error',
}

/** Design-friendly label for a pipeline stage. */
export function stageLabel(stage: string): string {
  return STAGE_LABELS[stage] ?? stage
}

/** Human name of a variable/parameter kind. */
export function variableKindLabel(kind: string): string {
  return kind === 'parameter' ? 'parameter' : 'variable'
}
