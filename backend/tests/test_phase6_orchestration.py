from app.core.config import Settings
from tests.test_business_api import create_test_client


class FakeAirflowResponse:
    def __init__(self, payload: dict) -> None:
        self.payload = payload

    def raise_for_status(self) -> None:
        return None

    def json(self) -> dict:
        return self.payload


def test_orchestration_reports_unavailable_without_airflow_configuration() -> None:
    with create_test_client(
        Settings(_env_file=None, database_url="sqlite+pysqlite:///:memory:")
    ) as client:
        summary = client.get("/api/v1/orchestration/monitoring/summary")
        dags = client.get("/api/v1/orchestration/dags")

    assert summary.status_code == 200
    assert summary.json()["available"] is False
    assert dags.status_code == 503


def test_orchestration_token_protects_routes() -> None:
    with create_test_client(
        Settings(
            _env_file=None,
            database_url="sqlite+pysqlite:///:memory:",
            orchestration_token="test-token",
        )
    ) as client:
        missing = client.get(
            "/api/v1/orchestration/monitoring/summary",
            headers={"Authorization": ""},
        )
        invalid = client.get(
            "/api/v1/orchestration/monitoring/summary",
            headers={"X-Orchestration-Token": "wrong"},
        )

    assert missing.status_code == 401
    assert invalid.status_code == 403


def test_trigger_creates_correlation_record(monkeypatch) -> None:
    with create_test_client(
        Settings(
            _env_file=None,
            database_url="sqlite+pysqlite:///:memory:",
            airflow_base_url="http://airflow",
        )
    ) as client:
        def fake_request(*args, **kwargs):
            assert args[0] == "POST"
            assert args[1].endswith("/api/v1/dags/impactflow_complete_pipeline/dagRuns")
            return FakeAirflowResponse({"dag_run_id": "manual__test", "state": "queued"})

        monkeypatch.setattr("app.orchestration.httpx.request", fake_request)
        response = client.post(
            "/api/v1/orchestration/dags/impactflow_complete_pipeline/trigger",
            json={"conf": {}},
        )

    assert response.status_code == 201
    assert response.json()["orchestration_run"]["airflow_run_id"] == "manual__test"
