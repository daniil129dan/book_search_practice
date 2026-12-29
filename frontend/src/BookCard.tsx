import {
  ArrowUpRight, BookOpen, Braces, CodeXml, Database, Globe, Mountain, Orbit, Workflow,
} from 'lucide-react'
import type { Book } from './api'

const covers = {
  'Программирование': ['forest', CodeXml],
  'Алгоритмы': ['indigo', Workflow],
  'Архитектура': ['ochre', Braces],
  'Веб-разработка': ['pine', Globe],
  'Базы данных': ['clay', Database],
  'Классика': ['brick', Mountain],
  'Фантастика': ['plum', Orbit],
  'Антиутопия': ['indigo', Orbit],
} as const

export function BookCover({ book }: { book: Book }) {
  const [color, Icon] = covers[book.genre as keyof typeof covers] ?? ['forest', BookOpen]
  return (
    <div className={`cover cover--${color}`} aria-hidden="true">
      <Icon size={28} strokeWidth={1.2} />
    </div>
  )
}

export function BookCard({ book, open }: { book: Book; open: (id: number) => void }) {
  return (
    <article className="book-card">
      <BookCover book={book} />
      <div className="book-info">
        <p className="book-genre">{book.genre}</p>
        <h3><button type="button" onClick={() => open(book.id)}>{book.title}</button></h3>
        <p className="book-author">{book.author}</p>
        <p className="book-year">{book.year}</p>
      </div>
      <ArrowUpRight className="card-arrow" size={17} aria-hidden="true" />
    </article>
  )
}
