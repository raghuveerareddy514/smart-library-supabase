# 📚 Smart Library Management System

A **cloud-native smart library** B.Tech project built with **FastAPI + React + PostgreSQL**, featuring ML-powered book recommendations, smart semantic search, QR-based issue/return, automatic fine calculation, and an AWS deployment architecture.

---

## ✨ Features

### Core library
- Student & librarian authentication (JWT)
- Book CRUD with authors, categories, and physical copies
- Issue / return workflow with due-date tracking
- Automatic fine calculation (₹5/day late, configurable)
- Reservations when books are unavailable
- In-app notifications (due dates, overdue, fines, reservations)
- Book reviews & ratings

### Smart features (what makes it "smart")
| Feature | How |
|---|---|
| 🔍 **Smart Search** | TF-IDF + cosine similarity over title+tags+authors — search "books related to artificial intelligence" instead of exact titles |
| 🤖 **Book Recommendations** | Hybrid engine: content-based (TF-IDF similarity) + item-item collaborative filtering (co-borrowing) |
| 📱 **QR Issue/Return** | Every physical copy has a QR code; scan to issue or return |
| 💰 **Auto Fines** | Computed on return: `days_late × ₹5` |
| 🔔 **Notifications** | Auto-generated for issue, return, due-date, fine, reservation |

### Cloud architecture
```
                    USERS
                      │
             ┌────────┴────────┐
          Student           Librarian
             └────────┬────────┘
                      ↓
               Web Application (React.js)
                      ↓
                  REST API (FastAPI)
                      ↓
              ┌───────┼───────┐
           Database  Storage   ML
          (RDS)     (S3)   (Recommender)
              │
              ↓
          Cloud Server (EC2 + Docker)
```

| Requirement | AWS Service |
|---|---|
| Application server | EC2 |
| Database | RDS (PostgreSQL) |
| Digital books storage | S3 |
| Authentication | Cognito *(optional)* |
| Notifications | SNS *(optional)* |
| API gateway | API Gateway *(optional)* |
| Monitoring | CloudWatch *(optional)* |
| Deployment | Docker + ECS/Elastic Beanstalk |

**For a B.Tech project, EC2 + RDS + S3 is sufficient** to demonstrate a meaningful cloud architecture. The optional services can be added for extra credit.

---

## 🚀 Quick Start (local)

### Prerequisites
- **Python 3.11–3.13** (use 3.13 if you can). Python 3.14+ is **not** supported yet —
  pandas, pyyaml and scikit-learn have no wheels for it, so `pip install` would try to
  compile them and fail. `run.py` checks this and tells you if the version is wrong.
- Node.js 18+ (for the front-end)

### Option A — Run directly

**Easiest: the launcher scripts** (handle venv, deps and `.env` for you, and
work from any folder — no "No module named 'app'" surprises):

```bash
# Windows: double-click start.bat, or in a terminal:
start.bat

# Linux / macOS:
./start.sh
```

**Or do it manually** (run these from inside the `smart-library` folder — the
one that directly contains `app/` and `requirements.txt`):

```bash
# 1. Backend
cd smart-library               # ← must be the folder containing app/
python -m venv venv
source venv/bin/activate       # Windows PowerShell: .\venv\Scripts\Activate.ps1
                               # Windows cmd:        venv\Scripts\activate.bat
pip install -r requirements.txt
cp .env.example .env           # Windows: Copy-Item .env.example .env
python run.py                  # → http://localhost:8000
# (or, from this same folder: uvicorn app.main:app --reload)
```

> `python run.py` is the safe alternative to `uvicorn app.main:app`: it changes
> into the project folder itself, so it works regardless of where you call it
> from.

The API auto-seeds demo data on first run:
- **Librarian:** librarian@library.in / password123
- **Student:** rahul@student.in / password123
- **Student:** priya@student.in / password123
- 5 books, 5 authors, 4 categories

```bash
# 2. Frontend
cd frontend
npm install
npm run dev                   # → http://localhost:5173
```

### Option B — Docker

```bash
cp .env.example .env          # edit before running in the cloud

# Backend only (API on :8000)
docker compose up -d backend

# Backend + web front-end (front-end on :5173, nginx proxies /api to backend)
docker compose --profile full up -d
```

The web container serves the built React app and reverse-proxies `/api` and
`/static` to the backend, so the browser talks to a single origin (no CORS
setup needed). SQLite data is kept in the mounted `./data` volume.

### API docs
FastAPI auto-generates interactive docs:
- **Swagger UI:** http://localhost:8000/docs
- **ReDoc:** http://localhost:8000/redoc

---

## 🧪 Running tests

```bash
pip install -r requirements.txt   # includes httpx, pytest
PYTHONPATH=. python tests/test_api.py
# or
PYTHONPATH=. pytest tests/
```

The smoke test covers: login → smart search → book listing → issue → return → recommendations → notifications → librarian reports → reviews.

---

## 📁 Project Structure

```
smart-library/
├── app/
│   ├── main.py                  # FastAPI app + CORS + router wiring
│   ├── core/
│   │   ├── config.py            # Settings (env-driven)
│   │   ├── security.py          # bcrypt hashing + JWT
│   │   └── deps.py              # Auth dependencies (get_current_user, role checks)
│   ├── db/
│   │   ├── database.py          # SQLAlchemy engine + session (SQL mode)
│   │   ├── supabase_client.py   # Supabase client bootstrap (cloud mode)
│   │   ├── store.py             # Unified data layer: Supabase *or* SQLAlchemy
│   │   └── init_db.py           # Creates tables (SQL) + seeds demo data
│   ├── models/
│   │   └── models.py            # 11 ORM tables (SQL mode)
│   ├── schemas/
│   │   └── schemas.py           # Pydantic request/response models
│   ├── api/routers/
│   │   ├── auth.py              # register / login / me
│   │   ├── students.py          # student management (librarian)
│   │   ├── books.py             # CRUD + smart search + reviews + QR
│   │   ├── issues.py            # issue / return / QR scan / overdue
│   │   ├── reservations.py      # reserve / approve / cancel
│   │   ├── fines.py             # list / pay / waive
│   │   ├── notifications.py     # list / mark-read
│   │   ├── smart.py             # recommendations + reports
│   │   └── digital_books.py     # upload / download / list e-book files (S3 or local)
│   ├── ml/
│   │   └── recommender.py       # Hybrid content + collaborative filtering
│   ├── services/
│   │   ├── fines.py             # Fine + due-date calculation
│   │   ├── notifications.py     # Notification helper
│   │   ├── qr_service.py        # QR token + image generation
│   │   └── storage.py           # Digital-book storage (S3 or local disk)
│   └── static/
│       ├── qr/                  # Generated QR PNGs
│       └── books/               # Digital book files (→ S3 in prod)
├── frontend/
│   ├── src/
│   │   ├── App.jsx              # Single-page React app
│   │   ├── api.js               # API client
│   │   └── styles.css
│   ├── nginx.conf               # SPA + reverse proxy to the API (container mode)
│   ├── Dockerfile
│   ├── .env.example             # VITE_API_URL
│   └── package.json
├── scripts/
│   └── apply_supabase_schema.py # Create the Supabase tables from schema.sql
├── supabase/
│   └── schema.sql               # PostgreSQL schema for Supabase
├── tests/
│   └── test_api.py              # E2E smoke test
├── data/                        # SQLite file volume (Docker)
├── secrets/                     # Mount point for local secret files (read-only in Docker)
├── run.py                       # Launcher — works from any folder
├── start.bat                    # Windows one-click launcher
├── start.sh                     # Linux/macOS one-click launcher
├── Dockerfile
├── docker-compose.yml
├── .dockerignore
├── requirements.txt
├── deploy_aws.sh                # One-shot EC2 bootstrap
└── .env.example
```

---

## 🗄️ Database Schema (11 tables)

```
USERS ──┬── ISSUES ──── BOOKS ──── AUTHORS (M:N via BOOK_AUTHORS)
        │        │         │
        │        ├── RETURNS   └── CATEGORIES (M:N via BOOK_CATEGORIES)
        │        │
        ├── FINES ──┘
        ├── RESERVATIONS
        ├── NOTIFICATIONS
        └── REVIEWS (unique per book+student)

BOOK_COPIES (physical copies, each with QR token) → BOOKS (1:N)
```

| Table | Purpose |
|---|---|
| `users` | Students & librarians (role-based) |
| `books` | Book metadata + availability counts |
| `authors` / `categories` | Lookup tables |
| `book_authors` / `book_categories` | Junction (M:N) |
| `book_copies` | Physical copies with QR tokens |
| `issues` | Issue records (active/returned/overdue) |
| `returns` | Return logs with days_late |
| `fines` | Fine records (unpaid/paid/waived) |
| `reservations` | Book reservations |
| `notifications` | In-app notifications |
| `reviews` | Student reviews + ratings |

---

## 🔌 API Endpoints

### Auth (`/api/v1/auth`)
| Method | Path | Description |
|---|---|---|
| POST | `/register` | Register student/librarian |
| POST | `/login` | Login → JWT token |
| GET | `/me` | Current user profile |

### Books (`/api/v1/books`)
| Method | Path | Description |
|---|---|---|
| GET | `` | List/search books (`?q=`) |
| GET | `/smart-search?q=` | **TF-IDF semantic search** |
| POST | `` | Add book (librarian) |
| GET/PATCH/DELETE | `/{id}` | Read/update/delete book |
| POST | `/authors` / `/categories` | Add author/category |
| GET | `/{id}/copies` | List physical copies |
| GET | `/{id}/copies/{cid}/qr` | Get QR image |
| POST | `/{id}/reviews` | Add review (1-5 stars) |

### Issues (`/api/v1/issues`)
| Method | Path | Description |
|---|---|---|
| POST | `` | Issue a book |
| POST | `/scan` | **QR-based issue/return** |
| POST | `/{id}/return` | Return a book |
| GET | `` | My issues (student) / all (librarian) |
| GET | `/overdue` | List overdue (librarian) |

### Reservations / Fines / Notifications
| Method | Path | Description |
|---|---|---|
| POST | `/api/v1/reservations` | Reserve unavailable book |
| PATCH | `/api/v1/reservations/{id}/approve` | Approve (librarian) |
| GET/POST | `/api/v1/fines` · `/{id}/pay` | List/pay fines |
| GET | `/api/v1/notifications` | List notifications |

### Smart (`/api/v1/smart`)
| Method | Path | Description |
|---|---|---|
| GET | `/recommendations` | **Personalized recommendations** |
| GET | `/reports/overview` | Dashboard stats (librarian) |
| GET | `/reports/popular-books` | Most borrowed |
| GET | `/reports/top-fines` | Top fine defaulters |
| GET | `/reports/category-distribution` | Books per category |

---

## ☁️ Deploying to Supabase

The database uses **Supabase** (hosted PostgreSQL) in cloud mode and falls back
to local SQLite automatically when no Supabase credentials are configured — so
the same code runs on your laptop and in the cloud.

Supabase is Postgres, so the app can reach it two ways, and both are wired up:

| Mode | `DB_BACKEND` | How the store layer talks to it |
|---|---|---|
| Supabase REST | `supabase` | `supabase-py` → PostgREST. Book authors/categories are stored as JSONB arrays. |
| Supabase Postgres | `sqlite` + `DATABASE_URL=<Postgres URL>` | SQLAlchemy over a direct Postgres connection, using the join tables. |

`auto` picks Supabase when `SUPABASE_URL` + a key are set, else SQLite.

### Step 1 — Create a Supabase project
1. Go to https://supabase.com, sign in and create a project (e.g. `smart-library`).
2. Choose a region close to you — **Mumbai (ap-south-1)** for the lowest latency in India.
3. Wait for provisioning, then open **Project Settings → API**.

### Step 2 — Create the tables
Paste `supabase/schema.sql` into the dashboard's **SQL Editor** and run it, or use
the helper script (needs the Postgres connection string — see Step 4):
```bash
python scripts/apply_supabase_schema.py
```

### Step 3 — Configure the app
Add to `.env` (in the project root):
```
DB_BACKEND=supabase
SUPABASE_URL=https://your-project-ref.supabase.co
SUPABASE_SERVICE_KEY=your-service-role-key
```
The SDK (`supabase`) is already listed in `requirements.txt`, so no extra install
is needed. Use the **service_role** key on the server: it bypasses Row Level
Security so the API can read/write every table. (The anon key also works, but you
would then need RLS policies — see the notes at the end of `schema.sql`.)

> Docker: pass `SUPABASE_URL` / `SUPABASE_SERVICE_KEY` in the environment (they are
> already wired through `docker-compose.yml`).

### Step 4 — (Only for the schema script) add the Postgres URL
From **Project Settings → Database → Connection string → URI**, copy the string and
set it in `.env`:
```
SUPABASE_DB_URL=postgresql://postgres:<PASSWORD>@db.<project-ref>.supabase.co:5432/postgres
```

### Step 5 — Run and verify
```bash
uvicorn app.main:app --reload
curl http://localhost:8000/health
```
`/health` should now show `"database": "supabase (postgres)"`. On first boot the
app seeds the same demo data (librarian, 2 students, 5 authors, 4 categories,
5 books) if the tables are empty.

**How the data is organised:** each table maps to a Supabase table with an
identity `id`. For the REST path, each `books` row denormalizes its
authors/categories into `jsonb` arrays (a single round-trip per book); the SQL
path uses the `book_authors` / `book_categories` join tables instead. You can
browse it all live in the Supabase dashboard → **Table Editor**.

---

## ☁️ Deploying to AWS

### Step 1 — RDS (PostgreSQL database)
1. Create an RDS PostgreSQL instance (free tier: `db.t3.micro`).
2. Create a database `library`.
3. Set these in `.env` (the `psycopg2-binary` driver is already in `requirements.txt`):
   ```
   DB_BACKEND=sqlite
   DATABASE_URL=postgresql+psycopg2://USER:PASSWORD@RDS_ENDPOINT:5432/library
   ```
   > Set `DB_BACKEND=sqlite` explicitly so the SQLAlchemy engine is used — with `auto`
   > the app would switch to Supabase if `SUPABASE_URL` happened to be set.
4. Tables are created automatically on first boot (`init_db()` runs in the app
   lifespan). To run it manually:
   ```bash
   python -c "from app.db.init_db import init_db; init_db()"
   ```

### Step 2 — EC2 (application server)
1. Launch an EC2 instance (Ubuntu 22.04, `t2.micro` free tier).
2. Install Docker:
   ```bash
   sudo apt update && sudo apt install -y docker.io docker-compose-v2
   ```
3. Copy the project, set `.env` with your RDS credentials, and:
   ```bash
   sudo docker compose up -d --build backend
   ```
4. Open port **8000** in the EC2 security group.

> `deploy_aws.sh` automates steps 1–3 (Docker install + a starter `.env`).

### Step 3 — S3 (digital books storage)
1. Create an S3 bucket (e.g. `smart-library-books`).
2. Upload digital book PDFs.
3. Set `DIGITAL_BOOKS_DIR` or wire `book.digital_file_key` to S3 keys.
4. Add a presigned-URL endpoint (left as an extension exercise).

### Step 4 — (Optional) Cognito, SNS, CloudWatch
- **Cognito:** Replace JWT auth with Cognito User Pools.
- **SNS:** Push notifications to email/SMS.
- **CloudWatch:** Enable logs/metrics from the EC2 container.

---

## 🛠️ Technology Stack

| Layer | Technology |
|---|---|
| Frontend | React 18, Vite |
| Backend | FastAPI (Python 3.12) |
| Database | **Supabase** (hosted PostgreSQL) — SQLite for local dev, RDS PostgreSQL optional |
| ORM | SQLAlchemy 2.0 |
| Auth | JWT (python-jose) + bcrypt |
| ML | scikit-learn (TF-IDF, cosine similarity) |
| QR | qrcode + Pillow |
| Cloud | AWS (EC2, RDS, S3) |
| Containerization | Docker + Docker Compose |

---

## 🎓 B.Tech Project Phases

This codebase implements **Phases 1–3** and scaffolds **Phase 4**:

| Phase | Scope | Status |
|---|---|---|
| **1. Core** | Login, students, books, search, issue, return, fine | ✅ |
| **2. Smart** | QR scanning, recommendations, notifications, analytics | ✅ |
| **3. Cloud** | Docker, RDS config, S3 storage, deployment notes | ✅ |
| **4. Testing** | Unit, API, security, performance | ⚠️ Partial (E2E smoke test included) |

### Extension ideas for a stronger project
- Add unit tests per router with `pytest` fixtures
- Add rate limiting + input sanitization (security testing)
- Use `locust` for load/performance testing
- Add a presigned-URL endpoint for S3 digital book downloads
- Swap JWT for AWS Cognito User Pools
- Deploy with ECS Fargate instead of raw EC2

---

## 🔒 Default Credentials

| Role | Email | Password |
|---|---|---|
| Librarian | librarian@library.in | password123 |
| Student | rahul@student.in | password123 |
| Student | priya@student.in | password123 |

> **Change these in production.** The seed data is for demo only.

---

## 📄 License

MIT — free to use for educational purposes.
