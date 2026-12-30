# Status

The pilot is being built from `docs/PLAN.md`. Phase 1 of 6 is done.

## Built

- `backend/`: FastAPI on SQLite. `uv run -m backend.seed` rebuilds the database (`backend/undercover.db`, or the path in `UNDERCOVER_DB`) from `data/`, with all 25 claims waiting; the backend also seeds on its first start. Read operations: `list_claims`, `get_claim`, `get_policy`, `get_customer` (name and claim history, no contact details) and `list_handlers`, plus `health`.
- `agent/`: still the skeleton's entry point `run(claim_id, thread_id)` with one tool that calls the health route.
- `dashboard/`: still the skeleton's page that shows whether the backend is up.
- `e2e/`: still the skeleton's one test of that page.

## Commands

- `npm run dev`: the backend on port 8000 and the dashboard on port 5173
- `uv run -m backend.seed`: reset the database from `data/`
- `npm run check`: every check
