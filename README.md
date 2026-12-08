# UniTracker

**Track every university application from shortlist to offer.**

UniTracker is a Django web application for students applying to university. Students browse a directory of universities and programmes, track their applications and deadlines, upload personal statements and share their applications with mentors. Mentors (teachers, counsellors) manage the university directory and review the applications students share with them. Background tasks check personal statement length against each programme's limit and send deadline reminders.

**Live demo:** https://unitracker-563o.onrender.com

> The app runs on Render's free tier. After 15 minutes without traffic the service sleeps, so **the first page load can take 30–50 seconds**. After that it is fast.

---

## Table of contents
- [Features](#features)
- [Tech stack](#tech-stack)
- [Demo accounts](#demo-accounts)
- [Project structure](#project-structure)
- [Data model](#data-model)
- [Local setup](#local-setup)
- [Environment variables](#environment-variables)
- [Background tasks (Celery)](#background-tasks-celery)
- [REST API](#rest-api)
- [Running the tests](#running-the-tests)
- [Deployment](#deployment)
- [Security](#security)

---

## Features

### Public (no account needed)
- Home page with university/programme counts and the next upcoming deadlines
- University directory with **search** (name or city), **country** and **subject** filters, **sorting** and **pagination**
- University detail page with all programmes, subjects, entry requirements and a live **deadline badge** (days left / closed)
- Registration and login

### Students
- **Track a programme** directly from a university page
- Full CRUD for their **applications**: status (planning → in progress → submitted → offer / rejected / withdrawn), notes and an uploaded **personal statement** (PDF, DOCX or TXT, max 5 MB)
- Automatic **statement length check**: character and word counts compared with the programme's limit
- **Share** an application with one or more mentors
- Filter applications by status
- **Notifications** with an unread counter in the navbar: reminders 7, 3 and 1 days before a deadline
- Profile page with avatar, school, graduation year and target countries

### Mentors
- Everything students can do, plus:
- **Add, edit and delete universities and programmes** (with logos, subjects, deadlines and statement limits)
- **"Shared with me"** page listing applications students have shared with them, including statement downloads

### Admin
- Django admin for all models, with filters, search, inline programmes and inline user profiles

---

## Tech stack

| Area | Technology |
|---|---|
| Backend | Python 3.13, Django 6.1 |
| API | Django REST Framework |
| Database | PostgreSQL |
| Background tasks | Celery + Redis (Celery Beat for scheduling) |
| Frontend | Django templates, Bootstrap 5, Bootstrap Icons |
| Static files | WhiteNoise |
| File parsing | pypdf, python-docx |
| Deployment | Render (web service, PostgreSQL, Key Value/Redis), gunicorn |

---

## Demo accounts

| Role | Username | Password |
|---|---|---|
| Student | `demo_student` | `iHaveNoIdea1` |
| Mentor | `demo_mentor` | `iHaveNoIdea1` |

The student has applications, one of them shared with the mentor, so both views can be tried straight away.

---

## Project structure

```
unitracker/
├── accounts/          # Custom user, profile, registration/login, groups & permissions
├── universities/      # Universities, programmes, subjects; public directory + mentor CRUD
├── applications/      # Applications, notifications, statement readers, Celery tasks
│   ├── management/commands/send_deadline_reminders.py
│   ├── statement_readers.py   # TXT / PDF / DOCX readers (polymorphic)
│   └── tasks.py               # analyze_statement, send_deadline_reminders
├── api/               # DRF serializers, viewsets, permissions, router
├── common/            # Home page, shared form mixin, template filters, context processor
├── config/            # Settings, root URLs, Celery app, WSGI/ASGI
├── templates/         # Base template, partials, per-app templates, 404/500 pages
├── static/            # Site stylesheet
├── build.sh           # Render build: install, collectstatic, migrate, create admin
├── start.sh           # Render start: Celery worker + beat, then gunicorn
├── requirements.txt
└── .env.example
```

---

## Data model

| Model | App | Relationships |
|---|---|---|
| `AppUser` (extends `AbstractUser`, unique email) | accounts | — |
| `Profile` | accounts | one-to-one → `AppUser` (created automatically by a signal) |
| `University` | universities | FK `created_by` → `AppUser` |
| `Programme` | universities | FK → `University`; **M2M** → `Subject` |
| `Subject` | universities | — |
| `Application` | applications | FK `student` → `AppUser`; FK → `Programme`; **M2M** `shared_with` → `AppUser` |
| `Notification` | applications | FK `recipient` → `AppUser`; FK → `Application` |

Constraints: a university can't list the same programme twice at the same degree level; a student can track each programme only once; each deadline reminder is created only once per application and day.

### User groups
Created automatically after every `migrate` (no manual setup needed):

| Group | Permissions |
|---|---|
| **Students** | view universities/programmes/subjects; add/change/delete/view their applications |
| **Mentors** | add/change/delete/view universities, programmes and subjects; view applications |

New users are added to **Students** on registration. To make someone a mentor, add them to the **Mentors** group in the admin.

---

## Local setup

### Requirements
- Python **3.13**
- PostgreSQL (e.g. via Docker)
- Redis is **optional** — see [Background tasks](#background-tasks-celery)

### 1. Clone and install
```bash
git clone https://github.com/gaydazhiev-aleksander/unitracker.git
cd unitracker
python -m venv .venv
# Windows: .venv\Scripts\activate    macOS/Linux: source .venv/bin/activate
pip install -r requirements.txt
```

### 2. Start PostgreSQL (Docker example)
```bash
docker run --name unitracker-db -e POSTGRES_DB=unitracker -e POSTGRES_USER=unitracker -e POSTGRES_PASSWORD=yourpassword -p 5432:5432 -d postgres:17
```

### 3. Create `.env`
Copy `.env.example` to `.env` and fill in the values (see the table below). Minimal example for local development:
```env
SECRET_KEY=any-long-random-string
DEBUG=True
ALLOWED_HOSTS=localhost,127.0.0.1

DATABASE_URL=
CSRF_TRUSTED_ORIGINS=
CELERY_BROKER_URL=

DB_NAME=unitracker
DB_USER=unitracker
DB_PASSWORD=yourpassword
DB_HOST=localhost
DB_PORT=5432
```

### 4. Migrate and run
```bash
python manage.py migrate
python manage.py createsuperuser
python manage.py runserver
```
Open http://127.0.0.1:8000. The Students and Mentors groups are created during `migrate`. Log in to `/admin/` with the superuser to add yourself to **Mentors**, then add universities from the site.

---

## Environment variables

| Variable | Required | Description |
|---|---|---|
| `SECRET_KEY` | yes | Django secret key |
| `DEBUG` | no (default `False`) | `True` for local development |
| `ALLOWED_HOSTS` | yes | Comma-separated hostnames, e.g. `localhost,127.0.0.1` |
| `DATABASE_URL` | no | Full PostgreSQL URL. If set, it is used instead of the `DB_*` variables (used in production) |
| `DB_NAME`, `DB_USER`, `DB_PASSWORD`, `DB_HOST`, `DB_PORT` | if no `DATABASE_URL` | Local PostgreSQL connection |
| `CSRF_TRUSTED_ORIGINS` | in production | Comma-separated origins with scheme, e.g. `https://example.onrender.com` |
| `CELERY_BROKER_URL` | no | Redis URL. **Leave empty locally** — tasks then run immediately (eager mode) |
| `DJANGO_SUPERUSER_USERNAME`, `DJANGO_SUPERUSER_EMAIL`, `DJANGO_SUPERUSER_PASSWORD` | production only | Used by `build.sh` to create the admin account |

No secrets are stored in the repository.

---

## Background tasks (Celery)

| Task | Trigger | What it does |
|---|---|---|
| `analyze_statement` | After a personal statement is uploaded (scheduled with `transaction.on_commit`) | Reads the file with the matching reader (TXT, PDF or DOCX), counts characters and words, and stores the result. The application page shows the counts and whether the statement is within the programme's limit |
| `send_deadline_reminders` | **Celery Beat, every hour** | Creates in-app notifications for applications in *Planning* or *In progress* whose deadline is 7, 3 or 1 days away. A unique constraint guarantees each reminder is created only once, so the job is safe to repeat |

**Without Redis** (`CELERY_BROKER_URL` empty) tasks run synchronously, so the project works locally with no extra services. To run real background workers locally:
```bash
# with CELERY_BROKER_URL=redis://localhost:6379/0 in .env and Redis running
celery -A config worker --beat --loglevel=info
```
Reminders can also be created manually at any time:
```bash
python manage.py send_deadline_reminders
```

---

## REST API

Browsable at **`/api/`** (linked in the footer). Session authentication; responses are paginated (10 per page).

| Endpoint | Methods | Access |
|---|---|---|
| `/api/universities/` | GET | Public. Universities with nested programmes and subjects |
| `/api/universities/<id>/` | GET | Public |
| `/api/applications/` | GET, POST | Logged-in users; only **their own** applications |
| `/api/applications/<id>/` | GET, PUT, PATCH, DELETE | Owner only (custom `IsOwner` permission); others get 404 |

Creating a duplicate application for the same programme returns `400` with a validation message.

---

## Running the tests

```bash
python manage.py test
```
28 tests cover registration and groups, profile access, mentor-only university management, duplicate-programme validation, search filtering, owner-only application access, shared mentor access, upload validation and statement analysis, deadline reminders, protected downloads and API permissions.

---

## Deployment

Deployed on **Render** from the `main` branch:

| Render service | Purpose |
|---|---|
| Web Service (Python) | Build: `bash build.sh` · Start: `bash start.sh` |
| PostgreSQL | Production database (`DATABASE_URL`) |
| Key Value (Redis) | Celery broker (`CELERY_BROKER_URL`) |

- `build.sh` installs dependencies, collects static files, runs migrations and creates the admin account from environment variables.
- `start.sh` starts the Celery worker with Beat in the background and gunicorn in the foreground, in the same service (Render's free tier has no separate background workers).
- Static files are served by **WhiteNoise**.
- After merging to `main`, a deploy is triggered on Render (automatically, or with **Manual Deploy → Deploy latest commit**).

### Free-tier notes
- The service **sleeps after 15 minutes of inactivity**; the first request then takes 30–50 seconds. The hourly reminder job runs whenever the service is awake.
- The free filesystem is **not persistent**: uploaded files (avatars, logos, statements) are removed when the service is redeployed. Database data is not affected.

---

## Security

- All secrets come from environment variables; `DEBUG` defaults to `False`
- CSRF protection on every form; logout is POST-only; secure cookies and HTTPS proxy settings in production
- Django ORM only (no raw SQL) and auto-escaped templates against SQL injection and XSS
- **Parameter tampering:** applications are always looked up within the current user's own (or shared) queryset, so changing an ID in the URL gives a 404; sort options are restricted to a fixed list of choices
- **Permission checks** on every mentor action (`PermissionRequiredMixin`) and owner checks in the API (`IsOwner`)
- **Private files:** personal statements are never served from `/media/`. They can only be downloaded through a view that checks the user is the owner or a mentor the application was shared with. Only avatars and university logos are public
- Uploads are validated by file type and size