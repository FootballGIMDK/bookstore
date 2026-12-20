from django.core.management.base import BaseCommand

from catalog import queries


class Command(BaseCommand):
    help = "Show results of ORM queries from catalog/queries.py"

    def handle(self, *args, **options):
        self.stdout.write("Books cheaper than 300:")
        for book in queries.cheap_books(300):
            self.stdout.write(f"  {book.title} - {book.price}")

        self.stdout.write("\nSearch 'Коцюбинський':")
        for book in queries.search_books("Коцюбинський"):
            self.stdout.write(f"  {book}")

        self.stdout.write("\nNot programming or out of stock:")
        for book in queries.books_not_in_category_or_out_of_stock("programming"):
            self.stdout.write(f"  {book} - stock {book.stock}")

        self.stdout.write("\nCategories stats:")
        for category in queries.categories_with_stats():
            self.stdout.write(
                f"  {category.name}: {category.books_count} books, "
                f"avg price {category.avg_price:.2f}, stock {category.total_stock}"
            )
