import { LoaderCircle, Pencil, Trash2, X } from 'lucide-react'
import { useEffect, useRef, useState } from 'react'
import type { FormEvent, ReactNode } from 'react'
import { api, errorMessage, saveBook, signIn } from './api'
import type { Book, BookInput, User } from './api'
import { BookCover } from './BookCard'

export function Dialog({
  title, close, children,
}: {
  title: string
  close: () => void
  children: ReactNode
}) {
  const ref = useRef<HTMLDialogElement>(null)
  useEffect(() => {
    const element = ref.current
    element?.showModal()
    return () => element?.close()
  }, [])

  return (
    <dialog
      ref={ref}
      aria-labelledby="dialog-title"
      onCancel={(event) => {
        event.preventDefault()
        close()
      }}
    >
      <div className="dialog-heading">
        <h2 id="dialog-title">{title}</h2>
        <button className="icon-button" aria-label="Закрыть" onClick={close}><X size={20} /></button>
      </div>
      {children}
    </dialog>
  )
}

export function LoginForm({ onLogin }: { onLogin: (token: string, user: User) => void }) {
  const [busy, setBusy] = useState(false)
  const [error, setError] = useState('')

  async function submit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault()
    const form = new FormData(event.currentTarget)
    setBusy(true)
    setError('')
    try {
      const { access_token } = await signIn(String(form.get('username')).trim(), String(form.get('password')))
      const user = await api<User>('/auth/me', {}, access_token)
      onLogin(access_token, user)
    } catch (failure) {
      setError(errorMessage(failure))
    } finally {
      setBusy(false)
    }
  }

  return (
    <form className="dialog-form" onSubmit={submit}>
      <label>Имя пользователя<input name="username" required maxLength={50} autoComplete="username" autoFocus /></label>
      <label>Пароль<input name="password" type="password" required maxLength={1024} autoComplete="current-password" /></label>
      {error && <p className="error" role="alert">{error}</p>}
      <button className="button button--primary" disabled={busy}>{busy ? 'Вход…' : 'Войти'}</button>
    </form>
  )
}

export function BookForm({
  book, token, saved,
}: {
  book?: Book
  token: string
  saved: (book: Book) => void
}) {
  const [busy, setBusy] = useState(false)
  const [error, setError] = useState('')

  async function submit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault()
    const form = new FormData(event.currentTarget)
    const data: BookInput = {
      title: String(form.get('title')).trim(),
      author: String(form.get('author')).trim(),
      year: Number(form.get('year')),
      genre: String(form.get('genre')).trim(),
    }
    setBusy(true)
    setError('')
    try {
      saved(await saveBook(data, token, book?.id))
    } catch (failure) {
      setError(errorMessage(failure))
    } finally {
      setBusy(false)
    }
  }

  return (
    <form className="dialog-form" onSubmit={submit}>
      <label>Название<input name="title" defaultValue={book?.title} maxLength={200} required autoFocus /></label>
      <label>Автор<input name="author" defaultValue={book?.author} maxLength={120} required /></label>
      <div className="form-grid">
        <label>Год<input name="year" type="number" defaultValue={book?.year} min={1} max={2100} required /></label>
        <label>Жанр<input name="genre" defaultValue={book?.genre} maxLength={60} required /></label>
      </div>
      {error && <p className="error" role="alert">{error}</p>}
      <button className="button button--primary" disabled={busy}>{busy ? 'Сохранение…' : 'Сохранить книгу'}</button>
    </form>
  )
}

export function BookDetails({
  id, token, edit, removed,
}: {
  id: number
  token?: string
  edit: (book: Book) => void
  removed: () => void
}) {
  const [book, setBook] = useState<Book>()
  const [error, setError] = useState('')
  const [confirm, setConfirm] = useState(false)
  const [busy, setBusy] = useState(false)

  useEffect(() => {
    const controller = new AbortController()
    api<Book>(`/books/${id}`, { signal: controller.signal })
      .then(setBook)
      .catch((failure) => {
        if (!controller.signal.aborted) setError(errorMessage(failure))
      })
    return () => controller.abort()
  }, [id])

  async function remove() {
    setBusy(true)
    setError('')
    try {
      await api<void>(`/books/${id}`, { method: 'DELETE' }, token)
      removed()
    } catch (failure) {
      setError(errorMessage(failure))
    } finally {
      setBusy(false)
    }
  }

  if (!book) return error
    ? <p className="error" role="alert">{error}</p>
    : <p className="loading" role="status"><LoaderCircle size={16} /> Загружаем книгу…</p>

  return (
    <div className="details">
      <div className="details-main">
        <BookCover book={book} />
        <div>
          <p className="book-genre">{book.genre}</p>
          <h3>{book.title}</h3>
          <p>{book.author} · {book.year}</p>
        </div>
      </div>
      {error && <p className="error" role="alert">{error}</p>}
      {token && (confirm
        ? <div className="confirm">
            <p>Удалить «{book.title}» из каталога?</p>
            <div className="actions">
              <button className="button" onClick={() => setConfirm(false)} disabled={busy}>Отмена</button>
              <button className="button button--danger" onClick={remove} disabled={busy}>{busy ? 'Удаление…' : 'Удалить книгу'}</button>
            </div>
          </div>
        : <div className="actions">
            <button className="button" onClick={() => edit(book)}><Pencil size={15} /> Редактировать</button>
            <button className="button text-danger" onClick={() => setConfirm(true)}><Trash2 size={15} /> Удалить</button>
          </div>)}
    </div>
  )
}
