# Книжная полка

Учебный каталог книг на Python, FastAPI, PostgreSQL, Redis, React и TypeScript. Можно искать по названию или автору, фильтровать по жанру, открывать карточки книг и проверять, как роль меняет доступ к операциям. Для администратора есть добавление, редактирование и удаление прямо из интерфейса.

Полный разбор теории, запуска и кода с упражнениями есть в [учебнике по проекту](STUDY_GUIDE.md).

## Запуск

В терминале из этой папки при запущенном Docker Desktop:

```bash
python3 -m catalog.setup_env
docker compose up -d --build --wait
```

- [Книжная полка](http://localhost:4173) открывает интерфейс.
- [Swagger UI](http://localhost:8000/docs) позволяет отправлять запросы к API.
- [Поиск Python](http://localhost:8000/books?q=python&limit=2) показывает JSON напрямую.
- `docker compose logs -f api` показывает запросы и ошибки API. `docker compose down` останавливает сервисы с сохранением каталога в томе PostgreSQL.

В `.env` лежат сгенерированные пароли. Имя пользователя `reader` соответствует `READER_PASSWORD`, имя `admin` — `ADMIN_PASSWORD`. Записи и хэши начальных паролей загружаются один раз при первой инициализации PostgreSQL. Первый запуск импортирует книги с ID 1–10 из [books.json](books.json). Записи 11 и 12 остаются в исходном JSON вместе с остальными данными.

## Как проходит запрос

```mermaid
flowchart LR
    UI["React · форма поиска"] -->|"fetch · HTTP"| API["FastAPI · GET /books"]
    API -->|"параметры запроса и Bearer"| Validation["Pydantic и Depends"]
    Validation -->|"запрос с параметрами"| PG[("PostgreSQL")]
    API -->|"история вошедшего пользователя"| Redis[("Redis")]
    API -->|"JSON · BookPage"| UI
```

## Что разобрать по порядку

| Тема | Где смотреть и что попробовать |
| --- | --- |
| Типы, коллекции и сложность | [catalog/practice.py](catalog/practice.py) и [catalog/demo_data.py](catalog/demo_data.py). JSON загружается в `list` из `dict`. Книгу можно искать перебором списка за O(n) или заранее построить словарь за O(n) и искать в среднем за O(1). `set` собирает уникальные жанры, `tuple` возвращает упорядоченный неизменяемый снимок. В книге есть `int` и `str`, `None` появляется для отсутствующего ID, `bool` видно в `delete_book` в [catalog/books.py](catalog/books.py). Метод `average_year` возвращает `float` для непустой подборки. |
| ООП, файлы и ошибки | `BookIndex.__init__` строит внутренний индекс в `self._by_id`. `find` возвращает копию записи и сохраняет инкапсуляцию. `BookReport` задаёт абстракцию, `TextReport` и `JsonReport` наследуют её и реализуют полиморфный `render`. `path.open` работает как `with open`, а `try/except` превращает проблемы с файлом в понятную ошибку CLI. |
| HTTP, JSON и REST | Сопоставь обработчики в [catalog/main.py](catalog/main.py) с запросами из [frontend/src/api.ts](frontend/src/api.ts). Изучи метод, URL, заголовки, тело и ответ во вкладке Network браузера. REST — архитектурный стиль, FastAPI — фреймворк для реализации API. HTTPS добавляет TLS к HTTP. Ниже есть локальное упражнение с TLS. |
| FastAPI, Pydantic и async | В [catalog/main.py](catalog/main.py) есть декораторы маршрутов, параметр пути `book_id`, query-параметры `q`, `sort`, `limit`, зависимости для БД и ролей. В [catalog/schemas.py](catalog/schemas.py) модель `Book` наследуется от `BookCreate`. Проверь лишнее поле или строку вместо года и посмотри на 422. |
| PostgreSQL и SQL | [sql/schema.sql](sql/schema.sql) описывает первичные и внешние ключи, ограничения и индексы. [catalog/books.py](catalog/books.py) выполняет `ILIKE`, `ORDER BY`, `LIMIT`, `INNER JOIN`, `LEFT JOIN`, вставку, обновление и удаление. [sql/practice.sql](sql/practice.sql) показывает `ROLLBACK` и позволяет сравнить планы с индексом и без него. |
| Redis и NoSQL | [catalog/history.py](catalog/history.py) хранит последние пять поисков пользователя в Redis List. У ключа есть TTL в семь дней после последнего поиска. PostgreSQL отвечает за связанные данные каталога и их целостность, Redis обслуживает короткоживущую историю по ключу. |
| Аутентификация, авторизация и RBAC | [catalog/security.py](catalog/security.py) выдаёт и проверяет подписанный JWT. `login` проверяет Argon2-хэш пароля. `require_user` проверяет личность, `require_admin` проверяет роль из базы. Повтори один запрос без токена, под `reader` и под `admin`. |
| SQL-инъекции и CORS | Значения в SQL передаются отдельно через параметры Psycopg `%s`. Для `ORDER BY` используется фиксированный словарь допустимых выражений. `CORSMiddleware` задаёт разрешённые веб-источники по схеме, хосту и порту. Сравни запросы с разрешённым и другим `Origin` через Network либо упражнение ниже. |
| HTML, CSS, JS, TypeScript и React | [frontend/index.html](frontend/index.html) задаёт документ. [frontend/src/styles.css](frontend/src/styles.css) применяет Grid для карточек и Flexbox для панели управления. [frontend/src/api.ts](frontend/src/api.ts) использует `fetch`, интерфейсы `Book` и `BookInput`. В [App.tsx](frontend/src/App.tsx) есть `useState` и `useEffect`, в [BookCard.tsx](frontend/src/BookCard.tsx) — props. |
| venv, Git, Docker | [requirements.txt](requirements.txt) задаёт версии зависимостей Python, [package-lock.json](frontend/package-lock.json) фиксирует зависимости фронтенда. [.gitignore](.gitignore) исключает секреты и окружения. [Dockerfile](Dockerfile) собирает API, [frontend/Dockerfile](frontend/Dockerfile) собирает интерфейс и отдаёт статику, [compose.yaml](compose.yaml) связывает четыре сервиса. |

### 1. Python без сервера

```bash
python3 -m catalog.practice --id 8
python3 -m catalog.practice --id 8 --json
python3 -m catalog.practice --stats
python3 -m catalog.practice --id 99
python3 -m catalog.practice --file missing.json
```

Добавь `--genre` для фильтрации. Убедись, что средний год пересчитывается по отфильтрованной подборке. Оценка O(1) для `dict` и `set` относится к среднему случаю.

### 2. API в Swagger

| Запрос | Что проверить |
| --- | --- |
| `GET /books?q=дюна&limit=1` | `200`, поиск без учёта регистра и поля пагинации `items`, `total`, `limit`, `offset` |
| `GET /books/8` и `GET /books/999999` | `200` для существующей книги, `404` для отсутствующей |
| `POST /books` | `401` без входа, `403` с ролью `reader`, `201` с ролью `admin` и заголовок `Location` |
| `PUT /books/{id}` | `200`, передай все поля карточки |
| `PATCH /books/{id}` | `200` с `{"year": 2025}`, `400` с `{}`, `422` с `{"year": "текст"}` |
| `DELETE /books/{id}` | `204` без тела. Следующий GET вернёт `404` |
| `GET /authors` | У автора удалённой книги остаётся запись. `LEFT JOIN` показывает `book_count: 0` |
| `GET /search-history` | После поиска под `reader` сеанс `admin` имеет свою историю |

Для POST или PUT попробуй `{"title":"Учебная книга","author":"Учебный автор","year":2024,"genre":"Практика"}`. Нажми **Authorize** в Swagger и заполни имя и пароль. Swagger отправит форму на `POST /auth/token`, затем добавит `Authorization: Bearer …` к защищённым операциям. Временно добавь `raise RuntimeError("Учебный пример")` в `health` при локальном запуске API. Ответ `500` и traceback в терминале покажут, как выглядит необработанная ошибка. После упражнения убери эту строку.

В [catalog/main.py](catalog/main.py) `await` позволяет циклу событий обслуживать другие задачи во время ожидания PostgreSQL и Redis. Проверка Argon2 занимает CPU и выполняется в пуле потоков. Для CPU-нагрузки в обычном Python часто применяют отдельные процессы. Несколько Uvicorn-воркеров — пример запуска нескольких процессов приложения. FastAPI удобен для типизированного API и OpenAPI, Django включает ORM и админку, Flask даёт минимальный набор для веб-приложения.

### 3. SQL, транзакции и Redis

```bash
docker compose exec -T db psql -U catalog -d catalog < sql/practice.sql
docker compose exec redis redis-cli SCAN 0 MATCH 'catalog:searches:*'
```

В PostgreSQL B-tree на `year` может помочь с сортировкой, GIN с `pg_trgm` — с подстрокой и `ILIKE`. На маленькой таблице последовательное чтение может быть быстрее индекса. Индексы занимают место и требуют обновления при записи. Упражнение с временной таблицей показывает разницу на большем объёме. [Документация pg_trgm](https://www.postgresql.org/docs/17/pgtrgm.html)

Начальная загрузка книг и пользователей выполняется в одной транзакции. При создании книги в одной транзакции добавляются запись автора и сама книга. Атомарность отвечает за выполнение всех шагов вместе. Согласованность поддерживают ограничения БД. Изоляция управляет видимостью параллельных изменений. Долговечность сохраняет подтверждённые записи после сбоя.

### 4. Безопасность и CORS

Подписанный JWT состоит из заголовка, открытого payload и подписи. Токен живёт 45 минут, а закрытие или перезагрузка вкладки очищает токен из памяти React. Пароли в таблице пользователей представлены солёными Argon2-хэшами. [Руководство FastAPI по JWT и паролям](https://fastapi.tiangolo.com/tutorial/security/oauth2-jwt/)

Проверь, как сервер отвечает на CORS preflight. Повтори запрос с `http://localhost:9999` и сравни статус и `Access-Control-Allow-Origin`. CORS применяет браузер, права на запись проверяются FastAPI независимо от CORS. [Руководство MDN по CORS](https://developer.mozilla.org/en-US/docs/Web/HTTP/Guides/CORS)

```bash
curl -i -X OPTIONS http://localhost:8000/books \
  -H 'Origin: http://localhost:4173' \
  -H 'Access-Control-Request-Method: POST' \
  -H 'Access-Control-Request-Headers: authorization,content-type'
```

### 5. Разработка и HTTPS

Для локальной разработки API запусти только PostgreSQL и Redis из Compose, а Uvicorn — из изолированного окружения. Команды ниже рассчитаны на Python 3.14 и macOS/Linux.

```bash
docker compose stop web api
docker compose up -d --wait db redis
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
POSTGRES_PORT=5433 REDIS_URL=redis://127.0.0.1:6380/0 \
  uvicorn catalog.main:app --env-file .env --reload
```

В другом терминале запусти фронтенд с Node.js 22.12 или новее. Он откроется на [localhost:5173](http://localhost:5173).

```bash
cd frontend
npm ci
npm run dev
```

Для отдельного опыта с TLS создай локальный самоподписанный сертификат и запусти API на 8443 из корня проекта в активном окружении. `--cacert` указывает curl явно доверять этому сертификату при проверке HTTPS.

```bash
mkdir -p certs
openssl req -x509 -newkey rsa:2048 -nodes -days 7 \
  -keyout certs/dev.key -out certs/dev.crt -subj '/CN=localhost' \
  -addext 'subjectAltName=DNS:localhost'

POSTGRES_PORT=5433 REDIS_URL=redis://127.0.0.1:6380/0 \
  uvicorn catalog.main:app --env-file .env --port 8443 \
    --ssl-keyfile certs/dev.key --ssl-certfile certs/dev.crt
```

Из другого терминала:

```bash
curl -i --cacert certs/dev.crt https://localhost:8443/health
```

### 6. Git

`git init` создаёт историю в папке. `git status --short` показывает состояние рабочего дерева. `git add .` добавляет файлы в индекс. Проверь `git diff --cached --stat` перед первым коммитом. `git commit -m "Add book catalog"` сохраняет снимок локально. Для публикации укажи URL своего репозитория через `git remote add origin <URL>`, затем запусти `git push -u origin HEAD`.

## Иллюстрация

Баннер [frontend/public/library.webp](frontend/public/library.webp) создан встроенным ImageGen. Промпт:

> Use case: photorealistic-natural. Asset type: background for an editorial Russian book catalog web hero. Wide horizontal editorial still life, near-black forest-green matte backdrop and table. On the right half only, a small stack of antique olive and ocher clothbound books with tactile frayed edges, an open book on top and one deep brick book underneath, dramatically lit from the upper right with soft warm afternoon light. The left 55% is completely empty and uniformly very dark forest green, ready for light overlaid web copy. Frame the stack on the right, with enough margin to crop to a 4:1 horizontal banner, natural paper grain and restrained colors. No added text, no legible lettering, no logos, no watermark.
