import json
from uuid import UUID

import pandas as pd
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.auth import create_token, hash_password
from app.governance_models import AuditEvent, QualityIssue, QualityRuleRun
from app.models import Dataset, User
from app.quality_engine import aggregate, classify, evaluate_rule
from tests.test_business_api import create_test_client


def _create_user(client, email: str, role: str) -> tuple[UUID, str]:
    with Session(client.app.state.database_engine) as session:
        user = User(
            email=email,
            password_hash=hash_password("temporary-test-password"),
            role=role,
            is_active=True,
        )
        session.add(user)
        session.commit()
        return user.id, create_token(user.id, client.app.state.settings)


def test_quality_engine_dimensions_and_empty_scores() -> None:
    frame = pd.DataFrame({"age": [22, 45, None], "province": ["Gauteng", "gauteng", "Limpopo"]})
    result = evaluate_rule(frame, "range", "age", {"min": 18, "max": 40})

    assert result.evaluated == 2
    assert result.failed == 1
    assert result.failed_indices == [1]
    assert result.pass_rate == 50
    assert aggregate([(result.evaluated, result.failed, "fail")])["score"] == 50
    assert aggregate([(0, 0, "not_applicable")])["score"] is None
    assert classify(None) == "Insufficient data"


def test_rule_configuration_rejects_invalid_thresholds_and_parameters() -> None:
    with create_test_client() as client:
        headers = client.headers
        response = client.post(
            "/api/v1/governance/quality/rules",
            headers=headers,
            json={
                "name": "Bad age rule",
                "dataset_key": "Missing",
                "dimension": "accuracy",
                "rule_type": "range",
                "column_name": "age",
                "params": {"min": 10, "max": 2},
                "warn_threshold": 90,
                "fail_threshold": 98,
            },
        )
    assert response.status_code == 422


def test_viewer_is_denied_admin_actions_and_logout_revokes_token() -> None:
    with create_test_client() as client:
        viewer_id, viewer_token = _create_user(client, "viewer@example.test", "viewer")
        denied = client.post(
            "/api/v1/governance/quality/rules",
            headers={"Authorization": f"Bearer {viewer_token}"},
            json={
                "name": "Rule",
                "dataset_key": "Unknown",
                "dimension": "validity",
                "rule_type": "not_null",
                "column_name": "province",
            },
        )
        assert denied.status_code == 403
        assert (
            client.get(
                "/api/v1/governance/audit-logs",
                headers={"Authorization": f"Bearer {viewer_token}"},
            ).status_code
            == 403
        )
        assert client.post("/api/v1/auth/logout").status_code == 204
        assert client.get("/api/v1/programmes").status_code == 401
        with Session(client.app.state.database_engine) as session:
            assert session.scalar(
                select(AuditEvent).where(AuditEvent.action == "authorization.denied")
            )
        assert viewer_id


def test_configured_hard_failure_is_quarantined_during_etl(tmp_path) -> None:
    with create_test_client() as client:
        settings = client.app.state.settings
        settings.bronze_dir = tmp_path / "bronze"
        settings.silver_dir = tmp_path / "silver"
        settings.gold_dir = tmp_path / "gold"
        settings.quarantine_dir = tmp_path / "quarantine"
        source = client.post(
            "/api/v1/data-sources",
            json={"name": "Synthetic source", "source_type": "CSV"},
        ).json()
        imported = client.post(
            "/api/v1/imports/files",
            data={
                "source_id": source["id"],
                "dataset_name": "Ages",
                "schema_type": "generic",
            },
            files={
                "file": (
                    "ages.csv",
                    b"name,province,age,programme\nA,Gauteng,22,Skills\nB,Limpopo,45,Skills\n",
                    "text/csv",
                )
            },
        )
        assert imported.status_code == 201, imported.text
        rule = client.post(
            "/api/v1/governance/quality/rules",
            json={
                "name": "Approved age range",
                "dataset_key": "Ages",
                "dimension": "accuracy",
                "rule_type": "range",
                "column_name": "age",
                "params": {"min": 18, "max": 40},
                "warn_threshold": 98,
                "fail_threshold": 90,
                "severity": "high",
            },
        )
        assert rule.status_code == 201, rule.text

        processed = client.post(
            "/api/v1/processing/runs",
            json={
                "dataset_import_id": imported.json()["id"],
                "pipeline_name": "standardize_validate",
            },
        )
        assert processed.status_code == 201, processed.text
        assert processed.json()["records_processed"] == 1
        assert processed.json()["records_rejected"] == 1
        quarantined = client.get(
            f"/api/v1/processing/datasets/{imported.json()['id']}/layers/quarantine"
        ).json()["datasets"][0]["records"]
        assert quarantined[0]["age"] == 45
        assert quarantined[0]["_quarantine_reason"] == "Failed configured quality rule(s)."

        with Session(client.app.state.database_engine) as session:
            assert session.scalar(select(QualityRuleRun)).status == "fail"
            assert session.scalar(select(QualityIssue)).affected_records == 1
            assert session.scalar(select(Dataset).where(Dataset.name == "Ages"))
            assert (
                json.loads(
                    (settings.silver_dir / f"{processed.json()['id']}.json").read_text(
                        encoding="utf-8"
                    )
                )[0]["age"]
                == 22
            )


def test_restricted_dataset_access_requires_an_approved_grant(tmp_path) -> None:
    with create_test_client() as client:
        settings = client.app.state.settings
        settings.bronze_dir = tmp_path / "bronze"
        settings.silver_dir = tmp_path / "silver"
        settings.gold_dir = tmp_path / "gold"
        settings.quarantine_dir = tmp_path / "quarantine"
        source = client.post(
            "/api/v1/data-sources",
            json={"name": "Restricted source", "source_type": "CSV"},
        ).json()
        imported = client.post(
            "/api/v1/imports/files",
            data={
                "source_id": source["id"],
                "dataset_name": "Restricted dataset",
                "schema_type": "generic",
            },
            files={
                "file": (
                    "records.csv",
                    b"name,province\nSynthetic,Gauteng\n",
                    "text/csv",
                )
            },
        )
        assert imported.status_code == 201
        processed = client.post(
            "/api/v1/processing/runs",
            json={
                "dataset_import_id": imported.json()["id"],
                "pipeline_name": "standardize_validate",
            },
        )
        assert processed.status_code == 201
        dataset_id = client.get("/api/v1/governance/catalogue").json()[0]["dataset_id"]
        updated = client.put(
            f"/api/v1/governance/catalogue/{dataset_id}",
            json={
                "classification": "restricted",
                "description": "Synthetic restricted test",
                "column_definitions": {},
            },
        )
        assert updated.status_code == 200
        viewer_id, viewer_token = _create_user(client, "reader@example.test", "viewer")
        viewer_headers = {"Authorization": f"Bearer {viewer_token}"}
        layer_path = f"/api/v1/processing/datasets/{imported.json()['id']}/layers/silver"
        assert client.get(layer_path, headers=viewer_headers).status_code == 403
        request = client.post(
            "/api/v1/governance/access-requests",
            headers=viewer_headers,
            json={"dataset_key": "Restricted dataset", "reason": "Synthetic test access"},
        )
        assert request.status_code == 201
        approved = client.patch(
            f"/api/v1/governance/access-requests/{request.json()['id']}",
            json={"status": "approved"},
        )
        assert approved.status_code == 200
        assert client.get(layer_path, headers=viewer_headers).status_code == 200
        assert viewer_id
