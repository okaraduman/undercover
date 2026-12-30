import sqlite3

from agent import main
from agent.__main__ import main as work
from agent.tests.stubs import approves_1001
from backend import db


def test_one_claim(client, monkeypatch, capsys):
    monkeypatch.setattr(main, "model", approves_1001)
    assert work(["CLM-1001"]) == 0
    assert capsys.readouterr().out == (
        "CLM-1001  approve $420.00, decided, paid $420.00\n"
        "  3. Trip Delay: The crew problem delayed the flight home overnight.\n"
    )


def test_a_claim_that_is_not_waiting(client, capsys):
    client.post("/api/claims/CLM-1001/start")
    assert work(["CLM-1001"]) == 1
    assert (
        capsys.readouterr().out
        == "CLM-1001  Claim CLM-1001 is in progress, not waiting.\n"
    )


def test_the_queue_works_waiting_claims_in_order(client, monkeypatch, capsys):
    client.post("/api/claims/CLM-1003/start")
    worked = []

    def start_only(claim_id, thread_id):
        worked.append(claim_id)
        client.post(f"/api/claims/{claim_id}/start")
        return ""

    monkeypatch.setattr(main, "run", start_only)
    assert work([]) == 0
    assert worked == [f"CLM-{number}" for number in range(1001, 1026) if number != 1003]
    lines = capsys.readouterr().out.splitlines()
    assert lines[0] == "CLM-1001  no decision, in progress"
    assert len(lines) == 24


def test_no_claims_waiting(client, capsys):
    with sqlite3.connect(db.path()) as connection:
        connection.execute("UPDATE claims SET status = 'decided'")
    assert work([]) == 0
    assert capsys.readouterr().out == "No claims are waiting.\n"
