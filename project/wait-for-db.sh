#!/bin/sh
# wait-for-db.sh

set -e

host="$1"
shift
cmd="$@"

# Загружаем переменные из .env файла
if [ -f .env.dev ]; then
    export $(grep -v '^#' .env.dev | xargs)
fi

# Ждем немного перед началом проверок
sleep 5

until PGPASSWORD=$POSTGRES_PASSWORD psql -h "$host" -U "$POSTGRES_USER" -d "$POSTGRES_DB" -c '\q'; do
  >&2 echo "Postgres is unavailable - sleeping"
  sleep 2
done

>&2 echo "Postgres is up - executing command"
exec $cmd