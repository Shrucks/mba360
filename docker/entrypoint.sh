#!/bin/sh
# Container start: wait for the database, apply migrations, load demo data on first run, start the server.
set -e
cd /app/backend

echo "Waiting for the database..."
python - <<'PY'
import time, sqlalchemy
from app.config import DATABASE_URL
for i in range(60):
    try:
        sqlalchemy.create_engine(DATABASE_URL).connect().close()
        break
    except Exception as e:
        if i == 59:
            raise SystemExit(f"Database not reachable: {e}")
        time.sleep(2)
PY

alembic upgrade head

if [ "${SEED_DEMO:-1}" = "1" ]; then
  USERS=$(python -c "from app.db import SessionLocal; from app.models import User; print(SessionLocal().query(User).count())")
  if [ "$USERS" = "0" ]; then
    echo "Empty database - loading demo data"
    python seed.py
  fi
fi

echo "MBA360 starting on port ${PORT:-8000}"
exec uvicorn app.main:app --host 0.0.0.0 --port "${PORT:-8000}" --proxy-headers --forwarded-allow-ips="*"
