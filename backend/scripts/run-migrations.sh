#!/bin/sh
set -eu

if [ "${APP_ENV:-development}" = "production" ] && [ "${ALLOW_PRODUCTION_MIGRATIONS:-false}" != "true" ]; then
  echo "Migrations are disabled automatically in production." >&2
  echo "Review the migration, then set ALLOW_PRODUCTION_MIGRATIONS=true explicitly." >&2
  exit 78
fi

echo "Waiting for PostgreSQL..."
attempt=1
until python -c "import psycopg, os; url=os.environ['DATABASE_URL'].replace('postgresql+psycopg://', 'postgresql://', 1); psycopg.connect(url, connect_timeout=3).close()" 2>/dev/null; do
  if [ "$attempt" -ge 30 ]; then
    echo "PostgreSQL did not become ready after 30 attempts." >&2
    exit 1
  fi
  echo "PostgreSQL is not ready yet (attempt ${attempt}/30)."
  attempt=$((attempt + 1))
  sleep 2
done

echo "Applying migrations..."
exec alembic upgrade head
