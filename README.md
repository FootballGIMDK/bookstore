# Bookstore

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
