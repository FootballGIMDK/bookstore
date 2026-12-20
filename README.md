# Bookstore

Інтернет магазин книг на Django

## Запуск

```bash
python -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
python manage.py migrate
python manage.py fill_books
python manage.py createsuperuser
python manage.py runserver
```

Результат ORM запитів: `python manage.py show_queries`
