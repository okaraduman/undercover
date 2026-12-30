"""The UnderCover backend."""

import json
import sqlite3
from collections.abc import AsyncIterator
from contextlib import asynccontextmanager
from typing import Annotated

from fastapi import Depends, FastAPI, HTTPException

from backend import db, seed
from backend.models import (
    Claim,
    ClaimSummary,
    Customer,
    Decision,
    Handler,
    Payment,
    Policy,
    SignOff,
)


@asynccontextmanager
async def lifespan(_: FastAPI) -> AsyncIterator[None]:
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
