![CI](https://github.com/FootballGIMDK/bookstore/actions/workflows/django.yml/badge.svg)

# Bookstore

Інтернет магазин книг на Django

Сайт: https://bookstore-0u2d.onrender.com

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

Сайт на http://localhost:8000 (через nginx), в compose ще postgres, redis, celery і celery-beat

Для оплати потрібні тестові ключі Stripe в `.env`

## Тести

```bash
pip install -r requirements-dev.txt
pytest --cov
```

## API

Документація: http://localhost:8000/api/docs/
