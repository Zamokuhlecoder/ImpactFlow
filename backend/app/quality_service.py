"""Persistence and orchestration for configurable dataset quality rules."""

import json
from typing import Any
from uuid import UUID

import pandas as pd
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.audit import record_audit
from app.core.config import Settings
from app.governance_models import QualityIssue, QualityIssueEvent, QualityRule, QualityRuleRun
from app.models import DatasetImport, TransformationRun
from app.quality_engine import evaluate_rule, status_for, validate_params


def _read_silver_records(
    session: Session,
    settings: Settings,
    dataset_key: str,
    column: str,
) -> pd.Series | None:
    latest = session.scalar(
        select(TransformationRun)
        .join(DatasetImport, TransformationRun.dataset_import_id == DatasetImport.id)
        .where(
            DatasetImport.dataset_name == dataset_key,
            TransformationRun.silver_path.is_not(None),
        )
        .order_by(TransformationRun.started_at.desc())
    )
    if latest is None or latest.silver_path is None:
        return None
    root = settings.silver_dir.resolve()
    path = (root / latest.silver_path).resolve()
    if root not in path.parents:
        return None
    try:
        records = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError):
        return None
    if not isinstance(records, list) or not all(isinstance(row, dict) for row in records):
        return None
    frame = pd.DataFrame(records)
    column_name = str(column)
    return frame[column_name] if column_name in frame else None


def _record_issue(
    session: Session,
    *,
    rule: QualityRule,
    dataset_key: str,
    source_name: str | None,
    transformation_run_id: UUID,
    status: str,
    failed: int,
    detail: str | None,
    actor: str,
) -> None:
    if status not in {"fail", "warning", "error"}:
        return
    issue = session.scalar(
        select(QualityIssue)
        .where(
            QualityIssue.dataset_key == dataset_key,
            QualityIssue.rule_id == rule.id,
        )
        .order_by(QualityIssue.detected_at.desc())
    )
    message = detail or f"{failed} records failed rule '{rule.name}'."
    if issue is None:
        issue = QualityIssue(
            title=f"{rule.name} - {status}",
            description=message,
            dataset_key=dataset_key,
            source_name=source_name,
            rule_id=rule.id,
            transformation_run_id=transformation_run_id,
            severity=rule.severity,
            affected_records=failed,
            status="Open",
        )
        session.add(issue)
        session.flush()
        session.add(
            QualityIssueEvent(
                issue_id=issue.id,
                event="detected",
                to_status="Open",
                note=message[:1000],
                actor=actor,
            )
        )
        return

    previous_status = issue.status
    issue.title = f"{rule.name} - {status}"
    issue.description = message
    issue.source_name = source_name
    issue.transformation_run_id = transformation_run_id
    issue.severity = rule.severity
    issue.affected_records = failed
    if issue.status in {"Resolved", "Accepted Risk"}:
        issue.status = "Open"
        issue.resolved_at = None
    session.add(
        QualityIssueEvent(
            issue_id=issue.id,
            event="reopened" if issue.status != previous_status else "updated",
            from_status=previous_status,
            to_status=issue.status,
            note=message[:1000],
            actor=actor,
        )
    )


def evaluate_configured_rules(
    session: Session,
    settings: Settings,
    *,
    dataset_key: str,
    records: list[dict[str, Any]],
    transformation_run_id: UUID,
    source_name: str | None,
    actor: str,
    trigger: str,
) -> tuple[list[dict[str, object]], set[int]]:
    """Run enabled rules; hard failures return row indices for ETL quarantine."""
    frame = pd.DataFrame(records)
    rules = list(
        session.scalars(
            select(QualityRule)
            .where(
                QualityRule.dataset_key == dataset_key,
                QualityRule.enabled.is_(True),
            )
            .order_by(QualityRule.name)
        )
    )
    summaries: list[dict[str, object]] = []
    quarantined: set[int] = set()
    for rule in rules:
        result = None
        detail: str | None = None
        rule_status = "error"
        try:
            validate_params(rule.rule_type, rule.column_name, rule.params)
            reference = None
            if rule.rule_type == "referential_integrity":
                reference = _read_silver_records(
                    session,
                    settings,
                    str(rule.params["reference_dataset"]),
                    str(rule.params["reference_column"]),
                )
            result = evaluate_rule(
                frame,
                rule.rule_type,
                rule.column_name or "",
                rule.params,
                reference=reference,
            )
            rule_status = status_for(result.pass_rate, rule.warn_threshold, rule.fail_threshold)
            detail = result.detail
        except (ValueError, TypeError, KeyError) as error:
            detail = str(error)[:300]

        evaluated = result.evaluated if result is not None else 0
        failed = result.failed if result is not None else 0
        passed = result.pass_rate
        session.add(
            QualityRuleRun(
                batch_id=transformation_run_id,
                rule_id=rule.id,
                dataset_key=dataset_key,
                dimension=rule.dimension,
                rule_name=rule.name,
                records_evaluated=evaluated,
                records_failed=failed,
                pass_rate=passed,
                status=rule_status,
                detail=detail,
                failed_sample=result.sample if result is not None else [],
                transformation_run_id=transformation_run_id,
                trigger=trigger,
                executed_by=actor,
            )
        )
        if rule_status == "fail" and result is not None:
            quarantined.update(result.failed_indices)
        _record_issue(
            session,
            rule=rule,
            dataset_key=dataset_key,
            source_name=source_name,
            transformation_run_id=transformation_run_id,
            status=rule_status,
            failed=failed,
            detail=detail,
            actor=actor,
        )
        summaries.append(
            {
                "rule_id": str(rule.id),
                "rule_name": rule.name,
                "dimension": rule.dimension,
                "status": rule_status,
                "records_evaluated": evaluated,
                "records_failed": failed,
                "pass_rate": passed,
                "failed_rows_quarantined": len(result.failed_indices)
                if rule_status == "fail" and result is not None
                else 0,
            }
        )

    record_audit(
        session,
        actor=actor,
        action="quality_rules.executed",
        resource_type="dataset",
        resource_id=dataset_key,
        details={
            "rules_executed": len(rules),
            "transformation_run_id": str(transformation_run_id),
            "trigger": trigger,
        },
    )
    return summaries, quarantined
