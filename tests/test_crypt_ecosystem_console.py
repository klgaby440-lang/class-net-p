import json
import pytest
from fastapi.testclient import TestClient

import main


@pytest.fixture
def ecosystem_console(monkeypatch):
    monkeypatch.setattr(main, "CRYPT_CONSOLE_ADMIN_KEY", "ci-global-crypt-console-key")
    monkeypatch.setattr(main, "ADMIN_API_KEY", "")
    monkeypatch.setattr(main, "THINK_CONSOLE_API_URL", "")
    monkeypatch.setattr(main, "THINK_CONSOLE_SERVICE_TOKEN", "")
    monkeypatch.setattr(main, "LLINK_CONSOLE_API_URL", "")
    monkeypatch.setattr(main, "LLINK_CONSOLE_SERVICE_TOKEN", "")
    monkeypatch.setattr(main, "MANAGEINK_CONSOLE_API_URL", "")
    monkeypatch.setattr(main, "MANAGEINK_CONSOLE_SERVICE_TOKEN", "")
    with TestClient(main.app) as client:
        login = client.post(
            "/api/crypt-console/login",
            json={"admin_key": "ci-global-crypt-console-key"},
        )
        assert login.status_code == 200, login.text
        yield client, {"Authorization": "Bearer " + login.json()["token"]}


def test_global_crypt_console_uses_a_separate_admin_key(ecosystem_console):
    client, headers = ecosystem_console
    assert headers["Authorization"].startswith("Bearer ")


def test_global_ecosystem_dashboard_reports_all_four_products_and_classink_modules(ecosystem_console):
    client, headers = ecosystem_console
    response = client.get("/api/crypt-console/ecosystem", headers=headers)
    assert response.status_code == 200, response.text
    apps = response.json()["data"]["apps"]
    assert [row["name"] for row in apps] == ["Llink", "Think", "ManageInk", "ClassInk"]
    by_name = {row["name"]: row for row in apps}
    assert by_name["ClassInk"]["status"] == "online"
    assert by_name["ClassInk"]["management"] == "connected"
    assert set(by_name["ClassInk"]["metrics"]["modules"]) == {"primeink", "classink", "suivi", "manager"}
    assert by_name["Think"]["status"] == "not_configured"
    assert by_name["Llink"]["status"] == "not_configured"
    assert by_name["ManageInk"]["status"] == "not_configured"


def test_global_ecosystem_includes_anonymized_manageink_commercial_aggregates(ecosystem_console, monkeypatch):
    client, headers = ecosystem_console
    monkeypatch.setattr(main, "_manageink_console_overview", lambda: {
        "status": "ok",
        "generated_at": "2026-12-08T10:00:00Z",
        "stores_active": 4,
        "unique_active_users": 17,
        "unique_products": 9,
        "sales_count_total": 12,
        "purchase_count_total": 3,
        "commercial_by_currency": {"CDF": {"sales_count": 12, "sales_amount": 98000}},
        "products": [{"name": "Peinture", "currency": "CDF"}],
        "privacy": "No shop or owner identifiers.",
    })
    response = client.get("/api/crypt-console/ecosystem", headers=headers)
    assert response.status_code == 200, response.text
    row = next(item for item in response.json()["data"]["apps"] if item["name"] == "ManageInk")
    assert row["status"] == "online"
    assert row["management"] == "connected"
    assert row["metrics"]["sales_count_total"] == 12
    assert row["metrics"]["commercial_by_currency"]["CDF"]["sales_amount"] == 98000
    assert "products" not in row["metrics"]
    assert "store_id" not in json.dumps(row)


def test_crypt_console_identity_lookup_fails_closed_without_think_service_token(ecosystem_console, monkeypatch):
    client, headers = ecosystem_console
    monkeypatch.setattr(main, "THINK_CONSOLE_API_URL", "https://think.example.test")
    response = client.get(
        "/api/crypt-console/identities?query=INK_ABCDEFGHJKLMNPQ",
        headers=headers,
    )
    assert response.status_code == 503
    assert "jeton" in response.json()["detail"].lower()


def test_manageink_console_requires_authenticated_admin_and_calls_private_aggregate_endpoint(ecosystem_console, monkeypatch):
    import httpx
    client, headers = ecosystem_console
    monkeypatch.setattr(main, "MANAGEINK_CONSOLE_API_URL", "https://manageink.example.test")
    monkeypatch.setattr(main, "MANAGEINK_CONSOLE_SERVICE_TOKEN", "ci-manageink-console-token-0123456789abcdef")
    captured = {}

    class FakeResponse:
        status_code = 200
        def json(self):
            return {
                "status": "ok",
                "stores_active": 4,
                "unique_active_users": 17,
                "unique_products": 9,
                "products": [{"name":"Peinture","currency":"CDF","shops_count":2,"quantity_total":30,
                    "purchase_price_min":10,"purchase_price_max":12,"purchase_price_average":11,
                    "sale_price_min":15,"sale_price_max":18,"sale_price_average":16.5,"low_stock_records":0}],
                "privacy": "no store or owner identifiers",
            }

    class FakeClient:
        def __init__(self, *args, **kwargs): pass
        def __enter__(self): return self
        def __exit__(self, *_args): return False
        def get(self, url, headers=None):
            captured["url"], captured["headers"] = url, headers
            return FakeResponse()

    monkeypatch.setattr(httpx, "Client", FakeClient)
    response = client.get("/api/crypt-console/manageink/overview", headers=headers)
    assert response.status_code == 200, response.text
    result = response.json()["data"]
    assert result["stores_active"] == 4
    assert result["products"][0]["name"] == "Peinture"
    assert "store_id" not in result
    assert captured["url"].endswith("/api/platform/console/overview")
    assert captured["headers"]["X-ManageInk-Platform-Key"] == "ci-manageink-console-token-0123456789abcdef"

    forbidden = client.get("/api/crypt-console/manageink/overview")
    assert forbidden.status_code in (401, 403)


def test_crypt_noop_wake_route_does_not_require_database_or_auth(ecosystem_console):
    client, _headers = ecosystem_console
    response = client.get("/api/wake")
    assert response.status_code == 204
