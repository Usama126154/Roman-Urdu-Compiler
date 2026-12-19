/* Roman Urdu syntax tokenizer for the code editor highlight layer.
   It mirrors the language keywords declared in `design/labels.ts` and emits
   HTML that is painted behind a transparent textarea using the `.tok-*`
   palette from `App.css`. Tokenization never alters the source: every
   character (including whitespace) is preserved verbatim. */

export type TokenClass =
  | 'tok-keyword'
  | 'tok-type'
  | 'tok-builtin'
  | 'tok-string'
  | 'tok-number'
  | 'tok-comment'
  | 'tok-punct'
  | 'tok-ident'

export interface HighlightToken {
  text: string
  /** `null` means the token is rendered as plain (unwrapped) text. */
  className: TokenClass | null
}

const TYPES = new Set(['adad', 'jumla', 'harf', 'khali'])
const BUILTINS = new Set(['lo', 'dikhao'])
const KEYWORDS = new Set([
  'agar',
  'warna_agar',
  'warna',
  'dohrao',
  'ginti',
  'kaam',
  'wapas',
  'shuru',
  'khatam',
  'aur',
  'ya',
  'nahi',
])

const TWO_CHAR_OPERATORS = new Set(['==', '!=', '<=', '>='])
const PUNCTUATION = '+-*/%=<>![](),;'

function isDigit(char: string): boolean {
  return char >= '0' && char <= '9'
}

function isIdentStart(char: string): boolean {
  return /[A-Za-z_]/.test(char)
}

function isIdentPart(char: string): boolean {
  return /[A-Za-z0-9_]/.test(char)
}

function classifyWord(word: string): TokenClass {
  if (TYPES.has(word)) return 'tok-type'
  if (BUILTINS.has(word)) return 'tok-builtin'
  if (KEYWORDS.has(word)) return 'tok-keyword'
  return 'tok-ident'
}

/** Split a source program into coloured tokens without changing its text. */
export function tokenize(source: string): HighlightToken[] {
  const tokens: HighlightToken[] = []
  const length = source.length
  let index = 0

  const push = (text: string, className: TokenClass | null): void => {
    if (text.length === 0) return
    const last = tokens[tokens.length - 1]
    if (last !== undefined && last.className === className) last.text += text
    else tokens.push({ text, className })
  }

  while (index < length) {
    const char = source[index]

    // Line comment: // ... to end of line.
    if (char === '/' && source[index + 1] === '/') {
      let end = index + 2
      while (end < length && source[end] !== '\n') end += 1
      push(source.slice(index, end), 'tok-comment')
      index = end
      continue
    }

    // String ("…") and character ('…') literals.
    if (char === '"' || char === "'") {
      const quote = char
      let end = index + 1
      while (end < length && source[end] !== quote && source[end] !== '\n') {
        if (source[end] === '\\') end += 1
        end += 1
      }
      if (end < length && source[end] === quote) end += 1
      push(source.slice(index, end), 'tok-string')
      index = end
      continue
    }

    // Integer literals.
    if (isDigit(char)) {
      let end = index + 1
      while (end < length && isDigit(source[end])) end += 1
      push(source.slice(index, end), 'tok-number')
      index = end
      continue
    }

    // Identifiers, keywords and built-ins.
    if (isIdentStart(char)) {
      let end = index + 1
      while (end < length && isIdentPart(source[end])) end += 1
      const word = source.slice(index, end)
      push(word, classifyWord(word))
      index = end
      continue
    }

    // Operators and punctuation (longest match first).
    const two = source.slice(index, index + 2)
    if (TWO_CHAR_OPERATORS.has(two)) {
      push(two, 'tok-punct')
      index += 2
      continue
    }
    if (PUNCTUATION.includes(char)) {
      push(char, 'tok-punct')
      index += 1
      continue
    }

    // Whitespace and any other character: kept exactly, rendered plainly.
    push(char, null)
    index += 1
  }

  return tokens
}

function escapeHtml(text: string): string {
  return text.replace(/&/g, '&amp;').replace(/</g, '&lt;').replace(/>/g, '&gt;')
}

/** Render a source program as token HTML for the `<pre>` highlight layer. */
export function highlightToHtml(source: string): string {
  return tokenize(source)
    .map((token) => {
      const safe = escapeHtml(token.text)
      return token.className === null ? safe : `<span class="${token.className}">${safe}</span>`
    })
    .join('')
}
