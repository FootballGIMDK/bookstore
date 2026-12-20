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

## Запуск

```bash
python -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
python manage.py migrate
python manage.py fill_books      # тестові книги
python manage.py show_queries    # результат ORM запитів
python manage.py createsuperuser
python manage.py runserver
```
