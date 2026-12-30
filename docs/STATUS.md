# Status

The pilot is being built from `docs/PLAN.md`. Phases 1 to 5 of 6 are done.

## Built

- `backend/`: FastAPI on SQLite. `uv run -m backend.seed` rebuilds the database (`backend/undercover.db`, or the path in `UNDERCOVER_DB`) from `data/`, with all 25 claims waiting; the backend also seeds on its first start. Read operations: `list_claims`, `get_claim`, `get_policy`, `get_customer` (name and claim history, no contact details) and `list_handlers`, plus `health`.
- The claim workflow: `start_claim` (waiting to in progress), `add_step` and `list_steps` (the agent's work), `decide_claim` (approve, decline or refer; an approval over $1,000 waits for sign-off), `pay_claim` and `sign_off_claim` (a handler signs off, which pays). `pay_claim` refuses with 403 a payout over $1,000 without a sign-off, and any amount other than the approved payout. A decided claim is final until the next seed.
- `get_instructions` serves the agent's instructions (`backend/instructions.md`) followed by the policy wording (`data/policy_wording.md`).
- `agent/`: the UnderCover Agent, LangChain's `create_agent` on OpenRouter with `openai/gpt-6-luna` at low reasoning, or the model in `MODEL_NAME`. The entry point `run(claim_id, thread_id)` fetches the instructions, starts the claim, and records every tool call, tool result and message as a step. Its tools only call the API: `get_claim`, `get_policy`, `get_customer`, `decide_claim` and `pay_claim`.
- `dashboard/`: React and `react-router` in the brand's fonts and colors, with light and dark modes. The queue (`/`) shows a count for each state and every claim with its state, decision and payout, refreshing every two seconds. Each claim's page (`/claims/CLM-1001`) shows the claim in full (story, items, documents), its policy and claim history, the decision with its reasons and policy section, the payment, and the agent's steps, refreshing every second until the claim is decided. An approval over $1,000 shows a handler picker and a Sign off button, which pays it. The instructions page (`/instructions`) shows the agent's instructions, read only.
- `e2e/`: Playwright tests of the queue, a claim's page (the agent's steps arriving, and a sign-off) and the instructions. They start their own freshly seeded backend on port 8010 (database `e2e/undercover.db`) and dashboard on port 5174, so they never touch the `npm run dev` queue.

## Commands

- `npm run dev`: the backend on port 8000 and the dashboard on port 5173
- `uv run -m agent`: work every waiting claim in queue order (needs the backend running)
- `uv run -m agent CLM-1001`: work one claim
- `uv run -m backend.seed`: reset the database from `data/`; a decided claim is final until then
- `npm run check`: every check
