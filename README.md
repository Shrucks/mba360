# MBA360°

**Your MBA. Your Growth. Your Future.**

MBA360° is a student development platform that brings learning, career readiness and well-being together in one dashboard. It turns what you log into a monthly action plan. It was built as an MIS project (IIM Raipur).

It's a full website: a React front end, a FastAPI back end and a PostgreSQL database. It also has a live Excel sync and a downloadable PDF report.

---

## Contents

1. [Get it running](#1-get-it-running) — pick one of three ways
2. [How to use it](#2-how-to-use-it) — a step-by-step guide for students, mentors and presenters
3. [Demo accounts](#3-demo-accounts)
4. [Troubleshooting](#4-troubleshooting)
5. [How it works](#5-how-it-works) — architecture, rules, privacy
6. [For developers](#6-for-developers)

---

## 1. Get it running

| Option | You get | Needs | Time |
|---|---|---|---|
| **A. Cloud (Render)** ⭐ easiest | A public `https://` link anyone can open | A free GitHub account | ~10 min |
| **B. Docker** | Runs on your own Windows, Mac or Linux computer and can be shared on your Wi-Fi | Docker Desktop | ~10 min |
| **C. Mac presentation mode** | Live demo: Excel updates on screen as people type | Mac + Microsoft Excel | ~20 min |

### Option A — Cloud hosting on Render (no installs)

1. **Fork this repo.** Click **Fork** at the top right of this page. That gives you your own copy.
2. Go to **[render.com](https://render.com)** and choose **Sign in with GitHub**.
3. Click **New +** → **Blueprint** → select your **mba360** fork → **Connect**.
4. Render shows a database (**mba360-db**) and a website (**mba360**). Click **Apply**.
5. Wait about 5–10 minutes. When the website shows **Live**, click its link, e.g. `https://mba360-xxxx.onrender.com`.
6. On the login page, click **Demo student** to look around, or **Register** to make your own account.

> On the free plan the site **sleeps after ~15 min** with no visitors, so the next visit takes about a minute to wake up. Free databases are time-limited, so check Render's current free-tier rules.
> Every time you push changes to your fork, Render redeploys automatically.

### Option B — Docker on your own computer

1. Install **[Docker Desktop](https://www.docker.com/products/docker-desktop/)** and open it. Wait until it says it's running.
2. Open a terminal (Terminal on Mac, PowerShell on Windows) and run:
   ```bash
   git clone https://github.com/Shrucks/mba360.git
   cd mba360
   docker compose up -d
   ```
   The first run downloads and builds everything, which takes 3–5 minutes.
   *If you don't have `git`, click the green **Code** button on this page → **Download ZIP**, unzip it, open a terminal in that folder and run just `docker compose up -d`.*
3. Open **http://localhost:8000** in your browser and click **Demo student**.

**Share it with people on the same Wi-Fi:**
1. Find your computer's IP address: on Mac run `ipconfig getifaddr en0`; on Windows run `ipconfig` and look for "IPv4 Address".
2. Others open **`http://YOUR-IP:8000`** on their phones or laptops.
3. To show a QR code they can scan, create a file named `.env` in the `mba360` folder containing the line below, then run `docker compose up -d` again:
   ```
   PUBLIC_URL=http://YOUR-IP:8000
   ```

**Everyday commands** (run them inside the `mba360` folder):
```bash
docker compose down                         # stop (your data is kept)
docker compose up -d                        # start again
git pull && docker compose up -d --build    # update to the latest version
docker compose logs -f app                  # see what the server is doing
```

### Option C — Mac presentation mode (live Excel)

This is for presenting. While the Excel workbook is open, every entry saved on the website appears in Excel within about a second, and the new row is highlighted.

**One-time setup.** You need [Python 3.12+](https://www.python.org/downloads/), [Node.js 20+](https://nodejs.org), PostgreSQL and Microsoft Excel. The easiest way to get PostgreSQL is [Homebrew](https://brew.sh): `brew install postgresql@17`.
```bash
git clone https://github.com/Shrucks/mba360.git && cd mba360
python3 -m venv .venv
.venv/bin/pip install -r backend/requirements.txt
(cd frontend && npm install)
PG_BIN=/opt/homebrew/opt/postgresql@17/bin scripts/db.sh init    # creates the database + a .env with random secrets
```

**Start presenting:**
```bash
PG_BIN=/opt/homebrew/opt/postgresql@17/bin .venv/bin/python scripts/present.py
```
This loads fresh demo data, opens the website in Chrome and the workbook in Excel side by side, and prints a QR code your audience can scan. Keep that Terminal window open. Press **Ctrl+C** to stop.

> Tip: copy `scripts/Start MBA360.command` to your Desktop. Double-clicking it starts presentation mode, but first edit the `PROJECT=` line in the copy to the folder's full path.

More hosting detail, settings and security notes are in **[HOSTING.md](HOSTING.md)**.

---

## 2. How to use it

### For students

1. **Create an account.** On the login page click **Register**, choose **Student**, pick a career interest (Finance, Marketing, Operations or Analytics) and add a goal.
2. **Set up your profile.** **Profile & sharing** lets you change your interest, goal and baseline skills at any time. Your recommendations are based on these.
3. **Log what you do.** In the **Learning log**, add each course, project, certificate, event or practice session. Fill in:
   - **Skill:** pick from the list, e.g. *Financial Modelling*. This is what counts toward your career readiness.
   - **Status:** only **Completed** items count as evidence.
4. **Check in on well-being.** On **Well-being**, record sleep, exercise, stress and mood in about 20 seconds. Do it 2–3 times a week. It's for your own reflection and is never shown to mentors.
5. **See where you stand.**
   - **Overview:** this month's numbers, progress by focus area, your next 3 actions, and the growth chart.
   - **Career roadmap:** every skill your career needs, your level in each, the gaps, and what to do about each gap.
6. **Follow your monthly plan.** **Reports** shows this month's action plan.
   - Tick items off as you do them. ✎ edits an item, ✕ removes it, and you can add your own.
   - After logging new work, click **↻ Refresh suggestions**. The plan updates from your latest data.
7. **Download your report.** On **Reports**:
   - **Download PDF** gives a one-page monthly development report.
   - **Download Excel** gives all your data as a spreadsheet.
8. **Share with a mentor (optional).** In **Profile & sharing**, enter your mentor's email. They'll see your status, skill gaps and career plan, but never your well-being entries. Click **Revoke** to stop sharing at any time.
9. **Look back.** Use the **month picker** at the top right of most pages to see earlier months.

**How readiness is scored:** a completed course, project or certificate = 2 points toward its skill; an event or practice session = 1 point. A skill is "covered" at 2 points. Career readiness is the share of your target skills that are covered.

### For mentors

1. **Register** and choose **Mentor / faculty**.
2. Ask your students to share with your email address. They do it from their **Profile & sharing** page.
3. **My students** lists everyone who shared with you, with their status and readiness. Click **View** for a student's summary and career plan.

### For presenters (showing it to a class)

1. Start the app, either with **Option C** for live Excel or **Option B** with `PUBLIC_URL` set.
2. Click **📱 Invite audience** in the sidebar to show a large QR code on screen.
3. The audience scans it on the same Wi-Fi, taps **Register** and starts logging. With Option C, their entries appear in Excel as they save them.
4. The **How it works** page shows the MIS cycle (input → processing → database → output → decision) with live numbers, which is useful for explaining the system.
5. **`/docs`** (e.g. `http://localhost:8000/docs`) shows the full REST API, with 22 documented endpoints.

**A 5-minute demo script:**
1. Sign in as **Demo student**. The Overview shows readiness growing from 14% to 43% to 57% over three months.
2. **Career roadmap:** the Finance student's strengths and gaps.
3. **Learning log:** add *"Financial modelling module"* with type *Course*, skill *Financial Modelling* and status *Completed*. Then go to **Reports** → **↻ Refresh suggestions**. Readiness jumps to 71%.
4. **Reports** → **Download PDF**.
5. **How it works:** the live MIS cycle.
6. **Sign out** → **Demo mentor**. Mentors see career progress but not well-being.

---

## 3. Demo accounts

New installations come with sample data: a Finance student with three months of history, plus a mentor.

| Role | Email | Password |
|---|---|---|
| Student | `demo@mba360.test` | `demo1234` |
| Mentor | `mentor@mba360.test` | `mentor1234` |

The login page has one-click **Demo student** and **Demo mentor** buttons. These passwords are public, so before real students use a hosted copy, see "Before real students use it" in [HOSTING.md](HOSTING.md).

---

## 4. Troubleshooting

| Problem | Fix |
|---|---|
| Page says *"Can't reach the server"* | The back end isn't running. Docker: run `docker compose ps` and `docker compose logs app`. Render: check the **Logs** tab. |
| Render site takes ages to load | Free sites sleep when idle, so the first visit wakes it (~1 min). |
| Friends on Wi-Fi can't open the link | Make sure you're on the **same** network, and allow port 8000 through your firewall. University Wi-Fi often blocks this, so use a phone hotspot. |
| Logged out after a restart | Set `JWT_SECRET` to a long random value in `.env` (Docker) or in Render's environment settings. |
| Excel doesn't update live | Live updates need **Mac + Excel** with the workbook open (Option C). On the first run, allow the macOS prompt to control Excel. Elsewhere the `.xlsx` file is still updated; reopen it to see changes. |
| Want to start fresh | Docker: `docker compose down -v` then `docker compose up -d`. Mac: `cd backend && ../.venv/bin/python seed.py`. |
| Is it healthy? | Open `/api/health`. It should show `{"status":"ok","database":"PostgreSQL …"}`. |

---

## 5. How it works

```
Browser (React) ──/api──▶ FastAPI back end ──SQLAlchemy──▶ PostgreSQL
                                   └──────▶ Excel workbook (live on Mac, file elsewhere) + PDF reports
```

| MIS stage | In MBA360° |
|---|---|
| **Input** | Learning log and well-being check-ins |
| **Processing** | Validation (Pydantic + database constraints), the rules engine and status calculations |
| **Database** | PostgreSQL: `users`, `activities`, `checkins`, `plan_items`, `shares` |
| **Output** | Dashboard, career roadmap, monthly report, PDF, Excel, month-over-month trend |
| **Decision & feedback** | An editable monthly action plan that refreshes as new data comes in |

**Transparent rules.** All recommendation logic is in [`backend/app/rules.py`](backend/app/rules.py), with no black box:
- Each career interest lists its priority skills and the action to suggest when evidence is missing.
- **Learning consistency** = the share of the month's weeks that had activity.
- **Career preparation** = the share of target skills covered.
- **Well-being** flags sleep under 7 h, stress ≥ 3.5/5, or under 90 min of exercise a week.
- The **monthly plan** = the top 4 skill gaps plus up to 2 well-being actions.

**Live Excel workbook** (`exports/MBA360_Live_Data.xlsx`) has 7 sheets: Dashboard, Monthly Trend, Activities, Well-being, Action Plans, Users and Mentor Sharing. It's updated after every change.

**Privacy.**
- Passwords are stored as salted hashes, and logins use signed tokens.
- Every API call checks the user's role.
- Students can edit or delete anything they've entered.
- Mentor access requires the student's consent and can be revoked.
- Well-being data is never shown to mentors, and it's labelled "not a medical diagnosis".

---

## 6. For developers

| Layer | Tech | Folder |
|---|---|---|
| Front end | React 19, React Router 7, Chart.js, Vite 8 | `frontend/` |
| Back end | FastAPI, SQLAlchemy 2, Alembic, Pydantic, JWT | `backend/app/` |
| Database | PostgreSQL 16+ | `backend/migrations/` |
| Reports | ReportLab (PDF), openpyxl and xlwings (Excel) | `backend/app/pdf.py`, `backend/app/excel.py` |
| Tests | pytest, end-to-end against PostgreSQL | `backend/tests/` |
| Hosting | Dockerfile, docker-compose, Render blueprint | repo root, `docker/` |

**Development mode** (Mac or Linux, after the Option C setup): `.venv/bin/python scripts/run.py` gives React with hot reload at `:5173` and the API at `:8000/docs`.

```bash
cd backend && ../.venv/bin/pytest -q                                       # run the tests
cd backend && ../.venv/bin/python seed.py                                  # reset demo data
cd backend && ../.venv/bin/alembic revision --autogenerate -m "change"     # new DB migration
scripts/db.sh status | start | stop | psql                                 # manage the local database
```
