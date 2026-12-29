-- Поиск без учёта регистра. Похожий запрос с параметрами выполняется в catalog/books.py.
SELECT id, title, year
FROM books
WHERE title ILIKE '%python%'
ORDER BY year DESC, id LIMIT 10;

-- У каждой книги есть существующий автор благодаря внешнему ключу.
SELECT b.title, a.name
FROM books AS b INNER JOIN authors AS a ON a.id = b.author_id
ORDER BY b.id LIMIT 10;

-- LEFT JOIN позволяет увидеть автора, у которого нет книг.
SELECT a.name, count(b.id) AS book_count
FROM authors AS a LEFT JOIN books AS b ON a.id = b.author_id
GROUP BY a.id ORDER BY book_count, a.name;

-- На десяти строках PostgreSQL обычно выберет Seq Scan.
EXPLAIN (ANALYZE, BUFFERS)
SELECT id, title FROM books WHERE title ILIKE '%python%';

-- Сравнение планов на 50 000 строках во временной таблице текущего сеанса.
CREATE TEMP TABLE explain_books AS
SELECT n AS id, CASE WHEN n % 100 = 0 THEN 'Python ' ELSE 'Book ' END || n AS title
FROM generate_series(1, 50000) AS n;
ANALYZE explain_books;
EXPLAIN (ANALYZE, BUFFERS)
SELECT id FROM explain_books WHERE title ILIKE '%python%';
CREATE INDEX explain_books_title_idx ON explain_books USING gin (title gin_trgm_ops);
ANALYZE explain_books;
EXPLAIN (ANALYZE, BUFFERS)
SELECT id FROM explain_books WHERE title ILIKE '%python%';
DROP TABLE explain_books;

-- После ROLLBACK временная для упражнения запись исчезнет.
BEGIN;
INSERT INTO authors (name) VALUES ('Учебный автор для ROLLBACK')
ON CONFLICT DO NOTHING;
SELECT name FROM authors WHERE name = 'Учебный автор для ROLLBACK';
ROLLBACK;
SELECT name FROM authors WHERE name = 'Учебный автор для ROLLBACK';
