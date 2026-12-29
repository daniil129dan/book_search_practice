export interface BookInput {
  title: string
  author: string
  year: number
  genre: string
}

export interface Book extends BookInput {
  id: number
}

export interface BookPage {
  items: Book[]
  total: number
  limit: number
  offset: number
}

export interface User {
  id: number
  username: string
  role: 'user' | 'admin'
}

export type Sort = 'year_desc' | 'year_asc' | 'title'

export const apiUrl = import.meta.env.VITE_API_URL || 'http://localhost:8000'

export class ApiError extends Error {
  constructor(public readonly status: number, message: string) {
    super(message)
  }
}

export async function api<T>(
  path: string, options: RequestInit = {}, token?: string,
): Promise<T> {
  const headers = new Headers(options.headers)
  if (token) headers.set('Authorization', `Bearer ${token}`)

  let response: Response
  try {
    response = await fetch(`${apiUrl}${path}`, { ...options, headers })
  } catch (error) {
    if (options.signal?.aborted) throw error
    throw new Error('Сервер недоступен. Проверьте запуск API и повторите запрос.')
  }

  if (!response.ok) {
    const body = await response.json().catch(() => null)
    let message = `Сервер вернул ошибку ${response.status}.`
    if (typeof body?.detail === 'string') message = body.detail
    if (response.status === 422) message = 'Проверьте поля и допустимые значения.'
    throw new ApiError(response.status, message)
  }

  if (response.status === 204) return undefined as T
  return response.json()
}

export function signIn(username: string, password: string) {
  return api<{ access_token: string }>('/auth/token', {
    method: 'POST',
    body: new URLSearchParams({ username, password }),
  })
}

export function saveBook(book: BookInput, token: string, id?: number) {
  return api<Book>(id ? `/books/${id}` : '/books', {
    method: id ? 'PUT' : 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify(book),
  }, token)
}

export function errorMessage(error: unknown) {
  return error instanceof Error ? error.message : 'Операцию не удалось завершить.'
}
