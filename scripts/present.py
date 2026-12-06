"""Presentation mode: one command (or double-click "Start MBA360.command") sets up the live demo.

  1. starts PostgreSQL and resets the demo data (fresh numbers every time)
  2. builds the React app and serves website + API together on http://127.0.0.1:8800
  3. opens the live Excel workbook in Microsoft Excel
  4. opens the website in Google Chrome
  5. places Chrome on the left and Excel on the right, so the audience sees every save land in Excel

By default the site is shared on your Wi-Fi/LAN so the audience can join from their phones or laptops
(a QR code is shown in the app and in this window).

Press Ctrl+C (or close the Terminal window) to stop the website. Options:
  --keep-data   don't reset the demo data
  --no-tile     don't rearrange the windows
  --local-only  don't share on the network (only this Mac can open it)
"""
import json
import os
import socket
import signal
import subprocess
import sys
import time
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
BACKEND, FRONTEND = ROOT / "backend", ROOT / "frontend"
PY = str(ROOT / ".venv" / "bin" / "python")
NODE_BIN = Path.home() / ".local" / "node" / "bin"
PORT = int(os.environ.get("MBA360_PRESENT_PORT", "8800"))
URL = f"http://127.0.0.1:{PORT}"
WORKBOOK = ROOT / "exports" / "MBA360_Live_Data.xlsx"
env = dict(os.environ, PATH=os.pathsep.join([str(NODE_BIN), str(Path(PY).parent), os.environ.get("PATH", "")]))


def lan_ip():
    """This Mac's address on the local network (Wi-Fi first)."""
    for iface in ("en0", "en1", "en2"):
        ip = subprocess.run(["ipconfig", "getifaddr", iface], capture_output=True, text=True).stdout.strip()
        if ip:
            return ip
    try:
        with socket.socket(socket.AF_INET, socket.SOCK_DGRAM) as s:
            s.connect(("10.255.255.255", 1))
            return s.getsockname()[0]
    except OSError:
        return None


def terminal_qr(url):
    try:
        import qrcode
        qr = qrcode.QRCode(border=1)
        qr.add_data(url)
        qr.print_ascii(invert=True)
    except Exception:
        pass


def step(msg):
    print(f"\033[1;33m▸\033[0m {msg}", flush=True)


def osascript(script):
    return subprocess.run(["osascript", "-e", script], capture_output=True, text=True)


def tile_windows():
    """Chrome on the left ~58%, Excel on the right."""
    bounds = osascript('tell application "Finder" to get bounds of window of desktop').stdout.strip()
    try:
        _, _, w, h = (int(x) for x in bounds.split(", "))
    except ValueError:
        return
    split, top = int(w * 0.58), 25
    osascript(f'tell application "Google Chrome" to set bounds of front window to {{0, {top}, {split}, {h}}}')
    osascript(f'tell application "Microsoft Excel" to set bounds of window "{WORKBOOK.name}" to {{{split}, {top}, {w}, {h}}}')
    osascript('tell application "Google Chrome" to activate')


def wait_for_api(timeout=60):
    end = time.time() + timeout
    while time.time() < end:
        try:
            with urllib.request.urlopen(URL + "/api/health", timeout=2) as r:
                return json.loads(r.read())
        except Exception:
            time.sleep(0.5)
    return None


def main():
    keep, tile = "--keep-data" in sys.argv, "--no-tile" not in sys.argv
    ip = None if "--local-only" in sys.argv else lan_ip()
    public = f"http://{ip}:{PORT}" if ip else None
    print("\n\033[1mMBA360° — presentation mode\033[0m\n")

    step("Starting PostgreSQL")
    subprocess.run(["/bin/bash", str(ROOT / "scripts" / "db.sh"), "init"], check=True, env=env, stdout=subprocess.DEVNULL)
    subprocess.run([str(ROOT / ".venv" / "bin" / "alembic"), "upgrade", "head"], cwd=BACKEND, check=True, env=env,
                   stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)

    step("Building the website")
    subprocess.run([str(NODE_BIN / "npm") if (NODE_BIN / "npm").exists() else "npm", "run", "build", "--silent"], cwd=FRONTEND, check=True, env=env)

    if not keep:
        step("Loading fresh demo data")
        subprocess.run([PY, "seed.py"], cwd=BACKEND, check=True, env=env, stdout=subprocess.DEVNULL)

    step(f"Starting the server on {public or URL}")
    server_env = dict(env, MBA360_PUBLIC_URL=public or "")
    server = subprocess.Popen([PY, "-m", "uvicorn", "app.main:app", "--host", "0.0.0.0" if public else "127.0.0.1",
                               "--port", str(PORT), "--log-level", "warning"], cwd=BACKEND, env=server_env)

    def stop(*_):
        print("\nStopping the website…")
        server.terminate()
        sys.exit(0)

    signal.signal(signal.SIGINT, stop)
    signal.signal(signal.SIGTERM, stop)

    health = wait_for_api()
    if not health:
        print("The server didn't start - see the messages above.")
        stop()

    step("Opening the live workbook in Excel")
    subprocess.run(["open", "-a", "Microsoft Excel", str(WORKBOOK)])
    time.sleep(3)
    step("Opening the website in Chrome")
    osascript(f'tell application "Google Chrome" to make new window\ntell application "Google Chrome" to set URL of active tab of front window to "{URL}"')
    time.sleep(2)
    if tile:
        step("Placing Chrome and Excel side by side")
        tile_windows()

    print(f"""
\033[1;32m✓ Ready to present\033[0m   ({health['database']})

  Website     {URL}          (click "Demo student")
  API docs    {URL}/docs
  Excel       {WORKBOOK}
  Audience    {public or "not shared (--local-only)"}

  Every save on the website appears in Excel within about a second -
  Excel jumps to the sheet that changed and highlights the new row.

  Press Ctrl+C here when you're done.
""", flush=True)
    if public:
        print("  Audience: scan to join (same Wi-Fi), or click 'Invite audience' in the app\n", flush=True)
        terminal_qr(public)
    server.wait()


if __name__ == "__main__":
    main()
