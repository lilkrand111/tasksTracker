# Трекер задач

Веб-приложение для управления личными задачами и проектами. Сервер на **FastAPI** отдаёт REST API и веб-интерфейс на чистом JavaScript. Данные хранятся в **PostgreSQL**.

## Возможности

- **Аутентификация** работает по логину и паролю (OAuth2 password flow). При входе сервер выдаёт JWT access-токен и refresh-токен с ротацией.
- **Проекты** можно создавать, редактировать, искать по названию и удалять.
- **Задачи** можно создавать отдельно или внутри проекта, редактировать, отмечать выполненными, возвращать в работу и удалять. Поиск по названию можно сочетать с фильтрами по приоритету, проекту и статусу.
- **Изоляция данных** позволяет каждому пользователю видеть только свои задачи и проекты. При обращении к чужой записи по её ID сервер возвращает `404`.
- **Веб-интерфейс** позволяет переключаться между проектами и фильтровать задачи. Клавиша `N` (`Т` в русской раскладке) открывает форму создания задачи.

## Стек

| Слой | Технологии |
|---|---|
| API | FastAPI, Pydantic v2, pydantic-settings |
| БД | PostgreSQL 16, SQLAlchemy 2 (async) + psycopg 3 |
| Миграции | Alembic |
| Безопасность | PyJWT (HS256), pwdlib (Argon2) |
| Тесты | pytest, pytest-asyncio, HTTPX |
| Фронтенд | HTML + CSS + JS-модули, без сборки и зависимостей |
| Окружение | Python 3.12, [uv](https://docs.astral.sh/uv/), Docker Compose (для БД) |

## Структура проекта

```
tasksTracker/
├── backend/
│   ├── main.py          # создание приложения, подключение роутеров и статики
│   ├── config.py        # настройки из .env (pydantic-settings)
│   ├── database.py      # async engine, фабрика сессий, Base
│   ├── models.py        # ORM-модели: User, Task, Project, RefreshToken
│   ├── schemas.py       # Pydantic-схемы запросов и ответов
│   ├── security.py      # хеширование паролей, JWT, refresh-токены, текущий пользователь
│   ├── deps.py          # получение задачи/проекта с проверкой владельца
│   ├── tests/           # интеграционные тесты API и фикстуры
│   └── routers/
│       ├── auth.py      # /register, /token, /token/refresh, /logout
│       ├── projects.py  # /projects
│       └── tasks.py     # /tasks
├── alembic/             # миграции БД
├── frontend/
│   ├── index.html
│   ├── styles.css
│   └── js/
│       ├── api.js       # клиент API: хранение токенов, авто-refresh
│       └── app.js       # интерфейс, роутинг по hash, формы
├── docker-compose.yml   # отдельные базы для разработки и тестов
├── alembic.ini
├── pyproject.toml
└── .env.example
```

## Быстрый старт

### 1. Зависимости

Нужны Python 3.12 или новее, [uv](https://docs.astral.sh/uv/getting-started/installation/) и Docker с Compose. Запустите Docker и выполните команды в терминале.

```bash
git clone https://github.com/lilkrand111/tasksTracker.git
cd tasksTracker
uv sync
```

Если проект уже скачан, начните с `uv sync` в корне репозитория.

### 2. База данных

```bash
docker compose up -d --wait db
```

Команда запускает PostgreSQL 16 на `localhost:5432` и ждёт, пока база `taskstracker` будет готова принимать подключения.

### 3. Переменные окружения

При первом запуске скопируйте шаблон и сгенерируйте ключ для подписи JWT.

```bash
cp .env.example .env
openssl rand -hex 32
```

В файле `.env` заполните все четыре переменные. В `SECRET_KEY` вставьте строку, которую вывела команда `openssl`.

| Переменная | Описание | Пример |
|---|---|---|
| `DB_URL` | строка подключения SQLAlchemy (драйвер psycopg) | `postgresql+psycopg://tasks:tasks@localhost:5432/taskstracker` |
| `SECRET_KEY` | ключ подписи JWT | вывод `openssl rand -hex 32` |
| `ACCESS_TOKEN_EXPIRE_MINUTES` | время жизни access-токена, мин | `30` |
| `REFRESH_TOKEN_EXPIRE_DAYS` | время жизни refresh-токена, дни | `30` |

Приложение и Alembic используют один и тот же `DB_URL`.

### 4. Миграции

```bash
uv run alembic upgrade head
```

### 5. Запуск

```bash
uv run uvicorn backend.main:app --reload --port 8000
```

- Веб-интерфейс: <http://localhost:8000/>
- Swagger UI: <http://localhost:8000/docs>. Кнопка **Authorize** работает через `/token`.
- [Проверка API](http://localhost:8000/health) возвращает `{"status":"OK"}`. Подключение к БД этот запрос не проверяет.

Для повторного запуска достаточно выполнить `docker compose up -d --wait db` и команду запуска Uvicorn. Если появились новые миграции, перед запуском сервера выполните `uv run alembic upgrade head`.

## Тесты

После `uv sync` и настройки `.env` запустите отдельную базу `taskstracker_test` на порту `5433`. HTTPX отправляет запросы прямо в приложение, поэтому запускать Uvicorn и основную базу для тестов не нужно.

```bash
docker compose up -d db_test
docker compose exec db_test pg_isready -h 127.0.0.1 -U tasks -d taskstracker_test
```

Если база ещё запускается, повторите вторую команду через несколько секунд. Когда `pg_isready` выведет `accepting connections`, запустите тесты из корня проекта.

```bash
uv run pytest -v
```

Тесты проверяют регистрацию и токены, работу с задачами и проектами, фильтры, пагинацию, права доступа и каскадное удаление. Для запуска одного файла укажите его путь, например `uv run pytest -v backend/tests/test_projects.py`.

**Используйте только отдельную тестовую базу.** В `backend/tests/conftest.py` задан `TEST_DB_URL`. Фикстуры пересоздают таблицы при запуске, очищают их перед каждым тестом и удаляют после прогона. Миграции для тестов запускать не нужно.

Остановить тестовую базу можно командой `docker compose stop db_test`.

## API

Все эндпоинты `/projects` и `/tasks` требуют заголовок `Authorization: Bearer <access_token>`. При отсутствии или истечении срока действия токена сервер возвращает `401`, при ошибке валидации запроса — `422`.

### Аутентификация

| Метод | Путь | Тело | Ответ |
|---|---|---|---|
| `POST` | `/register` | JSON `{login, password}` | `201` `{id, login}` или `409`, если логин занят |
| `POST` | `/token` | поля формы `username`, `password` | `{access_token, refresh_token, token_type}` |
| `POST` | `/token/refresh` | JSON `{refresh_token}` | новая пара токенов, старый refresh-токен перестаёт работать |
| `POST` | `/logout` | JSON `{refresh_token}` | `204`, refresh-токен удаляется |

Логин хранится в нижнем регистре, поэтому вход не зависит от регистра букв. После выхода уже выданный access-токен действует до истечения срока, а получить новый по отозванному refresh-токену нельзя.

### Поиск и пагинация

У списков проектов и задач общие параметры. Результаты отсортированы по возрастанию `id`.

| Параметр | Как работает |
|---|---|
| `limit` | Количество записей на странице, от 1 до 100. По умолчанию 20. |
| `offset` | Сколько записей пропустить с начала списка. По умолчанию 0. |
| `search` | Поиск подстроки в названии без учёта регистра, от 1 до 200 символов. |

### Проекты: `/projects`

| Метод | Путь | Описание |
|---|---|---|
| `POST` | `/projects` | создать проект `{name, description?}` |
| `GET` | `/projects` | список своих проектов с поиском и пагинацией |
| `GET` | `/projects/{id}` | получить проект |
| `PUT` | `/projects/{id}` | заменить `name` и `description` |
| `DELETE` | `/projects/{id}` | удалить проект **вместе со всеми его задачами** |

### Задачи: `/tasks`

| Метод | Путь | Описание |
|---|---|---|
| `POST` | `/tasks` | создать задачу `{title, description?, priority?, project_id?}` |
| `GET` | `/tasks` | список своих задач с поиском, пагинацией и фильтрами `priority`, `project_id`, `is_done` |
| `GET` | `/tasks/{id}` | получить задачу |
| `PUT` | `/tasks/{id}` | заменить `title`, `description`, `priority` и `project_id`, сохранив статус |
| `PATCH` | `/tasks/{id}/is_done` | отметить задачу выполненной (`{"is_done": true}`) или вернуть в работу (`{"is_done": false}`) |
| `DELETE` | `/tasks/{id}` | удалить задачу |

Новая задача получает статус `is_done=false`. В интерфейсе по умолчанию открыты «Активные». API без фильтра `is_done` возвращает и активные, и выполненные задачи.

Приоритеты от `1` до `4` соответствуют уровням «Низкий», «Обычный», «Высокий» и «Срочный». Если при `PUT` передать только `title`, приоритет вернётся к `2`, а описание и привязка к проекту сбросятся.

Если указать в `project_id` чужой или несуществующий проект, сервер вернёт `404`.

### Пример через curl

Оставьте сервер запущенным. Во втором терминале откройте корень проекта и выполните команды по порядку.

```bash
# Регистрация
curl -X POST localhost:8000/register \
  -H 'Content-Type: application/json' \
  -d '{"login": "alice", "password": "secret"}'

# Вход
TOKEN=$(curl -fsS localhost:8000/token \
  -d 'username=alice&password=secret' | uv run python -c 'import sys, json; print(json.load(sys.stdin)["access_token"])')

# Создание задачи
TASK_ID=$(curl -fsS localhost:8000/tasks \
  -H "Authorization: Bearer $TOKEN" \
  -H 'Content-Type: application/json' \
  -d '{"title": "Написать README", "priority": 3}' | uv run python -c 'import sys, json; print(json.load(sys.stdin)["id"])')

# Активные задачи с высоким приоритетом
curl "localhost:8000/tasks?priority=3&is_done=false" -H "Authorization: Bearer $TOKEN"

# Отметить созданную задачу выполненной
curl -X PATCH "localhost:8000/tasks/$TASK_ID/is_done" \
  -H "Authorization: Bearer $TOKEN" \
  -H 'Content-Type: application/json' \
  -d '{"is_done": true}'
```

## Модель данных

```
users ─┬─< projects ─< tasks
       ├─< tasks            (задача может быть без проекта)
       └─< refresh_tokens
```

- `users`: `id`, `login` (уникальный, до 50 символов), `hashed_password`.
- `projects`: `id`, `name`, `description`, `user_id`.
- `tasks`: `id`, `title`, `description`, `priority` (CHECK 1–4, по умолчанию 2), `is_done` (по умолчанию `false`), `user_id`, `project_id` (может быть пустым).
- `refresh_tokens`: `id`, `user_id`, `token_hash` (SHA-256), `expires_at`.

Все внешние ключи заданы с `ON DELETE CASCADE`. При удалении пользователя удаляются его проекты, задачи и токены, при удалении проекта — его задачи.

## Безопасность

- Пароли хешируются Argon2 (`pwdlib`). Хеширование вынесено в отдельный поток, чтобы не блокировать event loop.
- Если пользователь не найден, сервер проверяет пароль по фиктивному хешу, чтобы уменьшить разницу во времени ответа.
- Refresh-токен — случайная строка. В базе хранится только её SHA-256-хеш. При каждом обновлении токен меняется.
- При запуске приложения и затем каждые 24 часа фоновая задача удаляет из БД истёкшие refresh-токены.
- Веб-клиент хранит токены в `localStorage`. На `401` он один раз пробует обновить токен, параллельные запросы при этом используют общий refresh.

## Миграции

Создать новую миграцию по изменениям в `backend/models.py`:

```bash
uv run alembic revision --autogenerate -m "описание изменений"
uv run alembic upgrade head
```

Откатить последнюю миграцию:

```bash
uv run alembic downgrade -1
```
