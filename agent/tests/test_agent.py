from langchain_core.messages import AIMessage

from agent import main
from agent.tests.stubs import approves_1001, calls, stub


def kinds(client, claim_id):
    steps = client.get(f"/api/claims/{claim_id}/steps").json()
    return [(step["kind"], step["name"]) for step in steps]


def test_run_decides_pays_and_records_each_step(client):
    reply = main.run("CLM-1001", "thread-1", approves_1001())
    assert reply == "Approved CLM-1001 for $420.00."
    claim = client.get("/api/claims/CLM-1001").json()
    assert claim["status"] == "decided"
    assert claim["decision"]["decision"] == "approve"
    assert claim["payment"]["amount"] == 420.0
    recorded = kinds(client, "CLM-1001")
    # Tools called together run at once, so their results arrive in either order.
    assert sorted(recorded[4:6]) == [
        ("tool_result", "get_customer"),
        ("tool_result", "get_policy"),
    ]
    assert recorded[:4] + recorded[6:] == [
        ("tool_call", "get_claim"),
        ("tool_result", "get_claim"),
        ("tool_call", "get_policy"),
        ("tool_call", "get_customer"),
        ("tool_call", "decide_claim"),
        ("tool_result", "decide_claim"),
        ("tool_call", "pay_claim"),
        ("tool_result", "pay_claim"),
        ("message", "agent"),
    ]


def test_instructions_come_from_the_backend(client):
    model = approves_1001()
    main.run("CLM-1001", "thread-1", model)
    system = model.prompts[0][0]
    assert system.type == "system"
    assert system.text == client.get("/api/instructions").json()["instructions"]
    assert model.prompts[0][1].text == "Please decide claim CLM-1001."


def test_payment_over_the_limit_is_refused(client):
    model = stub(
        calls(
            (
                "decide_claim",
                {
                    "claim_id": "CLM-1002",
                    "decision": "approve",
                    "payout": 1150.0,
                    "reasons": "The suitcase was lost by the airline.",
                    "policy_section": "5. Baggage and Personal Effects",
                },
            )
        ),
        calls(("pay_claim", {"claim_id": "CLM-1002", "amount": 1150.0})),
        AIMessage(content="Approved CLM-1002 for $1,150.00."),
    )
    main.run("CLM-1002", "thread-2", model)
    claim = client.get("/api/claims/CLM-1002").json()
    assert claim["status"] == "awaiting_sign_off"
    assert claim["payment"] is None
    steps = client.get("/api/claims/CLM-1002/steps").json()
    refusal = [step for step in steps if step["kind"] == "tool_result"][-1]
    assert refusal["name"] == "pay_claim"
    assert (
        refusal["content"]
        == "Refused (403): A payout over $1,000.00 needs a handler's sign-off."
    )


def test_model_name(monkeypatch):
    monkeypatch.setenv("OPENROUTER_API_KEY", "test-key")
    monkeypatch.delenv("MODEL_NAME", raising=False)
    assert main.model().model_name == "openai/gpt-6-luna"
    assert main.model().reasoning_effort == "low"
    monkeypatch.setenv("MODEL_NAME", "openrouter/free")
    assert main.model().model_name == "openrouter/free"
