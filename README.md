# studocs-backend

Серверная часть [StudDocs](https://github.com/oianshek/studocs-infra): API на FastAPI, PostgreSQL, фоновый воркер для писем.

## Запуск

**Обычный способ** — из репозитория `studocs-infra` (он должен лежать рядом):

```bash
cd ../studocs-infra
make env && make up-d && make migrate && make seed && make seed-demo
```

Подробно, с установкой программ и решением проблем: README репозитория `studocs-infra`.

- API: `http://localhost:8000/api`, Swagger: `http://localhost:8000/docs`, проверка: `/health`.

### Без Docker для backend (по желанию)

Нужен Python 3.12. База берётся из Docker (`docker compose up -d db` в `studocs-infra`).

```bash
python3.12 -m venv .venv
source .venv/bin/activate            # Windows: .venv\Scripts\activate
pip install -r requirements.txt
cp .env.template .env.dev            # если файла ещё нет; заполнить пустые значения
export POSTGRES_HOST=localhost STORAGE_DIR=./storage
alembic upgrade head
uvicorn app.main:app --reload
python -m app.worker                 # во втором окне, с теми же export
```

## Настройки

Все настройки — переменные окружения. Описание каждой есть в [.env.template](.env.template) (разработка) и [.env.prod.template](.env.prod.template) (публичный стенд). Заполненные файлы в git не коммитятся. Почта: [MAIL_SETUP.md](MAIL_SETUP.md).

## Структура

```
app/
  routers/       HTTP-эндпоинты: принять запрос, вызвать сервис
  services/      бизнес-правила
  repositories/  вся работа с базой (SQLAlchemy)
  models/        таблицы
  schemas/       формат запросов и ответов (Pydantic)
  deps/          сборка зависимостей (FastAPI Depends), текущий пользователь и роли
  external/      хранилище файлов и отправка писем за интерфейсами Storage и Notifier
  jobs/          seed, seed_demo, test_mail
  utils/         Excel, сроки действия документов
  core/          настройки, подключение к базе, безопасность
  worker.py      отправка очереди писем и истечение статусов
alembic/         миграции базы
```

Зависимости идут в одну сторону: `routers → services → repositories → models`.

## Как добавить функцию

1. Модель в `app/models/`, подключить в `app/models/__init__.py`.
2. Миграция: `make migrations m="описание"` в `studocs-infra`, проверить созданный файл, `make migrate`.
3. Репозиторий в `app/repositories/`, схема в `app/schemas/`, сервис в `app/services/`.
4. Зарегистрировать в `app/deps/repositories.py` и `app/deps/services.py`.
5. Роутер в `app/routers/`, подключить в `app/routers/__init__.py`.

Миграции создаются и применяются вручную, автоматически при запуске они не выполняются.

## API кратко

| Префикс | Кому | Что |
|---|---|---|
| `/api/auth` | все | вход, выход, приглашение, согласие |
| `/api/students`, `/api/groups` | деканат | список, импорт и экспорт Excel, приглашения |
| `/api/catalog` | деканат | типы документов, шаблоны, категории, причины отказа |
| `/api/collections` | деканат | сборы, добавление студентов, выгрузки |
| `/api/applications`, `/api/documents` | деканат | проверка; файл документа доступен и владельцу |
| `/api/registry` | деканат | реестр статусов и выгрузка |
| `/api/me` | студент | свои заявки и документы |

Авторизация — JWT в httpOnly-cookie.

## Файлы и письма

- Загруженные файлы лежат в docker-томе (`STORAGE_DIR`), в базе только сведения о них. Отдаются только через API с проверкой прав.
- Письма сначала попадают в таблицу `notifications`, отправляет их `worker`. Ошибка видна в колонке `error`.

Автотестов в проекте пока нет.
