"""Work the claims queue: uv run -m agent, or uv run -m agent CLM-1001 for one claim."""

import sys
from collections import Counter
from typing import Any

from agent import main as claim_agent

STATUS_LABELS = {
    "waiting": "waiting",
    "in_progress": "in progress",
    "awaiting_sign_off": "waiting for sign-off",
    "decided": "decided",
}
DECISION_COUNTS = {"approve": "approved", "decline": "declined", "refer": "referred"}
COUNT_ORDER = [*DECISION_COUNTS.values(), "undecided", "failed"]


def waiting_claims() -> list[str]:
    """Return the ids of the waiting claims, in queue order."""
    with claim_agent.backend() as client:
        claims = client.get("/api/claims").raise_for_status().json()
    return [claim["claim_id"] for claim in claims if claim["status"] == "waiting"]


def fetch_claim(claim_id: str) -> dict[str, Any]:
    """Return a claim as the backend has it."""
    with claim_agent.backend() as client:
        return client.get(f"/api/claims/{claim_id}").raise_for_status().json()


def outcome(claim: dict[str, Any]) -> str:
    """Describe where a claim stands after the agent's work."""
    status = STATUS_LABELS[claim["status"]]
    decision = claim["decision"]
    if decision is None:
        return f"{claim['claim_id']}  no decision, {status}"
    paid = f", paid ${claim['payment']['amount']:,.2f}" if claim["payment"] else ""
    return (
        f"{claim['claim_id']}  {decision['decision']} ${decision['payout']:,.2f}, "
        f"{status}{paid}\n  {decision['policy_section']}: {decision['reasons']}"
    )


def work(claim_id: str) -> str:
    """Work one claim, print its outcome and return what it counts as."""
    try:
        claim_agent.run(claim_id, thread_id=claim_id)
        claim = fetch_claim(claim_id)
    except Exception as error:  # one claim's failure doesn't stop the queue
        print(f"{claim_id}  failed ({type(error).__name__}): {error}")
        return "failed"
    print(outcome(claim))
    decision = claim["decision"]
    return DECISION_COUNTS[decision["decision"]] if decision else "undecided"


def main(claim_ids: list[str]) -> int:
    """Work the given claims, or every waiting claim, and return the exit code."""
    claim_ids = claim_ids or waiting_claims()
    if not claim_ids:
        print("No claims are waiting.")
        return 0
    counts = Counter(work(claim_id) for claim_id in claim_ids)
    print("Done: " + ", ".join(f"{counts[c]} {c}" for c in COUNT_ORDER if counts[c]))
    return 1 if counts["failed"] else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
