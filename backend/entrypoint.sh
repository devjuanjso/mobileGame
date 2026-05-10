#!/bin/sh
set -e

echo "==> [1/4] Gerando migrations…"
python manage.py makemigrations accounts content rooms games --noinput

echo "==> [2/4] Aplicando migrations…"
python manage.py migrate --noinput

echo "==> [3/4] Garantindo superuser…"
python manage.py ensure_superuser

echo "==> [4/4] Populando conteúdo (idempotente)…"
python manage.py seed_content

echo "==> Subindo Daphne em 0.0.0.0:8000"
exec daphne -b 0.0.0.0 -p 8000 quizparty.asgi:application
