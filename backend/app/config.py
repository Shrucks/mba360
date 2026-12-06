"""Settings, read from environment variables (see ../.env.example)."""
import os
import re
import secrets
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]


def _load_env_file():
    env = ROOT / ".env"
    if env.exists():
        for line in env.read_text().splitlines():
            line = line.strip()
            if line and not line.startswith("#") and "=" in line:
                k, v = line.split("=", 1)
                os.environ.setdefault(k.strip(), v.strip())


_load_env_file()

DATABASE_URL = os.environ.get("DATABASE_URL", "postgresql+psycopg://mba360:mba360@127.0.0.1:5433/mba360")
# Hosting platforms hand out postgres://... or postgresql://... - point SQLAlchemy at the psycopg 3 driver.
DATABASE_URL = re.sub(r"^postgres(ql)?://", "postgresql+psycopg://", DATABASE_URL)
JWT_SECRET = os.environ.get("JWT_SECRET") or secrets.token_hex(32)
JWT_DAYS = int(os.environ.get("JWT_DAYS", "7"))
CORS_ORIGINS = [o.strip() for o in os.environ.get("CORS_ORIGINS", "http://localhost:5173,http://127.0.0.1:5173").split(",") if o.strip()]
FRONTEND_DIST = ROOT / "frontend" / "dist"
# Set by scripts/present.py when the site is shared on the local network (e.g. http://172.16.0.5:8800)
PUBLIC_URL = os.environ.get("MBA360_PUBLIC_URL") or None
# Show the one-click "Demo student / Demo mentor" buttons to every visitor (they always show on localhost)
DEMO_LOGIN = os.environ.get("DEMO_LOGIN", "0") == "1"
