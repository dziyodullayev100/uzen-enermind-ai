#!/bin/sh
# =============================================================================
# UZEN EnerMind AI — Backend Entrypoint Script
# Bajarish tartibi:
#   1. DB tayyor bo'lguncha kut
#   2. alembic upgrade head  (APP_ENV=dev → DATABASE_URL env dan oladi)
#   3. seed_data.py          (idempotent — mavjud ma'lumotlarni qayta yaratmaydi)
#   4. uvicorn               (produksiya serveri)
# =============================================================================

set -e

echo "[entrypoint] ============================================"
echo "[entrypoint] UZEN Backend ishga tushirilmoqda..."
echo "[entrypoint] DATABASE_URL: ${DATABASE_URL:-'NOT SET!'}"
echo "[entrypoint] ============================================"

# ── 1. PostgreSQL tayyor bo'lguncha kut ─────────────────────────────────────
echo "[entrypoint] PostgreSQL tayyor bo'lishini kutmoqda..."
RETRIES=30
until python -c "
import psycopg2, os, sys
url = os.environ.get('DATABASE_URL', '')
if not url:
    print('[entrypoint] DATABASE_URL sozlanmagan!')
    sys.exit(1)
try:
    conn = psycopg2.connect(url)
    conn.close()
    sys.exit(0)
except Exception as e:
    sys.exit(1)
" 2>/dev/null; do
  RETRIES=$((RETRIES - 1))
  if [ "$RETRIES" -eq 0 ]; then
    echo "[entrypoint] XATO: PostgreSQL ga 60 soniyada ulanib bo'lmadi!"
    exit 1
  fi
  echo "[entrypoint] PostgreSQL tayyor emas... ($RETRIES urinish qoldi)"
  sleep 2
done
echo "[entrypoint] PostgreSQL ulandi!"

# ── 2. Alembic migratsiyalar ────────────────────────────────────────────────
# APP_ENV=dev rejimida alembic OS environment'dagi DATABASE_URL ni ishlatadi
echo "[entrypoint] Alembic migratsiyalari bajarilmoqda..."
APP_ENV=dev alembic upgrade head
echo "[entrypoint] Alembic migratsiyalari tugadi!"

# ── 3. Seed data (idempotent) ───────────────────────────────────────────────
echo "[entrypoint] Seed data tekshirilmoqda va to'ldirilmoqda..."
python seed_data.py
echo "[entrypoint] Seed data tayyor!"

# ── 4. Uvicorn server ───────────────────────────────────────────────────────
echo "[entrypoint] Uvicorn server ishga tushirilmoqda..."
exec uvicorn app.main:app --host 0.0.0.0 --port 8000
