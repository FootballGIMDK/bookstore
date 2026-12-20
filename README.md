# Bookstore

Інтернет магазин книг на Django

## Запуск

```bash
python -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
cp .env.example .env
python manage.py migrate
python manage.py fill_books
python manage.py create_groups
python manage.py createsuperuser
python manage.py runserver
```

## Docker

```bash
cp .env.example .env
docker compose up -d --build
```

Сайт на http://localhost:8000

Для оплати потрібні тестові ключі Stripe в `.env`

## Тести

```bash
pip install -r requirements-dev.txt
pytest --cov
```

## AI Usage

Code review зроблено з AI, результат в AI_REVIEW.md, промпти в AI_PROMPTS.md.
Тести в tests/test_ai_models.py згенеровані з AI і перевірені вручну.
