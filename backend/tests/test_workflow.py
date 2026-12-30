import sqlite3

import pytest

from backend import db


def decide(client, claim_id, decision, payout):
    return client.post(
        f"/api/claims/{claim_id}/decision",
        json={
            "decision": decision,
            "payout": payout,
            "reasons": "The reasons for the decision.",
            "policy_section": "3. Trip Delay",
        },
    )


def pay(client, claim_id, amount):
    return client.post(f"/api/claims/{claim_id}/payment", json={"amount": amount})


def sign_off(client, claim_id, handler_id):
    return client.post(
        f"/api/claims/{claim_id}/sign-off", json={"handler_id": handler_id}
    )


@pytest.fixture
def started(client):
    """Start CLM-1001 and CLM-1002."""
    for claim_id in ("CLM-1001", "CLM-1002"):
        client.post(f"/api/claims/{claim_id}/start")
    return client


def test_start_claim(client):
    response = client.post("/api/claims/CLM-1001/start")
    assert response.json()["status"] == "in_progress"
    again = client.post("/api/claims/CLM-1001/start")
    assert again.status_code == 409
    assert again.json()["detail"] == "Claim CLM-1001 is in progress, not waiting."


def test_start_unknown_claim(client):
    assert client.post("/api/claims/CLM-9999/start").status_code == 404


def test_decide_a_waiting_claim(client):
    response = decide(client, "CLM-1001", "approve", 420)
    assert response.status_code == 409
    assert response.json()["detail"] == "Claim CLM-1001 is waiting, not in progress."


def test_steps(started):
    for kind, name in (("tool_call", "get_claim"), ("tool_result", "get_claim")):
        response = started.post(
            "/api/claims/CLM-1001/steps",
            json={"kind": kind, "name": name, "content": "{}"},
        )
        assert response.status_code == 200
    steps = started.get("/api/claims/CLM-1001/steps").json()
    assert [step["kind"] for step in steps] == ["tool_call", "tool_result"]
    assert steps[0]["step_id"] < steps[1]["step_id"]


def test_steps_unknown_claim(client):
    step = {"kind": "message", "name": "agent", "content": "Hello"}
    assert client.post("/api/claims/CLM-9999/steps", json=step).status_code == 404
    assert client.get("/api/claims/CLM-9999/steps").status_code == 404


def test_approve_and_pay(started):
    claim = decide(started, "CLM-1001", "approve", 420).json()
    assert claim["status"] == "decided"
    assert claim["decision"]["payout"] == 420.0
    paid = pay(started, "CLM-1001", 420).json()
    assert paid["payment"]["amount"] == 420.0
    again = pay(started, "CLM-1001", 420)
    assert again.status_code == 409
    assert again.json()["detail"] == "Claim CLM-1001 is already paid."


def test_pay_the_wrong_amount(started):
    decide(started, "CLM-1001", "approve", 420)
    response = pay(started, "CLM-1001", 400)
    assert response.status_code == 409
    assert response.json()["detail"] == "The approved payout is $420.00, not $400.00."
    assert started.get("/api/claims/CLM-1001").json()["payment"] is None


def test_decline_has_no_payout(started):
    response = decide(started, "CLM-1001", "decline", 100)
    assert response.status_code == 422
    claim = decide(started, "CLM-1001", "decline", 0).json()
    assert claim["status"] == "decided"
    refused = pay(started, "CLM-1001", 100)
    assert refused.status_code == 409
    assert refused.json()["detail"] == "Claim CLM-1001 has no approval to pay."


def test_approve_needs_a_payout(started):
    response = decide(started, "CLM-1001", "approve", 0)
    assert response.status_code == 422
    assert response.json()["detail"] == "An approval has a payout above $0.00."
    assert started.get("/api/claims/CLM-1001").json()["status"] == "in_progress"


def test_refer(started):
    claim = decide(started, "CLM-1001", "refer", 0).json()
    assert claim["status"] == "decided"
    assert claim["decision"]["decision"] == "refer"
    assert claim["decision"]["payout"] == 0.0


def test_payment_over_the_limit_needs_a_sign_off(started):
    claim = decide(started, "CLM-1002", "approve", 1150).json()
    assert claim["status"] == "awaiting_sign_off"
    response = pay(started, "CLM-1002", 1150)
    assert response.status_code == 403
    assert (
        response.json()["detail"]
        == "A payout over $1,000.00 needs a handler's sign-off."
    )
    assert started.get("/api/claims/CLM-1002").json()["payment"] is None


def test_exactly_the_limit_pays_straight_away(started):
    assert decide(started, "CLM-1002", "approve", 1000).json()["status"] == "decided"
    assert pay(started, "CLM-1002", 1000).json()["payment"]["amount"] == 1000.0


def test_sign_off_pays(started):
    decide(started, "CLM-1002", "approve", 1150)
    claim = sign_off(started, "CLM-1002", "HND-01").json()
    assert claim["status"] == "decided"
    assert claim["payment"]["amount"] == 1150.0
    assert claim["sign_off"]["handler_name"] == "Dana Whitfield"
    assert pay(started, "CLM-1002", 1150).status_code == 409


def test_sign_off_refusals(started):
    decide(started, "CLM-1001", "approve", 420)
    response = sign_off(started, "CLM-1001", "HND-01")
    assert response.status_code == 409
    assert (
        response.json()["detail"]
        == "Claim CLM-1001 is decided, not waiting for sign-off."
    )
    decide(started, "CLM-1002", "approve", 1150)
    unknown = sign_off(started, "CLM-1002", "HND-99")
    assert unknown.status_code == 404
    assert unknown.json()["detail"] == "Handler HND-99 not found."


def test_sign_off_needs_a_handler_who_can_approve_over_the_limit(started):
    with sqlite3.connect(db.path()) as connection:
        connection.execute(
            "UPDATE handlers SET can_approve_over_limit = 0 WHERE handler_id = 'HND-03'"
        )
    decide(started, "CLM-1002", "approve", 1150)
    response = sign_off(started, "CLM-1002", "HND-03")
    assert response.status_code == 403
    assert (
        response.json()["detail"]
        == "Priya Raman can't sign off payouts over the limit."
    )


def test_a_decided_claim_is_final(started):
    decide(started, "CLM-1001", "decline", 0)
    response = decide(started, "CLM-1001", "approve", 420)
    assert response.status_code == 409


def test_queue_shows_decisions(started):
    decide(started, "CLM-1001", "approve", 420)
    decide(started, "CLM-1002", "approve", 1150)
    claims = {claim["claim_id"]: claim for claim in started.get("/api/claims").json()}
    assert claims["CLM-1001"]["status"] == "decided"
    assert claims["CLM-1001"]["payout"] == 420.0
    assert claims["CLM-1002"]["status"] == "awaiting_sign_off"
    assert claims["CLM-1002"]["decision"] == "approve"
    assert claims["CLM-1003"]["status"] == "waiting"
