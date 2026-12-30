"""Work the claims queue: uv run -m agent, or uv run -m agent CLM-1001 for one claim."""

import sys

from agent import main as claim_agent

STATUS_LABELS = {
    "waiting": "waiting",
    "in_progress": "in progress",
    "awaiting_sign_off": "waiting for sign-off",
    "decided": "decided",
}


def waiting_claims() -> list[str]:
    """Return the ids of the waiting claims, in queue order."""
    with claim_agent.backend() as client:
        claims = client.get("/api/claims").raise_for_status().json()
    return [claim["claim_id"] for claim in claims if claim["status"] == "waiting"]


def outcome(claim_id: str) -> str:
    """Describe where a claim stands after the agent's work."""
    with claim_agent.backend() as client:
        claim = client.get(f"/api/claims/{claim_id}").raise_for_status().json()
    status = STATUS_LABELS[claim["status"]]
    decision = claim["decision"]
    if decision is None:
        return f"{claim_id}  no decision, {status}"
    paid = f", paid ${claim['payment']['amount']:,.2f}" if claim["payment"] else ""
    return (
        f"{claim_id}  {decision['decision']} ${decision['payout']:,.2f}, {status}{paid}"
        f"\n  {decision['policy_section']}: {decision['reasons']}"
    )


def main(claim_ids: list[str]) -> int:
    """Work the given claims, or every waiting claim, and return the exit code."""
    claim_ids = claim_ids or waiting_claims()
    if not claim_ids:
        print("No claims are waiting.")
    for claim_id in claim_ids:
        try:
            claim_agent.run(claim_id, thread_id=claim_id)
        except claim_agent.Refused as refusal:
            print(f"{claim_id}  {refusal}")
            return 1
        print(outcome(claim_id))
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
