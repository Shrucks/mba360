# MBA360° Pro

A full-stack student development platform: **Learn · Career · Well-being**.
It is the working build of the MBA360° MIS project concept (IIM Raipur).

> **Want to host it?** See **[HOSTING.md](HOSTING.md)**. It covers a one-click cloud deploy (Render), Docker on any computer, and Mac presentation mode.

| Layer | Technology | Where |
|---|---|---|
| Front end | React 19 + React Router 7 + Chart.js, built with Vite 8 | `frontend/` → http://127.0.0.1:5173 |
| Back end | Python FastAPI REST API, JWT auth, Pydantic validation | `backend/app/` → http://127.0.0.1:8000/docs |
| Database | PostgreSQL 18 with SQLAlchemy 2 models and Alembic migrations | `backend/app/models.py`, `backend/migrations/` |
| Reports | ReportLab PDF | `backend/app/pdf.py` |
| Tests | pytest end-to-end API tests | `backend/tests/` |

## Set up on a new computer (macOS)

Requirements: Python 3.12+, Node.js 20+, PostgreSQL 16+ and, for live Excel, Microsoft Excel.
PostgreSQL's `bin` folder is expected at `~/.local/pgsql/bin`; set `PG_BIN` if yours lives elsewhere, such as `/opt/homebrew/bin`.

```bash
git clone <this repo> mba360-pro && cd mba360-pro
python3 -m venv .venv
.venv/bin/pip install -r backend/requirements.txt
(cd frontend && npm install)
scripts/db.sh init            # creates the local database and a .env with random secrets
```

## Start it

```bash
cd mba360-pro
.venv/bin/python scripts/run.py
```

That single command:
1. starts PostgreSQL (port 5433, data in `.pgdata/`), creating the database the first time,
2. runs the database migrations,
3. loads demo data if the database is empty,
4. starts the FastAPI back end on port 8000 and the React front end on port 5173.

Then open **http://127.0.0.1:5173**. Press Ctrl+C to stop the app servers. PostgreSQL keeps running in the background until you stop it with `scripts/db.sh stop`.

**Presenting from one URL:** run `.venv/bin/python scripts/run.py --demo`. It builds React and serves everything from http://127.0.0.1:8000.

Demo logins (the login screen has one-click buttons for these local test accounts):

| Role | Email | Password |
|---|---|---|
| Student | demo@mba360.test | demo1234 |
| Mentor | mentor@mba360.test | mentor1234 |

### Useful commands

```bash
.venv/bin/python backend/seed.py        # reset demo data (run from backend/: ../.venv/bin/python seed.py)
cd backend && ../.venv/bin/pytest -q    # run the 9 API tests (they reseed demo data)
scripts/db.sh status|start|stop|psql    # manage PostgreSQL; psql opens a SQL shell
cd backend && ../.venv/bin/alembic revision --autogenerate -m "change"   # new migration after editing models
```

## Live Excel sync

The back end mirrors the database into **`exports/MBA360_Live_Data.xlsx`**. The file is rewritten automatically after every change: a sign-up, new activity, check-in, plan update or share.

| Sheet | Contents |
|---|---|
| Dashboard | One row per student: readiness %, change, the three statuses, plan progress, strengths, gaps |
| Monthly Trend | Activities, hours and readiness per student per month |
| Activities | Every learning-log entry |
| Well-being | Every check-in. This is admin-only: mentors never see it. |
| Action Plans | Every plan item, with its reason and whether it's done |
| Users / Mentor Sharing | Accounts and consent records |

Notes:
- Excel doesn't reload a file that's already open. Close and reopen the workbook to see new rows.
- In the app, **Download Excel** (Reports page) and **Export to Excel** (Learning log) give a student a workbook of their own data.
- **Sync now** (on the Reports and How it works pages) forces a rewrite.
- The code is in `backend/app/excel.py`; the sync is triggered by the middleware in `backend/app/main.py`.

## What's installed on this Mac

Everything sits in your home folder and needs no admin rights:
- **Node.js 26 LTS** in `~/.local/node`. To use `node` and `npm` in your terminal, add `export PATH="$HOME/.local/node/bin:$PATH"` to `~/.zshrc`.
- **PostgreSQL 18.7** in `~/.local/pgsql`. These are EnterpriseDB's official signed macOS binaries.
- **Python packages** in `mba360-pro/.venv`.

To remove it all, delete those folders.

## Architecture: the MIS cycle (slide 6)

```
React (5173) ──/api──▶ FastAPI (8000) ──SQLAlchemy──▶ PostgreSQL (5433)
```

| MIS stage | Implementation |
|---|---|
| **Input** | Learning log and well-being forms → `POST /api/activities`, `POST /api/checkins` |
| **Processing** | Pydantic validation (`schemas.py`) and database CHECK constraints; rules engine (`rules.py`); status and plan calculations (`services.py`) |
| **Database** | PostgreSQL tables `users`, `activities`, `checkins`, `plan_items`, `shares`, with foreign keys, cascades and indexes |
| **Output** | Dashboard, career roadmap, monthly report, PDF, month-over-month trend |
| **Decision & feedback** | An editable monthly action plan. "Refresh suggestions" re-runs the rules on the latest data. |

The **How it works** page in the app shows these five stages with live numbers from the database.

## The rules (transparent and editable)

All the recommendation logic is in [`backend/app/rules.py`](backend/app/rules.py):
- Each career interest (Finance, Marketing, Operations, Analytics) has a list of priority skills, each with the action suggested when evidence is missing.
- Evidence points per completed activity: course, project or certificate = 2; event or practice = 1. A skill counts as covered at 2 or more points.
- **Learning consistency:** the share of the month's elapsed weeks that had activity.
- **Career preparation:** the share of target skills covered.
- **Well-being:** flags for sleep under 7 hours, stress of 3.5/5 or more, or under 90 minutes of exercise a week.
- **Monthly plan:** the top 4 skill gaps plus up to 2 well-being actions.

## Privacy and safeguards (slide 9)

- Passwords are stored as salted hashes. Sessions use signed JWTs, and every endpoint checks the user's role.
- Students own their data and can edit or delete any entry.
- Mentor access is consent-based: the student shares with a mentor and can revoke it at any time. Mentors never see well-being check-ins or well-being plan items. The tests check this.
- Well-being tracking is labelled as self-reflection, not diagnosis. Recommendations are labelled as guidance.
- PostgreSQL listens only on 127.0.0.1, with a generated password stored in `.env`, which is not committed.

## Live presentation

**Start:** double-click **`Start MBA360.command`** on your Desktop, or run `.venv/bin/python scripts/present.py`. In one step it:
1. starts PostgreSQL and loads fresh demo data,
2. builds the website and serves it on port 8800, shared on your Wi-Fi,
3. opens the live workbook in Excel and the website in Chrome, side by side,
4. prints the audience address and a QR code in the Terminal window.

**Excel updates live:** while the workbook is open in Excel, every save on the website is written straight into it within about a second. You never reopen the file. Excel jumps to the sheet that changed and highlights the new row in amber.

**Let the audience join:**
- Everyone must be on the **same Wi-Fi** as your Mac.
- Click **📱 Invite audience** in the sidebar to show a large QR code. The login screen also shows it.
- Audience members scan it, click **Register** and create their own profile. Their sign-ups and entries appear live in Excel: on the Users sheet, then Activities, then the Dashboard.
- The one-click demo buttons only show on your own Mac, so the audience can't change your demo student.

**Before the day:**
- **Rehearse once on the actual Wi-Fi.** Some university and corporate networks block devices from reaching each other, known as "client isolation". If phones can't open the address, use a phone hotspot and have everyone join it.
- **Expect macOS prompts on the first run** from Terminal. It may ask to access the Desktop folder, to control Excel and to control Chrome. Allow them during rehearsal so they don't pop up on stage.
- **Keep the Mac awake** and plugged in. Press Ctrl+C in the Terminal window to stop.

Options: `--keep-data` keeps the current data instead of resetting it, `--no-tile` leaves your windows where they are, and `--local-only` doesn't share on the network.

## Demo script (~5 minutes)

1. **Demo student** → Overview (slide 5): metric tiles, focus areas, next best actions, and readiness growing 14% → 43% → 57%.
2. **Career roadmap** (slide 7): the Finance example's strengths and gaps.
3. **Live loop:** in the Learning log, add *Financial modelling module* as a Completed course with skill *Financial Modelling*. Then open Reports and click **Refresh suggestions**: readiness rises to 71% and career preparation turns "Good".
4. **Reports → Download PDF** (slide 8).
5. **How it works** (slide 6): every MIS stage with live PostgreSQL numbers.
6. Open **http://127.0.0.1:8000/docs** to show the real REST API, with 22 documented endpoints.
7. **Sign out → Demo mentor** (slide 9): the mentor sees status and career plan only, and well-being stays private.
