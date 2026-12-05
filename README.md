# CyclePrep: Period Prep Tracker

CyclePrep is a period tracking web app for women who want a simple heads-up before
their period arrives, instead of a full medical tracking tool. It is built for
preparation: restocking supplies, preparing pain relief, and planning around exams
and other activities.

Members can say whether their cycle is **regular** or **irregular**:

- **Regular:** CyclePrep estimates the next start date and shows a heads-up
  3 days before the expected window.
- **Irregular:** CyclePrep shows the days (and months) since the last period and
  the likely current phase (menstrual, follicular, ovulation, or luteal).

## Live system

- **Deployment link:** cycleprep-sinay.vercel.app
- **GitHub repository:** https://github.com/kamisamdiv/CyclePrep-Sinay-Lady-G01

> Hosted on Vercel's free plan. The first load after a break can take a few
> seconds while the server starts.

### Test accounts (test passwords only)

| Role | Username | Password | What to try |
|---|---|---|---|
| Admin | `testadmin` | `CyclePrep2026!` | Admin dashboard, all cycle logs (read-only) |
| Member (regular cycle) | `testmember` | `CyclePrep2026!` | Next-period prediction and heads-up, cycle log CRUD |
| Member (irregular cycle) | `testirregular` | `CyclePrep2026!` | Days since last period and likely phase |

## Increments

| Increment | Contents |
|---|---|
| Project Development 1 | Account feature: registration, login/logout, role-based dashboards, profile |
| Project Development 2 | Core feature: cycle logging and prediction (vertical slice) |
| Project Development 3 | Hardening: validation, access control, data integrity, email reminders (ISS-01), automated tests |
| Project Development 4 | Deployment on Vercel with Supabase, production settings, Final SRS |

## Technology stack

- **Language:** Python
- **Framework:** Django (full stack, using Django templates for the frontend)
- **Database:** Supabase (PostgreSQL)

## Account features

| Feature | What it does |
|---|---|
| Registration | Sign-up form with required fields, email format check, unique username and email, and password confirmation. Passwords are hashed by Django's built-in authentication. |
| Login / Logout | Log in with username and password. Invalid credentials show an error. Logging out ends the session. |
| Protected pages | Dashboards and profile pages require login. Logged-out users are sent to the login page. |
| Role-based dashboards | Each user is sent to the dashboard for their role after logging in. A user cannot open the other role's dashboard by typing its URL. |
| User profile | Users can view and update their own name, email, contact number, cycle type, and profile photo. Users can only see and edit their own profile. |

## Core feature: Cycle Logging and Prediction

| Part | What it does |
|---|---|
| Log a period (Create) | Members log a start date (defaults to today), an optional end date, symptoms, and notes. |
| My cycle logs (Read) | Members see their own logs with period length and cycle length. |
| Edit a log (Update) | Members correct dates or add the end date when the period ends. |
| Delete a log (Delete) | Members delete one of their own logs after a confirmation page. |
| Predictions | Regular: next start date and window, with a 3-day reminder on the dashboard. Irregular: days since last period and likely phase. |
| Admin view | Admins see read-only cycle logs for all members and cycle statistics on their dashboard. |

**Validation and business rules**

- The start date is required, and dates cannot be in the future.
- The end date cannot be before the start date.
- A period cannot be longer than 15 days.
- A log cannot overlap another log of the same member.
- Only one ongoing period (no end date) is allowed at a time.
- Members can only open, edit, or delete their own logs (other users' logs return 404).

**Prediction rules**

- With 1 logged period, the next period is expected 22 to 28 days after the last start.
- With 2 or more, CyclePrep uses the average of the last 6 cycle lengths (15 to 60 day
  gaps only), with a window of 2 days on either side.
- Phases use the average cycle length (or 28 days): ovulation is about 14 days before
  the next period.

**Data model**

| Model | Key fields | Relationships |
|---|---|---|
| Profile | role, cycle_type, contact_number, profile_photo | OneToOne → User |
| CycleLog | start_date, end_date, notes, created_at | ForeignKey → User, ManyToMany → Symptom |
| Symptom | name | ManyToMany ← CycleLog |

## User roles

| Role | How the account is created | Dashboard |
|---|---|---|
| **Member** | Through the registration form | Next-period prediction or phase, reminders, logging, recent logs |
| **Admin** | With `python manage.py createsuperuser` | User and cycle statistics, list of accounts, read-only cycle logs |

## Setup

1. Clone the repository and open the project folder.

2. Create and activate a virtual environment, then install the requirements.

   ```bash
   python -m venv venv
   venv\Scripts\activate          # Windows
   # source venv/bin/activate     # macOS / Linux
   python -m pip install -r requirements.txt
   ```

3. Copy `.env.example` to `.env` and fill in your own values. `DATABASE_URL` is the
   Supabase connection string (**Connect > Session pooler**). Leave it empty to use SQLite.

   ```
   SECRET_KEY=your-secret-key
   DEBUG=True
   ALLOWED_HOSTS=127.0.0.1,localhost
   DATABASE_URL=postgresql://user:password@host:5432/postgres
   ```

   Generate a secret key with:

   ```bash
   python -c "from django.core.management.utils import get_random_secret_key; print(get_random_secret_key())"
   ```

4. Create the database tables, make an Admin account, and start the server.

   ```bash
   python manage.py migrate
   python manage.py createsuperuser
   python manage.py runserver
   ```

   `migrate` also adds the default symptom choices (Cramps, Headache, and others).

5. Open http://127.0.0.1:8000/ in a browser.

6. Optional: run the prediction tests (they do not need the database).

   ```bash
   python manage.py test cycles
   ```

## Deployment (Vercel + Supabase)

The app runs on [Vercel](https://vercel.com) (free Hobby plan) as a Python
serverless function, with WhiteNoise for static files and the same Supabase
PostgreSQL database.

**Production settings in the code**

- `DEBUG` defaults to `False`; `SECRET_KEY` and `DATABASE_URL` come from
  environment variables only.
- `ALLOWED_HOSTS` and `CSRF_TRUSTED_ORIGINS` read from environment variables, and
  Vercel's own domains (`VERCEL_URL`, `VERCEL_PROJECT_PRODUCTION_URL`) are added
  automatically.
- `vercel.json` sends every request to `cycleprep/wsgi.py`, which Vercel runs with
  its production Python runtime (no `runserver`).
- WhiteNoise serves the CSS and the Django admin styles.
- `SECURE_PROXY_SSL_HEADER` lets Django know requests came in over HTTPS through
  Vercel's proxy; secure cookies and the HTTPS redirect are turned on by env vars.

**Steps followed**

1. Pushed the `deploy/production-settings` branch, opened a pull request into
   `develop`, then a pull request from `develop` into `main`.
2. Applied all migrations to Supabase from my laptop (same `DATABASE_URL`):
   `python manage.py migrate`
3. On Vercel: **Add New > Project**, imported this GitHub repository.
   Production branch: `main`. Framework preset: **Other**. Build settings left empty.
4. Environment variables (Vercel > Settings > Environment Variables):

   | Key | Value |
   |---|---|
   | `SECRET_KEY` | a new generated key (not the local one) |
   | `DEBUG` | `False` |
   | `DB_NAME`, `DB_USER`, `DB_PASSWORD`, `DB_HOST`, `DB_PORT` | Supabase **Session pooler** values |
   | `SECURE_COOKIES` | `True` |
   | `SECURE_SSL_REDIRECT` | `True` |

5. Deployed, then created the test accounts and sample data once from my laptop:
   `python manage.py seed_demo --password <test-password>`
6. Checked in a private window: HTTPS, login for each role, cycle logging and
   predictions, CSS loading, and the custom 404 page at `/does-not-exist/`.

**Database selection** (`cycleprep/settings.py`): `DATABASE_URL` is used first, then
the `DB_*` values, and SQLite (`db.sqlite3`) only when neither is set. Locally
(`DEBUG=True`), if PostgreSQL cannot be reached the app falls back to SQLite
instead of crashing; on the deployed site the fallback is off, so the data
always stays in Supabase. To read a different env file, set `ENV_FILE`
(for example `ENV_FILE=sir.env`).

Vercel's server folder is read-only, so uploaded profile photos are kept in
temporary storage and can disappear after a while. All other data is in Supabase.

## Branching strategy

- `main`: stable code only, updated through pull requests from `develop`
- `develop`: integration branch
- `feature/<name>`: one branch per feature, merged into `develop` with a pull request
  (`feature/cycle-logging`, `feature/cycle-prediction`)
- `hardening/<area>`, `test/<name>`, `fix/<issue>`: PD3 hardening, tests, and bug fixes
- `deploy/<task>`: deployment work (`deploy/production-settings`)

## Main pages

| URL | Page | Access |
|---|---|---|
| `/` | Home | Everyone |
| `/register/` | Registration | Logged-out users |
| `/login/` | Login | Logged-out users |
| `/dashboard/` | Redirects to the dashboard for the user's role | Logged-in users |
| `/dashboard/member/` | Member dashboard | Members only |
| `/dashboard/admin/` | Admin dashboard | Admins only |
| `/profile/` | View own profile | Logged-in users |
| `/profile/edit/` | Edit own profile | Logged-in users |
| `/cycles/` | My cycle logs | Members only |
| `/cycles/new/` | Log a period | Members only |
| `/cycles/<id>/edit/` | Edit own log | Members only (owner) |
| `/cycles/<id>/delete/` | Delete own log | Members only (owner) |
| `/cycles/all/` | All cycle logs (read-only) | Admins only |

## Project structure

```
accounts/      Account feature: models, forms, views, role decorator, URLs
cycles/        Core feature: CycleLog and Symptom models, form, views, predictions, tests
cycleprep/     Project settings and root URL configuration
templates/     Django templates (base layout, account pages, dashboards, cycle pages)
static/        CSS
docs/          Project reports (PD2, PD3) and the Final SRS
```

## Security notes

- Database credentials and the secret key are stored in `.env`, which is listed in
  `.gitignore` and is never committed.
- `venv/`, `__pycache__/`, and uploaded files in `media/` are also excluded from the
  repository.

5. (Optional) Send the email heads-up to every member who is due one today.
   By default the emails are printed in the terminal; set the SMTP values in
   `.env` to send real emails. Run it once a day (for example with Windows
   Task Scheduler or cron).

   ```bash
   python manage.py send_reminders
   ```

## Running the tests

The tests are in `accounts/tests.py` (standard features) and `cycles/tests/`
(core feature, database constraints, predictions, and email reminders).

```bash
python manage.py test            # run every test
python manage.py test cycles     # core feature only
python manage.py test accounts   # standard features only
python manage.py test -v 2       # list each test by name
```

Django creates a temporary `test_postgres` database on Supabase, runs the
tests there, and deletes it at the end, so your real data is never touched.
If a previous run was interrupted, answer `yes` when Django asks to delete the
old test database. To run the tests without internet access, set
`TEST_WITH_SQLITE=True` in `.env` (the app itself still uses Supabase).

## Hardening (Project Development 3)

| Area | What is in place |
|---|---|
| Validation | Server-side form validation on every form (pages use `novalidate`, so the browser does not hide server errors). Cycle rules: no future dates, end not before start, max 15 days, no overlap, one ongoing period. |
| Error pages | Custom 400, 403, 404, and 500 pages. With `DEBUG=False` no traceback is shown; errors are logged in the terminal. |
| Access control | Every core view needs login and checks the role in the view (`@role_required`). Logs are fetched with `get_object_or_404(CycleLog, pk=pk, user=request.user)`, so another member's ID returns 404. |
| HTTP methods | `require_GET` / `require_http_methods`; delete and update only happen through POST with a CSRF token. Delete asks for confirmation first. |
| Data integrity | Database constraints on `CycleLog` (end after start, unique start per member, one ongoing per member), model validators, `transaction.atomic()` on multi-step saves, a row lock against double submits, and redirect after every successful POST. |
| Security | Django ORM only, no `\|safe` on user input, secrets and `DEBUG` in `.env`, HttpOnly session cookie, `X-Frame-Options: DENY`. |

To check the custom error pages locally, set `DEBUG=False` in `.env` and run
`python manage.py runserver --insecure` (the `--insecure` flag keeps the CSS
working while `DEBUG` is off).
