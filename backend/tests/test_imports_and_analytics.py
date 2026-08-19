"""End-to-end CSV import + analytics smoke tests."""
import io
from datetime import date, timedelta

from fastapi.testclient import TestClient


def _register_and_token(client: TestClient, email: str) -> str:
    client.post("/api/v1/auth/register", json={"email": email, "password": "secret123", "full_name": email})
    r = client.post("/api/v1/auth/login", json={"email": email, "password": "secret123"})
    return r.json()["access_token"]


def test_csv_import_and_analytics(client: TestClient):
    token = _register_and_token(client, "importer@example.com")

    # Use dates inside the last 30 days so the default analytics window catches them.
    today = date.today()
    d1 = (today - timedelta(days=29)).isoformat()
    d2 = (today - timedelta(days=28)).isoformat()
    d3 = (today - timedelta(days=27)).isoformat()
    d4 = (today - timedelta(days=26)).isoformat()
    d5 = (today - timedelta(days=25)).isoformat()

    csv_content = (
        "Txn Date,Narration,Withdrawal,Deposit\n"
        f"{d1},Swiggy order,420.00,\n"
        f"{d2},Salary credit,,60000.00\n"
        f"{d3},BigBasket,1200.50,\n"
        f"{d4},Uber ride,250.00,\n"
        f"{d5},Salary credit,,60000.00\n"
    ).encode("utf-8")

    # Preview
    preview = client.post(
        "/api/v1/imports/preview",
        files={"file": ("test.csv", io.BytesIO(csv_content), "text/csv")},
    )
    assert preview.status_code == 200, preview.text
    pj = preview.json()
    assert "Txn Date" in pj["columns"]

    # Import with split_withdrawal_deposit mapping
    mapping = {
        "date": "Txn Date",
        "description": "Narration",
        "withdrawal_column": "Withdrawal",
        "deposit_column": "Deposit",
        "type_strategy": "split_withdrawal_deposit",
    }
    import_resp = client.post(
        "/api/v1/imports/csv",
        headers={"Authorization": f"Bearer {token}"},
        files={"file": ("test.csv", io.BytesIO(csv_content), "text/csv")},
        data={"mapping": str(mapping).replace("'", '"')},
    )
    assert import_resp.status_code == 200, import_resp.text
    ij = import_resp.json()
    assert ij["imported"] >= 4
    assert ij["income_total"] == 120000.0
    assert ij["expense_total"] == 1870.5

    # Dashboard should not error
    dash = client.get("/api/v1/dashboard?period=30d", headers={"Authorization": f"Bearer {token}"})
    assert dash.status_code == 200, dash.text
    assert dash.json()["kpi"]["tx_count"] >= 4

    # Analytics category breakdown — use 30d to match the imported date range
    cb = client.get(
        "/api/v1/analytics/category-breakdown?period=30d",
        headers={"Authorization": f"Bearer {token}"},
    )
    assert cb.status_code == 200
    cats = [c["category"] for c in cb.json()["items"]]
    assert "Food & Dining" in cats
