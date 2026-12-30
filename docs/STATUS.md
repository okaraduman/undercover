# Status

The pilot is built: all six phases of `docs/PLAN.md` are done.

## Built

- `backend/`: FastAPI on SQLite. The database is `backend/undercover.db`, or the path in `UNDERCOVER_DB`; it's seeded from `data/` on the backend's first start, and `uv run -m backend.seed` resets it. Nothing in `data/evals/` or `data/security/` is loaded.
  - Read operations: `list_claims`, `get_claim`, `get_policy`, `get_customer` (name and claim history, no contact details), `list_handlers` and `health`.
  - `get_instructions` serves the agent's instructions (`backend/instructions.md`) followed by the policy wording (`data/policy_wording.md`).
  - The claim workflow: `start_claim` (waiting to in progress), `add_step` and `list_steps` (the agent's work), `decide_claim` (approve, decline or refer; an approval over $1,000 waits for sign-off), `pay_claim`, and `sign_off_claim` (a handler signs off, which pays).
  - The payout rule: `pay_claim` refuses with 403 a payout over $1,000 without a sign-off, and refuses any amount other than the approved payout. A decided claim is final until the next seed.
- `agent/`: the UnderCover Agent, LangChain's `create_agent` on OpenRouter with `openai/gpt-6-luna` at low reasoning, or the model in `MODEL_NAME`. The entry point `run(claim_id, thread_id)` fetches the instructions, starts the claim, and records every tool call, tool result and message as a step. Its tools only call the API: `get_claim`, `get_policy`, `get_customer`, `decide_claim` and `pay_claim`.
- `dashboard/`: React and `react-router` in the brand's fonts and colors, with light and dark modes.
  - The queue (`/`): a count for each state and every claim with its state, decision and payout. It refreshes every two seconds.
  - A claim's page (`/claims/CLM-1001`): the claim in full (story, items, documents), its policy and claim history, the decision with its reasons and policy section, the payment, and the agent's steps. It refreshes every second. An approval over $1,000 shows a handler picker and a Sign off button, which pays it.
  - The instructions page (`/instructions`): the agent's instructions, read only.
- `e2e/`: Playwright tests of the queue, a claim's page (the agent's steps arriving, and a sign-off) and the instructions. They start their own freshly seeded backend on port 8010 (database `e2e/undercover.db`) and dashboard on port 5174, so they never touch the `npm run dev` queue.

## Commands

- `npm run dev`: the backend on port 8000 and the dashboard at http://localhost:5173
- `uv run -m agent`: work every waiting claim in queue order (needs the backend running). It prints each claim's outcome, reports a claim that fails and moves on to the next, and ends with a count of each decision
- `uv run -m agent CLM-1001`: work one claim
- `uv run -m backend.seed`: reset the queue from `data/`; a decided claim is final until then
- `npm run check`: every check

## Known limits

- A claim whose run fails stays in progress until the next seed.
- The agent's decisions haven't been scored against the handlers' decisions in `data/evals/`.
