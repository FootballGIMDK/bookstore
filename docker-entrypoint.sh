#!/bin/sh
set -e

# в docker compose чекаємо поки запуститься postgres
if [ -n "$POSTGRES_HOST" ]; then
    echo "Waiting for postgres..."
    until python -c "import psycopg, os; psycopg.connect(host=os.environ['POSTGRES_HOST'], dbname=os.environ['POSTGRES_DB'], user=os.environ['POSTGRES_USER'], password=os.environ['POSTGRES_PASSWORD'])" 2>/dev/null; do
        sleep 1
    done
    echo "Postgres is ready"
fi

# міграції робить тільки web, щоб celery контейнери не запускали їх одночасно
if [ "$RUN_MIGRATIONS" = "1" ]; then
    python manage.py migrate --noinput
    python manage.py create_groups
    python manage.py collectstatic --noinput
fi

# тестові книги для демо (loaddata оновлює ті самі записи, дублів не буде)
if [ "$LOAD_FIXTURES" = "1" ]; then
    python manage.py loaddata fixtures/catalog.json
fi

exec "$@"
