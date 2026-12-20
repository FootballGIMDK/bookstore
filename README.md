# Bookstore

![CI](https://github.com/FootballGIMDK/bookstore/actions/workflows/django.yml/badge.svg)
![Python](https://img.shields.io/badge/python-3.12-blue)
![Django](https://img.shields.io/badge/django-5.2-green)
![Coverage](https://img.shields.io/badge/coverage-96%25-brightgreen)
![Code style: black](https://img.shields.io/badge/code%20style-black-000000.svg)

Інтернет магазин книг на Django. Домашні завдання курсу Python Pro with AI (Hillel).
Кожне ДЗ в окремій гілці `homework/lesson_N`, наступна гілка створена від попередньої.

## ДЗ 10. Django: налаштування проєкту

- моделі `Book` і `Category` (app `catalog`)
- адмінка: книги інлайном у категорії, фільтри, пошук
- ORM запити з `filter`, `annotate`, `Q` у `catalog/queries.py`

## ДЗ 14. Views у Django

- Class-Based Views: `ListView`, `DetailView`, `CreateView`, `UpdateView`, `DeleteView` (`catalog/views.py`)
- шаблони на Bootstrap 5: `base.html` з navbar, список книг з пагінацією (6 на сторінку)
- фільтри у списку: пошук, категорія, ціна від/до, тільки в наявності, сортування
- статичні файли в `static/`, URL з namespace `catalog:`

## ДЗ 16. Авторизація та безпека в Django

- Custom User Model (`users.User` на основі `AbstractUser`, поля email, phone, address)
- login / logout / register / profile (app `users`)
- групи `Managers` і `Customers` з правами (`python manage.py create_groups`),
  нові користувачі автоматично потрапляють у `Customers`
- додавати, редагувати і видаляти книги можуть тільки ті, в кого є права (`PermissionRequiredMixin`)
- Django Debug Toolbar (тільки при `DEBUG=True`)
- logging у консоль і файл `logs/app.log` (логіни, створення/видалення книг, всі запити)
- custom middleware `users.middleware.RequestTimeMiddleware` - рахує час запиту, пише в лог
  і додає заголовок `X-Request-Time-ms`

## ДЗ 18. Docker

- `Dockerfile` для Django і `docker-compose.yml` з сервісами `web`, `db` (PostgreSQL 16), `redis`
- volumes для даних postgres, redis і статики, healthchecks для всіх сервісів
- `docker-entrypoint.sh` чекає postgres, робить міграції, створює групи і collectstatic
- налаштування з `.env` (приклад в `.env.example`), якщо `POSTGRES_DB` не заданий - буде sqlite

Запуск у докері:

```bash
cp .env.example .env
docker compose up -d --build
```

Сайт на http://localhost:8000 (інший порт: `WEB_PORT=8010 docker compose up -d`).
З ДЗ 31 сайт відкривається через nginx.

Перенесення даних з SQLite в PostgreSQL:

```bash
# 1. вивантажити дані з sqlite (без POSTGRES_DB в .env)
python manage.py dumpdata catalog --indent 2 -o fixtures/catalog.json
# 2. завантажити в postgres
docker compose exec web python manage.py loaddata fixtures/catalog.json
```

## ДЗ 21. Інтеграція платежів та транзакційність

- моделі `Order` і `OrderItem` (app `orders`), адмінка з інлайном `OrderItem`
- кошик у сесії - клас `Cart` в `cart/cart.py` (методи `add`, `remove`, `clear`, `get_total_price`),
  кількість у кошику видно в navbar
- оформлення замовлення в `transaction.atomic` (`orders/services.py`): створюється замовлення,
  позиції і зменшується склад; якщо книги не вистачає - все відкочується
- оплата через Stripe Checkout Session (`orders/payments.py`), після оплати статус `paid`,
  є webhook `/orders/stripe/webhook/`
- лист покупцю після створення замовлення (в розробці друкується в консоль)
- сторінка "My orders" для залогіненого користувача

Для оплати треба тестові ключі Stripe у `.env` (`STRIPE_SECRET_KEY`), тестова картка `4242 4242 4242 4242`.

## ДЗ 24. Тестування та інтернаціоналізація

- дві мови: українська (за замовчуванням) і англійська, перемикач мови в navbar
- перекладені моделі (`verbose_name`), шаблони (`{% translate %}`), форми і повідомлення,
  файли `locale/uk/LC_MESSAGES/django.po` і `.mo`
- 3 async views з async запитами до БД (`catalog/async_views.py`):
  `/stats/`, `/api/search/?q=...`, `/api/books/<id>/availability/`
- тести на pytest-django в папці `tests/`: 50 unit тестів (моделі, форми, кошик, views, сервіси)
  і 19 integration тестів (`tests/test_flows.py`, сценарії користувача)
- фікстури через factory-boy (`tests/factories.py`), Stripe і email замокані
- coverage 95%

```bash
pip install -r requirements-dev.txt
pytest                      # всі тести
pytest -m integration       # тільки integration
pytest --cov --cov-report=html
```

Оновити переклади (потрібен gettext):

```bash
python manage.py makemessages -l uk -l en --ignore=.venv
python manage.py compilemessages --ignore=.venv
```

## ДЗ 25. Code review і рефакторинг

- review трьох views: `BookListView`, `order_create`, `stripe_webhook`
- знайдені і виправлені проблеми: 500 при `?min_price=abc`, помилка пошти ламала оформлення
  замовлення, повторний webhook міг змінити статус `shipped` на `paid`
  (тести в `tests/test_review_fixes.py`)
- додаткові тести для моделей Category, Book, Order - `tests/test_models_extra.py`
- docstrings для всіх views

## ДЗ 28. E-commerce REST API на Django REST Framework

- app `api`: ViewSets з `DefaultRouter` для Books, Categories, Orders, Cart, все під `/api/v1/`
- nested serializers: книга з категорією, категорія з книгами, замовлення з позиціями
- кошик для API зберігається в базі (модель `cart.CartItem`), бо в API немає сесії;
  `POST /api/v1/cart/checkout/` створює замовлення з кошика
- пагінація 20 на сторінку, фільтри django-filter (`category`, `author`, `min_price`, `max_price`,
  `in_stock`, для замовлень `status` і дати), пошук і сортування
- throttling: анонім 100 запитів/год, користувач 1000/год
- JWT (simplejwt): `/api/v1/token/`, `/api/v1/token/refresh/`, `/api/v1/token/verify/`
- permissions: `IsAuthenticated`, `IsAdminUser`, свої `IsAdminOrReadOnly` і `IsOwnerOrReadOnly`
  (`api/permissions.py`)
- документація Swagger на `/api/docs/` (drf-spectacular), ReDoc на `/api/redoc/`
- CORS (django-cors-headers), дозволені домени в `CORS_ALLOWED_ORIGINS`
- 40 API тестів з `APIClient` в `tests/test_api.py`

Приклад:

```bash
curl -X POST localhost:8000/api/v1/token/ -d "username=admin&password=..."
curl localhost:8000/api/v1/orders/ -H "Authorization: Bearer <access>"
```

## ДЗ 31. Backend Production Stack: Redis + Celery + Nginx + Gunicorn + Sentry

- **Redis кеш** (`catalog/cache.py`):
  - view cache (`cache_page`) для `/api/search/` (1 хв) і списків книг і категорій в API (5 хв)
  - template fragment cache для карток книг у списку (`{% cache %}`, ключ - книга + мова)
  - low-level cache для сторінки книги (`get_book_cached`)
- **інвалідація кешу через signals** (`catalog/signals.py`): при зміні або видаленні книги
  чиститься її кеш і картка, при зміні категорії - картки всіх її книг
- **Celery** з Redis broker (`config/celery.py`), задачі:
  - `orders.tasks.send_order_email_task` - лист після замовлення (у фоні, 3 повторні спроби)
  - `orders.tasks.generate_sales_report` - CSV звіт продажів у `media/reports/` і лист адмінам
  - `users.tasks.clear_expired_sessions` - чистка прострочених сесій
- **Celery Beat**: звіт щодня о 8:00, чистка сесій щодня о 3:00 (`CELERY_BEAT_SCHEDULE`)
- **NGINX** як reverse proxy (`nginx/nginx.conf`), статику і медіа віддає nginx
- **Gunicorn** замість `runserver`
- **Sentry** (`sentry-sdk`, інтеграції Django і Celery), вмикається змінною `SENTRY_DSN`
- `docker-compose.yml`: `web`, `db`, `redis`, `celery`, `celery-beat`, `nginx`
- без Redis (локально і в тестах) задачі Celery виконуються одразу (`CELERY_TASK_ALWAYS_EAGER`)

```bash
cp .env.example .env
docker compose up -d --build
# сайт через nginx: http://localhost:8000
docker compose logs -f celery
```

## ДЗ 33. CI/CD і Deploy

- **settings розділені** на `config/settings/base.py`, `development.py`, `production.py`
  - `manage.py` і тести беруть development, `wsgi.py` і Docker образ - production
- **production**: `DEBUG=False`, обовʼязковий `SECRET_KEY`, HTTPS redirect, secure cookies, HSTS,
  `X_FRAME_OPTIONS`, nosniff, `CSRF_TRUSTED_ORIGINS`; `python manage.py check --deploy` без попереджень
- **WhiteNoise** віддає статику, коли перед django немає nginx
- **Gunicorn** в Dockerfile, порт береться зі змінної `PORT`
- база з `DATABASE_URL` (dj-database-url), так її дає Render і GitHub Actions
- **health check** `/health/`: перевіряє базу і кеш, повертає 200 або 503
- **GitHub Actions** (`.github/workflows/django.yml`):
  1. lint - `flake8` і `black --check`
  2. test - pytest з coverage (мінімум 80%) на Postgres і Redis, перевірка міграцій
  3. docker - збірка образу, push в Docker Hub після merge в main
  4. deploy - виклик Render deploy hook
- **render.yaml** - Blueprint для Render: web (docker), Postgres, Redis (Key Value)

Секрети в GitHub (Settings -> Secrets and variables -> Actions):
`DOCKERHUB_USERNAME`, `DOCKERHUB_TOKEN`, `RENDER_DEPLOY_HOOK_URL`.

Перевірка стилю локально:

```bash
pip install -r requirements-dev.txt
flake8 .
black --check .
```


## Запуск

```bash
python -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
python manage.py migrate
python manage.py fill_books      # тестові книги
python manage.py create_groups   # групи і права
python manage.py show_queries    # результат ORM запитів
python manage.py createsuperuser
python manage.py runserver
```
