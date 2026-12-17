from tests.test_business_api import create_test_client


def test_bi_catalog_and_datasets_are_honest() -> None:
    with create_test_client() as client:
        reports = client.get("/api/v1/bi/reports")
        detail = client.get("/api/v1/bi/reports/executive-overview")
        missing = client.get("/api/v1/bi/reports/not-a-report")
        datasets = client.get("/api/v1/bi/datasets")

    assert reports.status_code == 200
    assert len(reports.json()) == 5
    assert all(report["status"] == "configuration_required" for report in reports.json())
    assert detail.status_code == 200
    assert detail.json()["power_bi_url"] is None
    assert missing.status_code == 404
    assert datasets.status_code == 200
    assert {item["dataset_name"] for item in datasets.json()} >= {
        "bi_v_programme_performance",
        "bi_v_beneficiary_participation",
        "bi_v_financial_performance",
        "bi_v_quality_summary",
    }


def test_bi_metrics_are_database_derived() -> None:
    with create_test_client() as client:
        response = client.get("/api/v1/bi/metrics/summary")

    assert response.status_code == 200
    assert response.json() == {
        "total_programmes": 0,
        "total_beneficiaries": 0,
        "total_participation": 0,
        "total_target": 0,
        "total_actual": 0,
        "achievement_percentage": None,
        "total_budget": 0,
        "actual_expenditure": 0,
        "remaining_budget": 0,
        "budget_utilisation_percentage": None,
        "overall_data_quality_score": None,
        "total_datasets": 0,
        "failed_validation_checks": 0,
        "open_quality_issues": 0,
        "rejected_records": 0,
        "data_quality_pass_rate": None,
        "financial_data_available": False,
    }


def test_bi_refresh_status_does_not_claim_power_bi_success() -> None:
    with create_test_client() as client:
        status = client.get("/api/v1/bi/refresh/status")
        history = client.get("/api/v1/bi/refresh/history")
        trigger = client.post("/api/v1/bi/refresh/trigger")

    assert status.status_code == 200
    assert status.json()["status"] == "not_configured"
    assert status.json()["power_bi_service_configured"] is False
    assert status.json()["last_successful_power_bi_refresh_at"] is None
    assert history.status_code == 200
    assert history.json()["power_bi_refresh_history"] == []
    assert history.json()["warehouse_load_history"] == []
    assert trigger.status_code == 503
    assert "not configured" in trigger.json()["detail"]
