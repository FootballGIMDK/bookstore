from decimal import Decimal

from django.core.management.base import BaseCommand

from catalog.models import Book, Category

CATEGORIES = {
    "fiction": "Fiction",
    "programming": "Programming",
    "history": "History",
    "kids": "Kids",
}

BOOKS = [
    ("Кобзар", "Тарас Шевченко", "250.00", 12, "fiction"),
    ("Тіні забутих предків", "Михайло Коцюбинський", "180.00", 7, "fiction"),
    ("Intermezzo", "Михайло Коцюбинський", "120.00", 0, "fiction"),
    ("Лісова пісня", "Леся Українка", "200.00", 5, "fiction"),
    ("1984", "George Orwell", "320.00", 9, "fiction"),
    ("Python Crash Course", "Eric Matthes", "950.00", 4, "programming"),
    ("Fluent Python", "Luciano Ramalho", "1450.00", 2, "programming"),
    ("Two Scoops of Django", "Daniel Feldroy", "1200.00", 3, "programming"),
    ("Clean Code", "Robert Martin", "890.00", 0, "programming"),
    ("Брама Європи", "Сергій Плохій", "420.00", 6, "history"),
    ("Sapiens", "Yuval Noah Harari", "510.00", 8, "history"),
    ("Гаррі Поттер і філософський камінь", "J. K. Rowling", "390.00", 15, "kids"),
    ("Маленький принц", "Антуан де Сент-Екзюпері", "160.00", 10, "kids"),
]


class Command(BaseCommand):
    help = "Fill database with test categories and books"

    def handle(self, *args, **options):
        categories = {}
        for slug, name in CATEGORIES.items():
            category, _ = Category.objects.get_or_create(slug=slug, defaults={"name": name})
            categories[slug] = category

        created = 0
        for title, author, price, stock, slug in BOOKS:
            _, is_new = Book.objects.get_or_create(
                title=title,
                author=author,
                defaults={
                    "price": Decimal(price),
                    "stock": stock,
                    "category": categories[slug],
                    "description": f"{title} - книга автора {author}.",
                },
            )
            if is_new:
                created += 1

        self.stdout.write(self.style.SUCCESS(f"Done, created {created} books"))
