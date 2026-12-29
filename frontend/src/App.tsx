import {
  ArrowLeft, ArrowRight, ArrowUpRight, BookOpen, ChevronDown, Clock3, LibraryBig,
  LoaderCircle, LogIn, LogOut, Plus, Search, X,
} from 'lucide-react'
import { useEffect, useState } from 'react'
import type { FormEvent } from 'react'
import { api, apiUrl, ApiError, errorMessage } from './api'
import type { Book, BookPage, Sort, User } from './api'
import { BookCard } from './BookCard'
import { BookDetails, BookForm, Dialog, LoginForm } from './Dialogs'

const PAGE_SIZE = 9

type Modal = { type: 'login' } | { type: 'details'; id: number } | { type: 'edit'; book?: Book }

export default function App() {
  const [draft, setDraft] = useState('')
  const [query, setQuery] = useState('')
  const [genre, setGenre] = useState('')
  const [sort, setSort] = useState<Sort>('year_desc')
  const [page, setPage] = useState(0)
  const [refresh, setRefresh] = useState(0)
  const [result, setResult] = useState<BookPage>()
  const [genres, setGenres] = useState<string[]>([])
  const [recent, setRecent] = useState<string[]>([])
  const [session, setSession] = useState<{ token: string; user: User }>()
  const [modal, setModal] = useState<Modal>()
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState('')
  const [notice, setNotice] = useState('')
  const token = session?.token
  const isAdmin = session?.user.role === 'admin'

  useEffect(() => {
    const controller = new AbortController()
    api<string[]>('/genres', { signal: controller.signal }).then((values) => {
      if (controller.signal.aborted) return
      setGenres(values)
      setGenre((selected) => values.includes(selected) ? selected : '')
    }).catch(() => {
      // При недоступности жанров поиск по названию и автору остаётся доступен.
    })
    return () => controller.abort()
  }, [refresh])

  useEffect(() => {
    const controller = new AbortController()
    const params = new URLSearchParams({
      q: query, sort, limit: String(PAGE_SIZE), offset: String(page * PAGE_SIZE),
    })
    if (genre) params.set('genre', genre)
    setLoading(true)
    setError('')
    api<BookPage>(`/books?${params}`, { signal: controller.signal }, token)
      .then(async (data) => {
        if (controller.signal.aborted) return
        setResult(data)
        setLoading(false)

        if (data.items.length === 0 && data.total > 0) {
          setPage(Math.max(0, Math.ceil(data.total / PAGE_SIZE) - 1))
        }
        if (token) {
          const values = await api<string[]>('/search-history', { signal: controller.signal }, token)
            .catch(() => [])
          if (!controller.signal.aborted) setRecent(values)
        }
      })
      .catch((failure) => {
        if (controller.signal.aborted) return
        if (failure instanceof ApiError && failure.status === 401 && token) {
          setSession(undefined)
          setRecent([])
          setNotice('Срок входа истёк. Войдите снова для доступа к своему аккаунту.')
          return
        }
        setLoading(false)
        setError(errorMessage(failure))
      })

    return () => controller.abort()
  }, [query, genre, sort, page, refresh, token])

  const pageCount = Math.max(1, Math.ceil((result?.total ?? 0) / PAGE_SIZE))

  function search(value: string) {
    setDraft(value)
    setQuery(value.trim())
    setPage(0)
    setRefresh((previous) => previous + 1)
  }

  function submitSearch(event: FormEvent<HTMLFormElement>) {
    event.preventDefault()
    search(draft)
  }

  function finishMutation(message: string) {
    setModal(undefined)
    setNotice(message)
    setRefresh((previous) => previous + 1)
  }

  function logOut() {
    setSession(undefined)
    setRecent([])
    setNotice('')
  }

  return (
    <>
      <header className="site-header">
        <nav className="container navigation" aria-label="Основное меню">
          <a className="brand" href="/">
            <span className="brand-mark"><BookOpen size={20} strokeWidth={1.65} /></span>
            <span>Книжная полка</span>
          </a>
          <div className="nav-actions">
            <a className="docs-link" aria-label="Документация API" href={`${apiUrl}/docs`} target="_blank" rel="noreferrer">Документация API <ArrowUpRight size={14} /></a>
            {session
              ? <div className="session">
                  <span>{session.user.username}</span>
                  <button className="button" onClick={logOut}><LogOut size={15} /> Выйти</button>
                </div>
              : <button className="button" onClick={() => setModal({ type: 'login' })}><LogIn size={15} /> Войти</button>}
          </div>
        </nav>
      </header>

      <main className="container">
        <section className="hero" aria-labelledby="hero-title">
          <div className="hero-content">
            <h1 id="hero-title">Найдите свою<br />следующую книгу</h1>
            <p>Поиск по названию или имени автора.</p>
            <form className="search" role="search" onSubmit={submitSearch}>
              <Search size={20} aria-hidden="true" />
              <input
                type="search" aria-label="Название книги или автор" placeholder="Например, Дюна"
                value={draft} maxLength={120} onChange={(event) => setDraft(event.target.value)}
              />
              <button className="button button--primary" type="submit">Найти</button>
            </form>
          </div>
        </section>

        {session && recent.length > 0 && (
          <section className="recent" aria-label="Недавние поиски">
            <p><Clock3 size={16} /> Недавние поиски</p>
            {recent.map((value) => <button key={value} onClick={() => search(value)}>{value}</button>)}
          </section>
        )}

        {notice && <div className="notice" role="status">
          {notice}
          <button className="icon-button" onClick={() => setNotice('')} aria-label="Закрыть сообщение"><X size={16} /></button>
        </div>}

        <section className="catalog" aria-labelledby="catalog-title">
          <div className="catalog-bar">
            <div className="catalog-heading">
              <h2 id="catalog-title">Каталог книг</h2>
              {!loading && !error && result && <span className="total" title="Количество найденных книг">{result.total}</span>}
            </div>
            <div className="filters">
              <label className="select">
                <span className="sr-only">Жанр</span>
                <select value={genre} onChange={(event) => { setGenre(event.target.value); setPage(0) }}>
                  <option value="">Все жанры</option>
                  {genres.map((value) => <option key={value}>{value}</option>)}
                </select>
                <ChevronDown size={15} />
              </label>
              <label className="select">
                <span className="sr-only">Сортировка</span>
                <select value={sort} onChange={(event) => { setSort(event.target.value as Sort); setPage(0) }}>
                  <option value="year_desc">Сначала новые</option>
                  <option value="year_asc">Сначала старые</option>
                  <option value="title">По названию</option>
                </select>
                <ChevronDown size={15} />
              </label>
              {isAdmin && <button className="button button--primary" onClick={() => setModal({ type: 'edit' })}><Plus size={17} /> Добавить книгу</button>}
            </div>
          </div>
          {query && <button className="query-chip" onClick={() => search('')} aria-label={`Сбросить поиск: ${query}`}>
            «{query}» <X size={14} />
          </button>}

          {loading && <p className="loading" role="status"><LoaderCircle size={18} /> Загружаем каталог…</p>}
          {!loading && error && <div className="empty" role="alert">
            <p>{error}</p>
            <button className="button" onClick={() => setRefresh((value) => value + 1)}>Повторить</button>
          </div>}
          {!loading && !error && result && (result.items.length > 0
            ? <>
                <div className="book-grid">
                  {result.items.map((book) => <BookCard key={book.id} book={book} open={(id) => setModal({ type: 'details', id })} />)}
                </div>
                {pageCount > 1 && <nav className="pagination" aria-label="Страницы каталога">
                  <button className="button" disabled={page === 0} onClick={() => setPage((value) => value - 1)}><ArrowLeft size={15} /> Назад</button>
                  <span>{page + 1} из {pageCount}</span>
                  <button className="button" disabled={page + 1 >= pageCount} onClick={() => setPage((value) => value + 1)}>Дальше <ArrowRight size={15} /></button>
                </nav>}
              </>
            : <div className="empty">
                <LibraryBig size={28} />
                <h3>Книги не найдены</h3>
                {(query || genre) && <button className="button" onClick={() => { setGenre(''); search('') }}>Сбросить фильтры</button>}
              </div>)}
        </section>
      </main>

      {modal?.type === 'login' && <Dialog key="login" title="Вход в каталог" close={() => setModal(undefined)}>
        <LoginForm onLogin={(newToken, user) => {
          setSession({ token: newToken, user })
          setNotice('')
          setModal(undefined)
        }} />
      </Dialog>}
      {modal?.type === 'details' && <Dialog key={modal.id} title="Карточка книги" close={() => setModal(undefined)}>
        <BookDetails id={modal.id} token={isAdmin ? token : undefined}
          edit={(book) => setModal({ type: 'edit', book })}
          removed={() => finishMutation('Книга удалена из каталога.')} />
      </Dialog>}
      {modal?.type === 'edit' && token && <Dialog key="edit" title={modal.book ? 'Редактировать книгу' : 'Добавить книгу'} close={() => setModal(undefined)}>
        <BookForm book={modal.book} token={token}
          saved={(book) => finishMutation(`«${book.title}» сохранена в каталоге.`)} />
      </Dialog>}
    </>
  )
}
