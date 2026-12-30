"""Reset the database from data/: uv run -m backend.seed"""

import json
import sqlite3
from pathlib import Path
from typing import Any

from backend import db

DATA = Path(__file__).parent.parent / "data"


def load(name: str) -> list[dict[str, Any]]:
    """Read one of the JSON files in data/."""
    return json.loads((DATA / f"{name}.json").read_text(encoding="utf-8"))


def encode(record: dict[str, Any]) -> dict[str, Any]:
    """Store nested values as JSON text."""
    return {
        key: json.dumps(value) if isinstance(value, dict | list) else value
        for key, value in record.items()
    }


def seed(path: Path) -> dict[str, int]:
    """Rebuild the database at path from data/, with every claim waiting."""
    customers = [encode(customer) for customer in load("customers")]
    policies = [encode(policy) for policy in load("policies")]
    handlers = load("handlers")
    claims = [
        encode(claim) | {"position": position, "status": "waiting"}
        for position, claim in enumerate(load("claims"), start=1)
    ]
    connection = sqlite3.connect(path)
    with connection:
        connection.executescript(db.SCHEMA)
        connection.executemany(
            "INSERT INTO customers VALUES (:customer_id, :name, :email, :phone,"
            " :date_of_birth, :address, :customer_since, :previous_claims)",
            customers,
        )
        connection.executemany(
            "INSERT INTO policies VALUES (:policy_id, :customer_id, :plan, :add_ons,"
            " :purchased_on, :sold_through, :trip, :travelers, :status)",
            policies,
        )
        connection.executemany(
            "INSERT INTO handlers VALUES (:handler_id, :name, :role, :email,"
            " :can_approve_over_limit)",
            handlers,
        )
        connection.executemany(
            "INSERT INTO claims VALUES (:claim_id, :position, :policy_id, :customer_id,"
            " :claim_type, :submitted_on, :incident_date, :incident_location, :summary,"
            " :story, :items, :amount_claimed, :documents, :status)",
            claims,
        )
    connection.close()
    return {
        "claims": len(claims),
        "policies": len(policies),
        "customers": len(customers),
        "handlers": len(handlers),
    }


def main() -> None:
    """Seed the database and say what went in."""
    counts = seed(db.path())
    print(
        f"Seeded {counts['claims']} claims, {counts['policies']} policies,"
        f" {counts['customers']} customers and {counts['handlers']} handlers"
    )


if __name__ == "__main__":
    main()
