"""Auth + multi-user isolation tests."""
from fastapi.testclient import TestClient


def _register(client: TestClient, email: str) -> str:
    resp = client.post("/api/v1/auth/register", json={"email": email, "password": "secret123", "full_name": email})
    assert resp.status_code == 201, resp.text
    return resp.json()["access_token"]


def test_register_login_me(client: TestClient):
    _register(client, "alice@example.com")
    resp = client.post("/api/v1/auth/login", json={"email": "alice@example.com", "password": "secret123"})
    assert resp.status_code == 200
    token = resp.json()["access_token"]
    me = client.get("/api/v1/auth/me", headers={"Authorization": f"Bearer {token}"})
    assert me.status_code == 200
    assert me.json()["email"] == "alice@example.com"


def test_duplicate_register_blocked(client: TestClient):
    _register(client, "bob@example.com")
    resp = client.post("/api/v1/auth/register", json={"email": "bob@example.com", "password": "secret123"})
    assert resp.status_code == 409


def test_user_isolation_on_transactions(client: TestClient):
    alice = _register(client, "alice2@example.com")
    bob = _register(client, "bob2@example.com")

    # Alice creates one transaction.
    r = client.post(
        "/api/v1/transactions",
        headers={"Authorization": f"Bearer {alice}"},
        json={
            "transaction_date": "2024-01-01",
            "description": "Alice secret tx",
            "amount": 999.0,
            "transaction_type": "expense",
            "category": "Other",
        },
    )
    assert r.status_code == 201, r.text

    # Bob's list must be empty.
    bob_list = client.get("/api/v1/transactions", headers={"Authorization": f"Bearer {bob}"})
    assert bob_list.status_code == 200
    assert bob_list.json()["total"] == 0

    # Alice's list has exactly one transaction.
    alice_list = client.get("/api/v1/transactions", headers={"Authorization": f"Bearer {alice}"})
    assert alice_list.json()["total"] == 1


def test_missing_token_returns_401(client: TestClient):
    resp = client.get("/api/v1/transactions")
    assert resp.status_code == 401
