// A tiny fetch wrapper: adds the JWT, sends/parses JSON, and turns errors into ApiError.

const TOKEN_KEY = 'taxmate_token'

export const tokenStore = {
  get: () => localStorage.getItem(TOKEN_KEY),
  set: (token: string) => localStorage.setItem(TOKEN_KEY, token),
  clear: () => localStorage.removeItem(TOKEN_KEY),
}

export class ApiError extends Error {
  status: number
  constructor(status: number, message: string) {
    super(message)
    this.status = status
  }
}

// AuthContext registers a callback here so any 401 logs the user out
let onUnauthorized: () => void = () => {}
export function setUnauthorizedHandler(fn: () => void) {
  onUnauthorized = fn
}

/** FastAPI errors: {"detail": "text"} or {"detail": [{"loc": [...], "msg": "..."}]} for 422s. */
export async function readError(res: Response): Promise<string> {
  try {
    const body = await res.json()
    if (typeof body.detail === 'string') return body.detail
    if (Array.isArray(body.detail)) {
      return body.detail
        .map((d: { loc?: string[]; msg: string }) => `${d.loc?.slice(1).join('.') || 'input'}: ${d.msg}`)
        .join('; ')
    }
  } catch {
    /* not JSON */
  }
  return `${res.status} ${res.statusText}`
}

type Options = {
  method?: 'GET' | 'POST' | 'PATCH' | 'DELETE'
  json?: unknown            // sent as application/json
  form?: FormData           // sent as multipart (file uploads)
  urlencoded?: Record<string, string>   // sent as a form (OAuth2 login)
}

export function authHeaders(): Record<string, string> {
  const token = tokenStore.get()
  return token ? { Authorization: `Bearer ${token}` } : {}
}

export async function api<T>(path: string, opts: Options = {}): Promise<T> {
  const headers: Record<string, string> = authHeaders()
  let body: BodyInit | undefined
  if (opts.json !== undefined) {
    headers['Content-Type'] = 'application/json'
    body = JSON.stringify(opts.json)
  } else if (opts.form) {
    body = opts.form          // the browser sets the multipart boundary header itself
  } else if (opts.urlencoded) {
    body = new URLSearchParams(opts.urlencoded)
  }

  const res = await fetch(path, { method: opts.method ?? (body ? 'POST' : 'GET'), headers, body })
  if (res.status === 401 && tokenStore.get()) onUnauthorized()
  if (!res.ok) throw new ApiError(res.status, await readError(res))
  if (res.status === 204) return undefined as T
  return res.json() as Promise<T>
}
