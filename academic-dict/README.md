# Academic Dictionary

Академический словарь в стиле Reverso: переводы и примеры в контексте.
Языки: English, Русский, Oʻzbekcha (латиница и кириллица), Türkçe, 中文.

Архитектура описана в документе проекта `architecture-mvp.md`.

## Стек

| Часть | Технология |
|---|---|
| Backend | Python 3.13, Django 5.2 LTS, Django REST Framework |
| Frontend | Next.js 16, React 19, TypeScript |
| БД | PostgreSQL 17 (+ `pg_trgm` для поиска с опечатками) |
| Кэш и rate limit | Redis 7 |
| Окружение | Docker Compose (только локально) |

## Быстрый старт

Нужны: Docker Desktop, Git.

```bash
# 1. Создать .env из шаблона и заменить все <CHANGE_ME_...> своими значениями
cp .env.example .env
#   секретный ключ:  python -c "import secrets; print(secrets.token_urlsafe(50))"

# 2. Запустить всё
docker compose up --build

# 3. В другом окне: демо-данные и администратор
docker compose exec backend python manage.py seed_demo
docker compose exec backend python manage.py createsuperuser
```

После запуска:
- сайт — http://localhost:3000
- API — http://localhost:8000/api/v1/search?q=analyse&from=en&to=uz
- админка — http://localhost:8000/<DJANGO_ADMIN_URL из .env>

## Структура

```
backend/
  config/            настройки Django (всё из переменных окружения)
  dictionary/
    models.py        модель данных
    normalize.py     нормализация: регистр, турецкая I/ı, узбекская латиница↔кириллица
    views.py         API v1 (только чтение)
    serializers.py   валидация входа и явные DTO на выходе
    tests/           тесты (нормализация, API, лимиты)
    management/commands/seed_demo.py   демо-данные
frontend/
  app/               страницы: главная (поиск), /word/[id] (карточка слова, SSR)
  components/        поиск с debounce, подсветка, переключатель uz-письменности
  lib/api.ts         типизированный клиент API
docker-compose.yml   PostgreSQL, Redis, backend, frontend
```

## API v1

| Метод | Путь | Описание |
|---|---|---|
| GET | `/api/v1/autocomplete?q=&lang=` | Подсказки (до 10) |
| GET | `/api/v1/search?q=&from=&to=` | Поиск по любой форме слова, при опечатке — нечёткий поиск |
| GET | `/api/v1/words/{id}?to=` | Карточка слова |
| GET | `/api/v1/words/{id}/examples?to=&page=` | Примеры с подсветкой (смещения, не HTML) |
| GET | `/api/v1/lists/{code}?page=` | Слова академического списка |
| GET | `/api/v1/sources` | Источники и лицензии |
| GET | `/healthz` | Проверка, что сервис жив |

## Тесты

```bash
docker compose exec backend python manage.py test dictionary
```

## Работа в PyCharm

1. Open → папка проекта.
2. Interpreter: *Add Interpreter → Docker Compose → service `backend`* (или локальный `.venv`, созданный `uv sync` в `backend/`).
3. Фронтенд открывается в той же IDE или в VS Code (`frontend/`).

## Безопасность — правила проекта

- `.env` никогда не коммитим; в репозитории только `.env.example` с заглушками.
- PostgreSQL и Redis слушают только `127.0.0.1`.
- Все публичные эндпоинты явно помечены `AllowAny`; по умолчанию доступ закрыт.
- Ввод: длина запроса ≤ 100 символов, языки — только из списка; запросы к БД — только через ORM.
- Тексты предложений выводятся как текст, подсветка — по смещениям. `dangerouslySetInnerHTML` не используем.
- Rate limit на поиск и подсказки, пагинация с максимумом 50, таймаут запросов к БД 3 с.
- Зависимости зафиксированы: `backend/uv.lock`, `frontend/package-lock.json`.

### Чек-лист перед выходом на хостинг (ещё не сделано)

- [ ] `DJANGO_DEBUG=false`, свои `ALLOWED_HOSTS`, `CORS_ALLOWED_ORIGINS`, HTTPS.
- [ ] 2FA для админки (например, `django-otp`) и отдельные роли для редакторов.
- [ ] Продакшн-образ: gunicorn вместо `runserver`, `next build && next start`.
- [ ] CSP с nonce вместо `'unsafe-inline'` для скриптов.
- [ ] Секреты — в хранилище секретов хостинга, не в файле.
- [ ] Бэкапы БД и проверка восстановления.
- [ ] Dependabot (или аналог) для обновления зависимостей.
