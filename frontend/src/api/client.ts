/* HTTP client for the Roman Urdu Compiler API.
   The backend binds to loopback only; Vite proxies `/api` to it in dev. */

import type {
  ApiErrorBody,
  CompileRequest,
  CompileResponse,
  HealthResponse,
} from '../design/types'

const COMPILE_PATH = '/api/compile'
const HEALTH_PATH = '/api/health'

/** Raised when the API answers with a non-2xx status. */
export class ApiError extends Error {
  readonly status: number
  readonly body: ApiErrorBody | null

  constructor(message: string, status: number, body: ApiErrorBody | null) {
    super(message)
    this.name = 'ApiError'
    this.status = status
    this.body = body
  }
}

function asErrorBody(value: unknown): ApiErrorBody | null {
  if (typeof value === 'object' && value !== null) return value as ApiErrorBody
  return null
}

async function readJson(response: Response): Promise<unknown> {
  const text = await response.text()
  if (text.length === 0) return null
  try {
    return JSON.parse(text)
  } catch {
    return null
  }
}

async function ensureOk(response: Response, body: unknown): Promise<void> {
  if (response.ok) return
  const errorBody = asErrorBody(body)
  const message =
    errorBody && typeof errorBody.error === 'string'
      ? errorBody.error
      : `Request failed with status ${response.status}`
  throw new ApiError(message, response.status, errorBody)
}

/** Run the compiler pipeline over a source program. */
export async function compile(request: CompileRequest): Promise<CompileResponse> {
  const response = await fetch(COMPILE_PATH, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({
      source: request.source,
      stdin: request.stdin ?? null,
      execute: request.execute ?? false,
    }),
  })
  const body = await readJson(response)
  await ensureOk(response, body)
  return body as CompileResponse
}

/** Fetch the API service metadata. */
export async function health(): Promise<HealthResponse> {
  const response = await fetch(HEALTH_PATH, { method: 'GET' })
  const body = await readJson(response)
  await ensureOk(response, body)
  return body as HealthResponse
}
