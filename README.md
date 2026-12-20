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

## ДЗ 25. Practical AI for Python Developers

- code review 3 views з AI: `BookListView`, `order_create`, `stripe_webhook` -
  оригінальний код, рекомендації і фінальний код в [AI_REVIEW.md](AI_REVIEW.md)
- знайдені і виправлені проблеми: 500 при `?min_price=abc`, помилка пошти ламала оформлення
  замовлення, повторний webhook міг змінити статус `shipped` на `paid`
  (тести в `tests/test_review_fixes.py`)
- тести для моделей Category, Book, Order згенеровані з AI - `tests/test_ai_models.py`,
  coverage цих моделей 95% (звіт у [coverage_report.txt](coverage_report.txt))
- docstrings для всіх views

## AI Usage

AI (Claude) використовував для:

- **code review** - знайти баги і edge cases у складних views. Кожну рекомендацію перевіряв:
  баги спочатку відтворював, потім виправляв і писав тест. Частину порад не застосував
  (пояснення в AI_REVIEW.md)
- **генерації тестів** для моделей - AI написав тести на основі моделей і фабрик, я їх
  перечитав, запустив і перевірив, що вони перевіряють реальну поведінку моделей
  (`on_delete`, сортування, статуси). У кожному такому тесті є коментар
  `Generated with AI, reviewed and modified`
- **документації** - docstrings для views і цей розділ README

Всі промпти в [AI_PROMPTS.md](AI_PROMPTS.md).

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
