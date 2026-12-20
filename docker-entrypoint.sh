#!/bin/sh
set -e

echo "Waiting for postgres..."
until python -c "import psycopg, os; psycopg.connect(host=os.environ['POSTGRES_HOST'], dbname=os.environ['POSTGRES_DB'], user=os.environ['POSTGRES_USER'], password=os.environ['POSTGRES_PASSWORD'])" 2>/dev/null; do
    sleep 1
done
echo "Postgres is ready"

python manage.py migrate --noinput
python manage.py create_groups
python manage.py collectstatic --noinput

exec "$@"
