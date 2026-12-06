# Hosting MBA360°

There are three ways to run MBA360. Pick one:

| | Option | Best for | Cost | Time |
|---|---|---|---|---|
| **A** | [Render (cloud)](#option-a--put-it-on-the-internet-render) | A public link anyone can open, from anywhere | Free tier | ~10 min |
| **B** | [Docker on your own computer](#option-b--run-it-on-your-own-computer-docker) | Running on your laptop or a server, and sharing on your Wi-Fi | Free | ~10 min |
| **C** | [Mac presentation mode](#option-c--mac-presentation-mode-live-excel) | Live demos where Excel updates on screen as people type | Free | see README |

The app is a single service, a FastAPI back end that also serves the React website, plus a PostgreSQL database.

---

## First: get access to the code

The GitHub repository is **private**, so the owner must do one of these:
- invite you: **Settings → Collaborators → Add people** (enter your GitHub username), or
- make it public: **Settings → General → Danger Zone → Change visibility**.

---

## Option A — Put it on the internet (Render)

[Render](https://render.com) builds the app from GitHub and gives it an `https://` link. Everything it needs is described in `render.yaml`.

1. Sign up at **render.com** using **Sign in with GitHub**.
2. Click **New +** → **Blueprint**.
3. Connect your GitHub account if asked, then choose the **mba360** repository.
   - If you're a collaborator on someone else's private repo, it's easier to **fork** it first (the Fork button on GitHub) and pick your fork.
4. Render reads `render.yaml` and shows **mba360-db** (database) and **mba360** (web service). Click **Apply**.
5. Wait about 5–10 minutes for the first build. When the service shows **Live**, open its link, e.g. `https://mba360-xxxx.onrender.com`.
6. Click **Demo student** to try it, or **Register** to create a real account.

**Good to know**
- **Free plan limits:** the free web service **sleeps after about 15 minutes** with no visitors, so the next visit takes about a minute to wake it. Free databases are also time-limited. Check Render's current free-tier limits, and upgrade the plan for anything long-term.
- **Updates deploy automatically:** every push to `main` on GitHub redeploys the app.
- **Settings:** change environment variables under the service's **Environment** tab, listed in the table below.

Other platforms that run a Dockerfile plus PostgreSQL, such as Railway or Fly.io, work the same way. Give the app a `DATABASE_URL`, and it accepts the `postgres://…` form those platforms provide.

---

## Option B — Run it on your own computer (Docker)

Works on Windows, Mac and Linux.

1. Install **Docker Desktop** from docker.com and start it.
2. Get the code:
   ```bash
   git clone https://github.com/<owner>/mba360.git
   cd mba360
   ```
3. Optional but recommended: create a file called `.env` in that folder:
   ```
   DB_PASSWORD=pick-a-database-password
   JWT_SECRET=paste-a-long-random-string-here
   ```
   If you skip `JWT_SECRET`, logins still work but everyone is signed out whenever the app restarts.
4. Start it:
   ```bash
   docker compose up -d
   ```
   The first run builds the app and takes a few minutes.
5. Open **http://localhost:8000** and click **Demo student**.

**Let others on the same Wi-Fi use it**
- Find your computer's local IP address:
  - Mac: `ipconfig getifaddr en0`
  - Windows: `ipconfig`, then look for "IPv4 Address".
- Others open `http://<that-ip>:8000`.
- To show the **📱 Invite audience** QR code, add `PUBLIC_URL=http://<that-ip>:8000` to `.env` and run `docker compose up -d` again.
- If others can't connect, allow port 8000 through your firewall. Some university Wi-Fi networks block devices from reaching each other; a phone hotspot avoids that.

**Day-to-day commands**
```bash
docker compose logs -f app           # watch the server
docker compose down                  # stop (your data is kept)
git pull && docker compose up -d --build   # update to the latest code
docker compose down -v               # stop AND delete all data (fresh start)
```

The Excel workbook the app keeps up to date is stored in the `exports` volume. Students can download their own data with **Download Excel** on the Reports page.

---

## Option C — Mac presentation mode (live Excel)

This needs a Mac with **Microsoft Excel**. While the workbook is open in Excel, every save on the website appears there within about a second, highlighted. See **README.md → Live presentation** for details. Briefly: set up per **README → Set up on a new computer**, then run `.venv/bin/python scripts/present.py`.

The live-Excel feature can't work on cloud or Docker hosting, because there is no Excel on a server. In those options the app keeps the `.xlsx` file updated instead.

---

## Settings (environment variables)

| Variable | Default | What it does |
|---|---|---|
| `DATABASE_URL` | set by Render / docker-compose | PostgreSQL connection |
| `JWT_SECRET` | random each start | Signs login sessions. **Set it** so logins survive restarts. |
| `SEED_DEMO` | `1` | Loads the demo student and mentor into an empty database |
| `DEMO_LOGIN` | `1` (Docker/Render) | Shows the one-click Demo buttons on the login page |
| `PUBLIC_URL` / `MBA360_PUBLIC_URL` | empty | Address used for the "Invite audience" QR code |
| `PORT` | `8000` | Port the server listens on (Render sets this itself) |

## Before real students use it

The demo accounts have public passwords (`demo1234` / `mentor1234`). For real use:
- set `DEMO_LOGIN=0` and `SEED_DEMO=0` before the first start, or delete the demo accounts,
- set a strong `DB_PASSWORD` and `JWT_SECRET`,
- use HTTPS. Render provides it automatically; for your own server, put it behind a reverse proxy such as Caddy or nginx.

## Troubleshooting

- **The page says it can't reach the API:** the back end isn't running. Check `docker compose logs app`, or the Render **Logs** tab.
- **"Database not reachable":** the database isn't up yet, or `DATABASE_URL` is wrong.
- **Is it running?** Open `/api/health`, which should say `{"status":"ok","database":"PostgreSQL …"}`. `/docs` shows the full API.
