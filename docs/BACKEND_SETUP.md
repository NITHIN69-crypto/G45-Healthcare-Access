# Phase 4 backend and SQLite setup

The local backend uses FastAPI, Pydantic and Python's built-in `sqlite3`. It does not require SQLAlchemy, Alembic, a database driver, PostgreSQL, or Docker. The existing `backend/app/database/models.py`, Alembic files, Dockerfile and `docker-compose.yml` are retained as prior PostgreSQL implementation/reference files; the local application does not import or run them.

## Windows local development

From the project root in PowerShell:

1. Create/activate the project's virtual environment and install dependencies:

   ```powershell
   python -m venv .venv
   .\.venv\Scripts\Activate.ps1
   python -m pip install -r requirements.txt
   ```

2. Copy `.env.example` to `.env` and set `G45_API_KEY` to a long random local value. The `.env` file and SQLite database are ignored by Git.

3. Apply numbered SQL migrations and seed verified aggregate Phase 2B/3 results:

   ```powershell
   .\.venv\Scripts\python.exe -m backend.app.seed
   ```

   Initialization is also performed by the API lifespan, so the first server start creates the database and imports the aggregate results automatically. Re-running the seed is safe; it does not duplicate the versioned research records.

4. Start the API:

   ```powershell
   .\.venv\Scripts\python.exe -m uvicorn backend.app.main:app --host 127.0.0.1 --port 8000 --reload
   ```

   Open [Swagger](http://127.0.0.1:8000/docs) or [ReDoc](http://127.0.0.1:8000/redoc). The database file defaults to `data/g45_backend.sqlite3`; set `G45_DATABASE_PATH` to change it.

## Schema, transactions and privacy

`backend/migrations_sqlite/0001_initial_aggregate_schema.sql` creates all 14 aggregate tables, their foreign keys, uniqueness/check constraints and indexes. `schema_migrations` tracks applied migration filenames. Each migration runs transactionally; application requests use their own SQLite connection and commit on success or roll back on errors. Connections enable foreign keys and a 30-second busy timeout. SQL values are parameterized.

The seed reads existing research artifacts and stores aggregate counts, model parameters, evaluation summaries, district-level aggregates, planning suggestions and relative report paths. It stores no raw NSS microdata, 16-field household keys, record-level assignments, or household rows. The LCA reference artifact remains versioned in `artifacts/phase4`; inference is never triggered by dashboard reads and no training endpoint exists.

Class descriptions remain provisional and apply only to the 3,724 eligible rural Maharashtra households. The 2,110 complete-key households without an eligible observed barrier answer and the 8 incomplete-key households are not classified. External validation remains outstanding.

## Reports and security

Environment configuration is loaded from `.env`; the API key is required for report routes. CORS defaults to local React development origins and GET/OPTIONS methods. Report requests resolve only to seeded Phase 3 Markdown artifacts under `reports/phase3`; the route writes an audit record. The API binds to loopback in the command above. Do not expose this development service publicly; a deployed service needs identity management, TLS, secrets storage and network controls.

## SQLAlchemy pure-Python investigation

The installed SQLAlchemy 2.0.44 wheel contained `_processors_cy`, which Windows Application Control blocked. SQLAlchemy documents `DISABLE_SQLALCHEMY_CEXT=1` as a build-time source install option, but the project environment did not complete the source distribution download/install, so the backend uses stdlib SQLite. No Windows security setting or policy was changed. See the [SQLAlchemy 2.0 installation guide](https://docs.sqlalchemy.org/en/20/intro.html#building-the-cython-extensions).

## PostgreSQL reference files

`docker-compose.yml`, `backend/Dockerfile`, `backend/alembic.ini`, `backend/migrations/` and the original SQLAlchemy model declarations are retained for reference. They are not part of local startup and the SQLite runtime is the supported Phase 4 backend. A future PostgreSQL deployment needs an intentional database adapter/migration rather than simply turning on Docker Compose.
