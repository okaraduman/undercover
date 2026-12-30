import sqlite3

from fastapi.testclient import TestClient

from backend import seed
from backend.main import app


def test_seed_counts(tmp_path):
    counts = seed.seed(tmp_path / "test.db")
    assert counts == {"claims": 25, "policies": 50, "customers": 49, "handlers": 3}


def test_queue_is_exactly_the_25_claims(tmp_path):
    path = tmp_path / "test.db"
    seed.seed(path)
    with sqlite3.connect(path) as connection:
        rows = connection.execute(
            "SELECT claim_id, status FROM claims ORDER BY position"
        ).fetchall()
    assert [claim_id for claim_id, _ in rows] == [
        f"CLM-{number}" for number in range(1001, 1026)
    ]
    assert {status for _, status in rows} == {"waiting"}


def test_seed_again_resets_the_queue(tmp_path):
    path = tmp_path / "test.db"
    seed.seed(path)
    with sqlite3.connect(path) as connection:
        connection.execute("UPDATE claims SET status = 'decided'")
    seed.seed(path)
    with sqlite3.connect(path) as connection:
        statuses = connection.execute("SELECT DISTINCT status FROM claims").fetchall()
    assert statuses == [("waiting",)]


def test_main_prints_what_went_in(tmp_path, monkeypatch, capsys):
    monkeypatch.setenv("UNDERCOVER_DB", str(tmp_path / "test.db"))
    seed.main()
    assert (
        capsys.readouterr().out
        == "Seeded 25 claims, 50 policies, 49 customers and 3 handlers\n"
    )


def test_backend_seeds_on_first_start(tmp_path, monkeypatch):
    path = tmp_path / "fresh.db"
    monkeypatch.setenv("UNDERCOVER_DB", str(path))
    with TestClient(app) as client:
        claims = client.get("/api/claims").json()
    assert path.exists()
    assert len(claims) == 25
