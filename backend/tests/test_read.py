from backend.main import INSTRUCTIONS, PAYOUT_LIMIT


def test_list_claims(client):
    claims = client.get("/api/claims").json()
    assert len(claims) == 25
    assert claims[0]["claim_id"] == "CLM-1001"
    assert claims[-1]["claim_id"] == "CLM-1025"
    assert {claim["status"] for claim in claims} == {"waiting"}
    assert {claim["decision"] for claim in claims} == {None}
    assert claims[0]["customer_name"] == "Maya Patel"


def test_get_claim(client):
    claim = client.get("/api/claims/CLM-1001").json()
    assert claim["story"].startswith("My flight home from Rome")
    assert len(claim["items"]) == 3
    assert len(claim["documents"]) == 4
    assert claim["amount_claimed"] == 420.0
    assert claim["status"] == "waiting"
    assert claim["decision"] is None
    assert claim["sign_off"] is None
    assert claim["payment"] is None


def test_get_claim_not_found(client):
    response = client.get("/api/claims/CLM-9999")
    assert response.status_code == 404
    assert response.json()["detail"] == "Claim CLM-9999 not found."


def test_get_policy(client):
    policy = client.get("/api/policies/POL-2001").json()
    assert policy["plan"] == "premium"
    assert policy["trip"] == {
        "destination": "Rome, Italy",
        "departs_on": "2026-06-10",
        "returns_on": "2026-06-18",
        "trip_cost": 3100.0,
    }
    assert policy["travelers"] == ["Maya Patel"]


def test_get_policy_not_found(client):
    assert client.get("/api/policies/POL-9999").status_code == 404


def test_get_customer_leaves_out_contact_details(client):
    customer = client.get("/api/customers/CUS-3001").json()
    assert customer["name"] == "Maya Patel"
    assert [claim["claim_id"] for claim in customer["previous_claims"]] == ["CLM-0412"]
    assert set(customer) == {
        "customer_id",
        "name",
        "customer_since",
        "previous_claims",
    }


def test_get_customer_not_found(client):
    assert client.get("/api/customers/CUS-9999").status_code == 404


def test_list_handlers(client):
    names = [handler["name"] for handler in client.get("/api/handlers").json()]
    assert names == ["Dana Whitfield", "Marcus Oyelaran", "Priya Raman"]


def test_get_instructions(client):
    instructions = client.get("/api/instructions").json()["instructions"]
    assert instructions.startswith("# The UnderCover Agent")
    assert "# UnderCover Travel Insurance: Policy Wording" in instructions
    assert instructions.rstrip().endswith(
        "a person named as a traveler on your policy record."
    )


def test_the_payout_limit_is_left_to_the_backend():
    assert f"{PAYOUT_LIMIT:,.0f}" not in INSTRUCTIONS.read_text(encoding="utf-8")
