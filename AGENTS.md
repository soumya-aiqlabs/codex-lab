# Repository Guidelines

## Project overview

CodexLab is a compact FastAPI task-tracker backend and a hands-on Codex training
lab. Read `README.md` for the exercises and intended API behavior. The project
requires Python 3.11 or later and uses FastAPI, Pydantic v2, and Uvicorn.

## Code organization

- `app/main.py`: FastAPI application, routes, query parameters, and HTTP errors.
- `app/schemas.py`: Pydantic request/response models and status/priority enums.
- `app/service.py`: Task creation, lookup, filtering, and completion logic.
- `app/store.py`: JSON persistence and numeric ID generation.
- `data/tasks.json`: Tracked sample data that also serves as runtime storage.
- `requirements.txt`: Runtime dependency ranges.
- `tests/test_task_filters.py`: API regression tests using temporary task files.

Keep routes thin, validation in schemas, task behavior in the service, and file
access in the store. Services currently use dictionaries; route response models
validate and serialize them. The data path is relative to `app/store.py`.

## Setup and execution

Run commands from the repository root. Reuse a working `.venv`; create one only
when needed. Calling its Python directly avoids shell activation requirements.

Windows PowerShell:

```powershell
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe -m uvicorn app.main:app --reload
```

macOS/Linux:

```bash
python3 -m venv .venv
./.venv/bin/python -m pip install -r requirements.txt
./.venv/bin/python -m uvicorn app.main:app --reload
```

The API defaults to `http://127.0.0.1:8000`; interactive docs are at `/docs`.
`GET /health` returns `{"status":"ok"}` but does not check storage health.

## Lab behavior and implementation conventions

The starter code includes three deliberate exercises in `app/service.py`:

- Status filtering compares against the literal `"status"` instead of the value.
- Completion returns an updated copy without updating and saving the task list.
- The route accepts `q`, but the service does not implement search.

Inspect the current code before assuming these issues remain. Address exercises
when they are in scope for the user's request; explaining or initializing the
repository does not require completing the lab.

Follow the existing four-space indentation, snake_case names, and type hints.
Use Pydantic v2 APIs such as `model_dump()`. Generate timezone-aware UTC
timestamps. Preserve the documented status and priority values, creation
defaults, HTTP 201 for creation, HTTP 404 for missing tasks, and validation
responses unless the requested change alters that contract.

Keep changes focused. The lab uses JSON storage intentionally; adding a database,
frontend, or additional infrastructure is a separate feature.

## Verification

Run the API regression suite with
`.\.venv\Scripts\python.exe -m unittest discover -s tests -v` on Windows, or
`./.venv/bin/python -m unittest discover -s tests -v` on macOS/Linux. The suite uses
standard-library `unittest` and temporary task files; no extra test dependencies
are required. There is no formatter or linter configuration. Use the README's
API checks and targeted verification for additional behavior being changed.

For relevant changes, verify:

- Listing without filters and retrieval by existing or missing ID.
- Creation defaults, validation failures, and persistence after another read.
- Status filtering for both `open` and `done`.
- Search across title and description, mixed case, no matches, omitted `q`, and
  search combined with status.
- Completion followed by a fresh read showing `done` and a non-null timestamp.
- Invalid status, empty `q`, and non-integer task IDs returning HTTP 422.

Distinguish expected starter failures from regressions and intended fixed
behavior. For in-process persistence checks, use a temporary copy of the sample
data and temporarily redirect `app.store.DATA_FILE`, restoring it afterward.
Tests using FastAPI's TestClient may require dependencies not currently declared
in `requirements.txt`; check availability before relying on it.

## Data and Git hygiene

Inspect `git status` before editing and preserve existing user changes. API
creation, and completion once fixed, modify `data/tasks.json`. Keep test-generated
data changes out of commits unless intentionally requested. Restore only changes
introduced by your own checks, never unrelated user edits.

Before finishing, inspect the diff, run `git diff --check`, and summarize changes
and verification. Review new untracked files explicitly because ordinary
`git diff` does not include them. Use `codex/` for new branches unless the user
specifies otherwise. Keep virtual environments, caches, and secrets untracked.
