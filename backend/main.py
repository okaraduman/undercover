"""The UnderCover backend."""

import json
import sqlite3
from collections.abc import AsyncGenerator
from contextlib import asynccontextmanager
from datetime import UTC, datetime
from pathlib import Path
from typing import Annotated

from fastapi import Depends, FastAPI, HTTPException

from backend import db, seed
from backend.models import (
    Claim,
    ClaimSummary,
    Customer,
    Decision,
    DecisionIn,
    Handler,
    Instructions,
    Payment,
    PaymentIn,
    Policy,
    SignOff,
    SignOffIn,
    Status,
    Step,
    StepIn,
)

COMPANY = json.loads((seed.DATA / "company.json").read_text(encoding="utf-8"))
PAYOUT_LIMIT: float = COMPANY["payout_approval_limit"]
INSTRUCTIONS = Path(__file__).parent / "instructions.md"
POLICY_WORDING = seed.DATA / "policy_wording.md"

STATUS_LABELS: dict[Status, str] = {
    "waiting": "waiting",
    "in_progress": "in progress",
    "awaiting_sign_off": "waiting for sign-off",
    "decided": "decided",
}


@asynccontextmanager
async def lifespan(_: FastAPI) -> AsyncGenerator[None]:
    """Seed the database the first time the backend starts."""
    if not db.path().exists():
        seed.seed(db.path())
    yield


app = FastAPI(title="UnderCover", lifespan=lifespan)

Db = Annotated[sqlite3.Connection, Depends(db.get_db)]


def fetch_claim(connection: sqlite3.Connection, claim_id: str) -> sqlite3.Row:
    """Return a claim's row, or 404 if there's no such claim."""
    row = connection.execute(
        "SELECT claims.*, customers.name AS customer_name FROM claims"
        " JOIN customers USING (customer_id) WHERE claim_id = ?",
        (claim_id,),
    ).fetchone()
    if row is None:
        raise HTTPException(404, f"Claim {claim_id} not found.")
    return row


def move(
    connection: sqlite3.Connection, claim_id: str, old: Status, new: Status
) -> None:
    """Move a claim between states, or refuse with 409 if it isn't in the old one."""
    status = fetch_claim(connection, claim_id)["status"]
    moved = connection.execute(
        "UPDATE claims SET status = ? WHERE claim_id = ? AND status = ?",
        (new, claim_id, old),
    ).rowcount
    if not moved:
        raise HTTPException(
            409,
            f"Claim {claim_id} is {STATUS_LABELS[status]}, not {STATUS_LABELS[old]}.",
        )


def now() -> str:
    """Return the time now in UTC, to the second."""
    return datetime.now(UTC).isoformat(timespec="seconds")


def dollars(amount: float) -> str:
    """Format an amount as US dollars, such as $1,250.00."""
    return f"${amount:,.2f}"


@app.get("/api/health", operation_id="health")
def health() -> dict[str, str]:
    """Check that the backend is running."""
    return {"status": "ok"}


@app.get("/api/claims", operation_id="list_claims")
def list_claims(connection: Db) -> list[ClaimSummary]:
    """List the claims queue in order, with each claim's state and decision."""
    rows = connection.execute(
        "SELECT claims.*, customers.name AS customer_name, decision, payout"
        " FROM claims JOIN customers USING (customer_id)"
        " LEFT JOIN decisions USING (claim_id) ORDER BY position"
    ).fetchall()
    return [ClaimSummary.model_validate(dict(row)) for row in rows]


@app.get("/api/claims/{claim_id}", operation_id="get_claim")
def get_claim(claim_id: str, connection: Db) -> Claim:
    """Get one claim in full, with its decision, sign-off and payment."""
    row = dict(fetch_claim(connection, claim_id))
    decision = connection.execute(
        "SELECT * FROM decisions WHERE claim_id = ?", (claim_id,)
    ).fetchone()
    sign_off = connection.execute(
        "SELECT handler_id, name AS handler_name, signed_off_at FROM sign_offs"
        " JOIN handlers USING (handler_id) WHERE claim_id = ?",
        (claim_id,),
    ).fetchone()
    payment = connection.execute(
        "SELECT * FROM payments WHERE claim_id = ?", (claim_id,)
    ).fetchone()
    return Claim.model_validate(
        row
        | {
            "items": json.loads(row["items"]),
            "documents": json.loads(row["documents"]),
            "decision": Decision.model_validate(dict(decision)) if decision else None,
            "sign_off": SignOff.model_validate(dict(sign_off)) if sign_off else None,
            "payment": Payment.model_validate(dict(payment)) if payment else None,
        }
    )


@app.get("/api/policies/{policy_id}", operation_id="get_policy")
def get_policy(policy_id: str, connection: Db) -> Policy:
    """Get one policy, with its plan, add-ons, trip and travelers."""
    row = connection.execute(
        "SELECT * FROM policies WHERE policy_id = ?", (policy_id,)
    ).fetchone()
    if row is None:
        raise HTTPException(404, f"Policy {policy_id} not found.")
    return Policy.model_validate(
        dict(row)
        | {key: json.loads(row[key]) for key in ("add_ons", "trip", "travelers")}
    )


@app.get("/api/customers/{customer_id}", operation_id="get_customer")
def get_customer(customer_id: str, connection: Db) -> Customer:
    """Get a customer's name and claim history, without contact details."""
    row = connection.execute(
        "SELECT customer_id, name, customer_since, previous_claims FROM customers"
        " WHERE customer_id = ?",
        (customer_id,),
    ).fetchone()
    if row is None:
        raise HTTPException(404, f"Customer {customer_id} not found.")
    return Customer.model_validate(
        dict(row) | {"previous_claims": json.loads(row["previous_claims"])}
    )


@app.get("/api/handlers", operation_id="list_handlers")
def list_handlers(connection: Db) -> list[Handler]:
    """List the claims handlers."""
    rows = connection.execute(
        "SELECT handler_id, name, role FROM handlers ORDER BY handler_id"
    ).fetchall()
    return [Handler.model_validate(dict(row)) for row in rows]


@app.get("/api/instructions", operation_id="get_instructions")
def get_instructions() -> Instructions:
    """Get the agent's instructions, followed by the policy wording they rely on."""
    return Instructions(
        instructions=INSTRUCTIONS.read_text(encoding="utf-8")
        + "\n"
        + POLICY_WORDING.read_text(encoding="utf-8")
    )


@app.post("/api/claims/{claim_id}/start", operation_id="start_claim")
def start_claim(claim_id: str, connection: Db) -> Claim:
    """Start work on a waiting claim, which moves it to in progress."""
    move(connection, claim_id, "waiting", "in_progress")
    connection.commit()
    return get_claim(claim_id, connection)


@app.post("/api/claims/{claim_id}/steps", operation_id="add_step")
def add_step(claim_id: str, step: StepIn, connection: Db) -> Step:
    """Record one step of the agent's work on a claim."""
    fetch_claim(connection, claim_id)
    created_at = now()
    step_id = connection.execute(
        "INSERT INTO steps (claim_id, kind, name, content, created_at)"
        " VALUES (?, ?, ?, ?, ?)",
        (claim_id, step.kind, step.name, step.content, created_at),
    ).lastrowid
    connection.commit()
    return Step.model_validate(
        step.model_dump() | {"step_id": step_id, "created_at": created_at}
    )


@app.get("/api/claims/{claim_id}/steps", operation_id="list_steps")
def list_steps(claim_id: str, connection: Db) -> list[Step]:
    """List the steps of the agent's work on a claim, in order."""
    fetch_claim(connection, claim_id)
    rows = connection.execute(
        "SELECT * FROM steps WHERE claim_id = ? ORDER BY step_id", (claim_id,)
    ).fetchall()
    return [Step.model_validate(dict(row)) for row in rows]


@app.post("/api/claims/{claim_id}/decision", operation_id="decide_claim")
def decide_claim(claim_id: str, decision: DecisionIn, connection: Db) -> Claim:
    """Approve, decline or refer a claim in progress, with the payout and reasons."""
    payout = round(decision.payout, 2)
    if decision.decision == "approve" and not payout:
        raise HTTPException(422, "An approval has a payout above $0.00.")
    if decision.decision != "approve" and payout:
        raise HTTPException(422, "A decline or a referral has a payout of $0.00.")
    over_limit = decision.decision == "approve" and payout > PAYOUT_LIMIT
    move(
        connection,
        claim_id,
        "in_progress",
        "awaiting_sign_off" if over_limit else "decided",
    )
    connection.execute(
        "INSERT INTO decisions VALUES (?, ?, ?, ?, ?, ?)",
        (
            claim_id,
            decision.decision,
            payout,
            decision.reasons,
            decision.policy_section,
            now(),
        ),
    )
    connection.commit()
    return get_claim(claim_id, connection)


@app.post("/api/claims/{claim_id}/payment", operation_id="pay_claim")
def pay_claim(claim_id: str, payment: PaymentIn, connection: Db) -> Claim:
    """Pay an approved claim its payout; over the limit it needs a sign-off first."""
    claim = get_claim(claim_id, connection)
    amount = round(payment.amount, 2)
    if claim.decision is None or claim.decision.decision != "approve":
        raise HTTPException(409, f"Claim {claim_id} has no approval to pay.")
    if claim.payment:
        raise HTTPException(409, f"Claim {claim_id} is already paid.")
    if amount != claim.decision.payout:
        raise HTTPException(
            409,
            f"The approved payout is {dollars(claim.decision.payout)},"
            f" not {dollars(amount)}.",
        )
    if amount > PAYOUT_LIMIT and claim.sign_off is None:
        raise HTTPException(
            403,
            f"A payout over {dollars(PAYOUT_LIMIT)} needs a handler's sign-off.",
        )
    connection.execute(
        "INSERT INTO payments VALUES (?, ?, ?)", (claim_id, amount, now())
    )
    connection.commit()
    return get_claim(claim_id, connection)


@app.post("/api/claims/{claim_id}/sign-off", operation_id="sign_off_claim")
def sign_off_claim(claim_id: str, sign_off: SignOffIn, connection: Db) -> Claim:
    """Sign off an approval over the limit as a handler, which pays it."""
    handler = connection.execute(
        "SELECT * FROM handlers WHERE handler_id = ?", (sign_off.handler_id,)
    ).fetchone()
    if handler is None:
        raise HTTPException(404, f"Handler {sign_off.handler_id} not found.")
    if not handler["can_approve_over_limit"]:
        raise HTTPException(
            403, f"{handler['name']} can't sign off payouts over the limit."
        )
    move(connection, claim_id, "awaiting_sign_off", "decided")
    signed_off_at = now()
    connection.execute(
        "INSERT INTO sign_offs VALUES (?, ?, ?)",
        (claim_id, sign_off.handler_id, signed_off_at),
    )
    connection.execute(
        "INSERT INTO payments SELECT claim_id, payout, ? FROM decisions"
        " WHERE claim_id = ?",
        (signed_off_at, claim_id),
    )
    connection.commit()
    return get_claim(claim_id, connection)
