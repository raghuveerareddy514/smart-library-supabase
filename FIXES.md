# Deployment review — what was checked and fixed

A full pass over the Smart Library project before cloud deployment. The
application logic was already complete and correct (the end-to-end smoke test
passes); the problems were all in **packaging and cloud configuration**. Every
change below was made so the same code runs cleanly on a laptop, in Docker, and
in the cloud (Supabase or AWS RDS).

## Verified working
- All Python modules compile; the E2E smoke test passes
  (`PYTHONPATH=. python tests/test_api.py`).
- Server boots, `/health` and `/` respond, all routers register.
- Front-end JSX compiles (esbuild); every API path the UI calls exists on the
  backend.
- No broken imports, no TODOs/stubs left in the code.

## Bugs fixed

| # | File | Problem | Fix |
|---|------|---------|-----|
| 1 | `docker-compose.yml` | `DATABASE_URL` was hard-coded to SQLite, overriding `.env` — so a cloud database could never be used. | Now reads `DB_BACKEND`, `DATABASE_URL`, Supabase and AWS values from `.env` (with sane local fallbacks). |
| 2 | `docker-compose.yml` | Mounted `./data` but the DB path was `./library.db`, so data was **not** persisted. | SQLite path is now `sqlite:///./data/library.db` and `./data` is a real volume. |
| 3 | `docker-compose.yml` | Front-end mapped `5173:5173`, but the container serves nginx on port **80**. | Corrected to `5173:80`. |
| 4 | `frontend/Dockerfile` + **new** `frontend/nginx.conf` | The built React app calls `/api/...`, but nginx had **no reverse proxy** — the containerised UI was broken. | Added an nginx config that serves the SPA and proxies `/api` and `/static` to the backend. |
| 5 | **new** `.dockerignore` | `COPY . .` shipped `.env` (secrets), `library.db`, `node_modules` and `.git` into the image. | Added `.dockerignore` excluding secrets, DBs and build artefacts. |
| 6 | `Dockerfile` | Ran as root; no healthcheck. | Runs as a non-root user, adds a `HEALTHCHECK` (needs `curl`, now installed). |
| 7 | `requirements.txt` | `psycopg2` was missing, so **AWS RDS could not connect**. | Added `psycopg2-binary` (has prebuilt wheels). |
| 8 | `deploy_aws.sh` | The `.env` heredoc was quoted, so `$(curl …)` for the instance-id was written **literally** into `.env`. | Resolve the instance-id first, then inject it. Also sets `DB_BACKEND=sqlite` for RDS and uses `docker compose`. |
| 9 | `app/main.py` | CORS used `allow_origins=["*"]` **with** `allow_credentials=True` — an invalid combination browsers reject. | Origins now come from `CORS_ORIGINS`; credentials are enabled only for explicit origins. |
| 10 | `app/core/config.py` | No `CORS_ORIGINS` / `ENV` settings. | Added both. |
| 11 | `app/main.py` | `/health` built its timestamp with `__import__("datetime")`. | Uses a normal import. |

## Startup robustness (fixes "No module named 'app'")
`uvicorn app.main:app` only works when your terminal's working directory is the
folder that directly contains `app/`. Running it from anywhere else raises
`ModuleNotFoundError: No module named 'app'`. Added:
- `run.py` — launcher that `chdir`s into the project folder and fixes `sys.path`,
  so `python run.py` works from **any** directory.
- `start.bat` (Windows) and `start.sh` (Linux/macOS) — one-click launchers that
  create the venv, install deps, copy `.env` and start the API.

## Missing files added
- `.dockerignore` (root) and `frontend/.dockerignore`
- `run.py`, `start.bat`, `start.sh` (startup launchers)
- `frontend/nginx.conf` (API/static reverse proxy)
- `frontend/.env.example` (`VITE_API_URL`)
- `LICENSE` (MIT, as the README states)
- `app/static/books/.gitkeep`, `app/static/qr/.gitkeep`, `data/.gitkeep`,
  `secrets/.gitkeep` — so empty runtime directories exist in version control
- Updated `README.md` (project tree, Docker + RDS + Supabase steps) and
  `.env.example` (`CORS_ORIGINS`, `ENV`, Docker-friendly `DATABASE_URL`)

## Removed
- `library.db` and generated `app/static/qr/*.png` — local runtime artefacts
  that should never be committed or shipped.

## Deploy in three steps
```bash
cp .env.example .env      # then edit: DB backend, SECRET_KEY, CORS_ORIGINS
docker compose up -d --build backend            # API on :8000
docker compose --profile full up -d             # + web UI on :5173
curl http://localhost:8000/health
```
