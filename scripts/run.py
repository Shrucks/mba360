"""Start the whole MBA360 stack: PostgreSQL -> migrations -> (seed if empty) -> FastAPI + React.

    .venv/bin/python scripts/run.py          dev:  React http://127.0.0.1:5173, API http://127.0.0.1:8000/docs
    .venv/bin/python scripts/run.py --demo   one port: builds React, serves everything at http://127.0.0.1:8000

Same job as scripts/start.sh, in Python so it also runs where shell scripts can't.
"""
import os
import shutil
import signal
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
BACKEND = ROOT / "backend"
FRONTEND = ROOT / "frontend"
VENV_BIN = Path(sys.executable).parent
NODE_BIN = Path.home() / ".local" / "node" / "bin"
PG_BIN = Path(os.environ.get("PG_BIN", Path.home() / ".local" / "pgsql" / "bin"))
PGDATA = ROOT / ".pgdata"
PGPORT = os.environ.get("PGPORT_MBA360", "5433")

env = dict(os.environ, PATH=os.pathsep.join([str(NODE_BIN), str(PG_BIN), str(VENV_BIN), os.environ.get("PATH", "")]))


def run(cmd, **kw):
    subprocess.run(cmd, check=True, env=env, **kw)


def ensure_database():
    if not PGDATA.exists():
        # First run: create cluster, role, database and .env (shared logic lives in db.sh).
        run(["/bin/bash", str(ROOT / "scripts" / "db.sh"), "init"])
        return
    status = subprocess.run([str(PG_BIN / "pg_ctl"), "-D", str(PGDATA), "status"], env=env, capture_output=True)
    if status.returncode != 0:
        run([str(PG_BIN / "pg_ctl"), "-D", str(PGDATA), "-l", str(ROOT / ".pgdata.log"), "-w", "start",
             "-o", f"-p {PGPORT} -k /tmp -c listen_addresses=127.0.0.1"], stdout=subprocess.DEVNULL)
    print(f"PostgreSQL running on 127.0.0.1:{PGPORT}", flush=True)


def main():
    demo = "--demo" in sys.argv
    ensure_database()
    run([str(VENV_BIN / "alembic"), "upgrade", "head"], cwd=BACKEND)
    count = subprocess.run([sys.executable, "-c", "from app.db import SessionLocal; from app.models import User; "
                            "print(SessionLocal().query(User).count())"], cwd=BACKEND, env=env, capture_output=True, text=True)
    if count.stdout.strip() == "0":
        run([sys.executable, "seed.py"], cwd=BACKEND)

    npm = str(NODE_BIN / "npm") if (NODE_BIN / "npm").exists() else "npm"
    procs = []

    def stop(*_):
        for p in procs:
            if p.poll() is None:
                p.terminate()
        sys.exit(0)

    signal.signal(signal.SIGINT, stop)
    signal.signal(signal.SIGTERM, stop)

    uvicorn = [sys.executable, "-m", "uvicorn", "app.main:app", "--host", "127.0.0.1", "--port", "8000"]
    if demo:
        run([npm, "run", "build", "--silent"], cwd=FRONTEND)
        print("MBA360 running at http://127.0.0.1:8000  (API docs: /docs)", flush=True)
        procs.append(subprocess.Popen(uvicorn, cwd=BACKEND, env=env))
    else:
        shutil.rmtree(FRONTEND / "dist", ignore_errors=True)  # dev: Vite serves the React app
        procs.append(subprocess.Popen(uvicorn + ["--reload"], cwd=BACKEND, env=env))
        procs.append(subprocess.Popen([npm, "run", "dev"], cwd=FRONTEND, env=env))
        print("API docs: http://127.0.0.1:8000/docs\nFrontend: http://127.0.0.1:5173", flush=True)

    while True:
        for p in procs:
            if p.poll() is not None:
                stop()
        try:
            procs[0].wait(timeout=1)
        except subprocess.TimeoutExpired:
            pass


if __name__ == "__main__":
    main()
