import hashlib
import json
from datetime import UTC, datetime, timedelta
from typing import Annotated
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, Query, Request, status
from pydantic import BaseModel, Field, model_validator
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.audit import record_audit
from app.auth import (
    CurrentPrincipal,
    Principal,
    create_token,
    require,
    verify_password,
)
from app.database.session import get_db_session
from app.governance_models import (
    ISSUE_STATUSES,
    AccessRequest,
    AuditEvent,
    CatalogueEntry,
    DatasetAccessGrant,
    GovernancePolicy,
    LineageEdge,
    QualityIssue,
    QualityIssueEvent,
    QualityRule,
    QualityRuleRun,
    RevokedToken,
)
from app.models import Dataset, DatasetImport, DataSource, TransformationRun, User
from app.quality_engine import DIMENSIONS, RULE_TYPES, classify
from app.quality_service import evaluate_configured_rules

router = APIRouter(tags=["governance"])
DbSession = Annotated[Session, Depends(get_db_session)]


class RuleCreate(BaseModel):
    name: str = Field(min_length=1, max_length=160)
    dataset_key: str = Field(min_length=1, max_length=200)
    dimension: str
    rule_type: str
    column_name: str | None = Field(default=None, max_length=120)
    params: dict[str, object] = Field(default_factory=dict)
    warn_threshold: float = Field(default=98, ge=0, le=100)
    fail_threshold: float = Field(default=90, ge=0, le=100)
    severity: str = "medium"
    enabled: bool = True

    @model_validator(mode="after")
    def validate_rule(self) -> "RuleCreate":
        from app.quality_engine import validate_params

        if self.dimension not in DIMENSIONS:
            raise ValueError("Unsupported quality dimension.")
        if self.rule_type not in RULE_TYPES:
            raise ValueError("Unsupported quality rule type.")
        if self.severity not in {"low", "medium", "high", "critical"}:
            raise ValueError("Unsupported rule severity.")
        if self.fail_threshold > self.warn_threshold:
            raise ValueError("Failure threshold must not exceed the warning threshold.")
        validate_params(self.rule_type, self.column_name, self.params)
        return self


class LoginRequest(BaseModel):
    email: str = Field(min_length=3, max_length=320)
    password: str = Field(min_length=1, max_length=512)


class LoginResponse(BaseModel):
    access_token: str
    token_type: str = "bearer"
    role: str
    email: str


class IssueUpdate(BaseModel):
    status: str
    assigned_to: UUID | None = None
    resolution_notes: str | None = Field(default=None, max_length=1000)


class CatalogueUpdate(BaseModel):
    description: str | None = Field(default=None, max_length=1000)
    owner_id: UUID | None = None
    steward_id: UUID | None = None
    classification: str | None = None
    column_definitions: dict[str, str] | None = None


class PolicyCreate(BaseModel):
    name: str = Field(min_length=1, max_length=160)
    dataset_key: str = Field(min_length=1, max_length=200)
    classification: str
    purpose: str | None = Field(default=None, max_length=500)
    retention_days: int | None = Field(default=None, gt=0)
    review_date: datetime | None = None
    archival_status: str = "active"
    owner_id: UUID | None = None
    status: str = "active"

    @model_validator(mode="after")
    def validate_policy(self) -> "PolicyCreate":
        if self.classification not in {"public", "internal", "confidential", "restricted"}:
            raise ValueError("Invalid classification.")
        if self.archival_status not in {"active", "archive_due", "archived"}:
            raise ValueError("Invalid archival status.")
        if self.status not in {"active", "inactive"}:
            raise ValueError("Invalid policy status.")
        if self.review_date is not None and self.review_date.tzinfo is None:
            raise ValueError("Review date must include a timezone.")
        return self


class AccessRequestCreate(BaseModel):
    dataset_key: str = Field(min_length=1, max_length=200)
    reason: str = Field(min_length=1, max_length=500)
    expires_at: datetime | None = None

    @model_validator(mode="after")
    def validate_expiry(self) -> "AccessRequestCreate":
        if self.expires_at is not None:
            if self.expires_at.tzinfo is None:
                raise ValueError("Access expiry must include a timezone.")
            if self.expires_at <= datetime.now(UTC):
                raise ValueError("Access expiry must be in the future.")
        return self


class AccessDecision(BaseModel):
    status: str
    decision_note: str | None = Field(default=None, max_length=500)

    @model_validator(mode="after")
    def validate_status(self) -> "AccessDecision":
        if self.status not in {"approved", "denied"}:
            raise ValueError("Decision status must be approved or denied.")
        return self


class UserUpdate(BaseModel):
    role: str
    is_active: bool

    @model_validator(mode="after")
    def validate_role(self) -> "UserUpdate":
        if self.role not in {"admin", "data_owner", "data_steward", "data_engineer", "viewer"}:
            raise ValueError("Invalid user role.")
        return self


class QualityRunRequest(BaseModel):
    dataset_key: str = Field(min_length=1, max_length=200)
    transformation_run_id: UUID | None = None


def _validate_user_role(session: Session, user_id: UUID | None, roles: set[str]) -> None:
    if user_id is None:
        return
    user = session.get(User, user_id)
    if user is None or not user.is_active:
        raise HTTPException(422, "Assigned user does not exist or is inactive.")
    if user.role not in roles:
        raise HTTPException(422, "Assigned user does not have the required governance role.")


def _utc_datetime(value: datetime) -> datetime:
    return value.replace(tzinfo=UTC) if value.tzinfo is None else value.astimezone(UTC)


def _has_dataset_access(session: Session, principal: Principal, dataset_key: str) -> bool:
    metadata = session.scalar(
        select(CatalogueEntry).where(CatalogueEntry.dataset_key == dataset_key)
    )
    if metadata is None or metadata.classification not in {"confidential", "restricted"}:
        return True
    if principal.has("sensitive.view"):
        return True
    if principal.id is None:
        return False
    grants = session.scalars(
        select(DatasetAccessGrant).where(
            DatasetAccessGrant.dataset_key == dataset_key,
            DatasetAccessGrant.user_id == principal.id,
        )
    )
    now = datetime.now(UTC)
    return any(
        grant.expires_at is None or _utc_datetime(grant.expires_at) > now for grant in grants
    )


@router.get("/governance/users")
def list_users(
    session: DbSession,
    principal: Annotated[Principal, Depends(require("users.manage"))],
) -> list[dict[str, object]]:
    return [
        {
            "id": str(user.id),
            "email": user.email,
            "role": user.role,
            "is_active": user.is_active,
            "created_at": user.created_at,
        }
        for user in session.scalars(select(User).order_by(User.email))
    ]


@router.patch("/governance/users/{user_id}")
def update_user(
    user_id: UUID,
    payload: UserUpdate,
    session: DbSession,
    principal: Annotated[Principal, Depends(require("users.manage"))],
) -> dict[str, object]:
    user = session.get(User, user_id)
    if user is None:
        raise HTTPException(404, "User not found.")
    if user.id == principal.id and not payload.is_active:
        raise HTTPException(409, "You cannot deactivate your own account.")
    if (
        user.role == "admin"
        and user.is_active
        and (payload.role != "admin" or not payload.is_active)
    ):
        admins = list(
            session.scalars(select(User.id).where(User.role == "admin", User.is_active.is_(True)))
        )
        if len(admins) <= 1:
            raise HTTPException(409, "At least one active administrator must remain.")
    old_role, old_active = user.role, user.is_active
    user.role = payload.role
    user.is_active = payload.is_active
    record_audit(
        session,
        actor=principal.label,
        action="user.updated",
        resource_type="user",
        resource_id=str(user.id),
        user_id=principal.id,
        details={
            "from_role": old_role,
            "to_role": user.role,
            "from_active": old_active,
            "to_active": user.is_active,
        },
    )
    session.commit()
    session.refresh(user)
    return {
        "id": str(user.id),
        "email": user.email,
        "role": user.role,
        "is_active": user.is_active,
        "created_at": user.created_at,
    }


@router.post("/auth/login", response_model=LoginResponse)
def login(payload: LoginRequest, request: Request, session: DbSession) -> LoginResponse:
    user = session.scalar(select(User).where(User.email == payload.email.strip().casefold()))
    if (
        user is None
        or not user.is_active
        or not verify_password(payload.password, user.password_hash)
    ):
        record_audit(
            session,
            actor=payload.email,
            action="login",
            resource_type="auth",
            outcome="denied",
            details={"reason": "invalid_credentials"},
        )
        session.commit()
        raise HTTPException(status.HTTP_401_UNAUTHORIZED, "Invalid email or password.")
    if request.app.state.settings.auth_secret_key is None:
        raise HTTPException(
            status.HTTP_503_SERVICE_UNAVAILABLE,
            "API authentication is not configured. Set IMPACTFLOW_AUTH_SECRET_KEY.",
        )
    token = create_token(user.id, request.app.state.settings)
    record_audit(
        session,
        actor=user.email,
        action="login",
        resource_type="auth",
        user_id=user.id,
        details={"role": user.role},
    )
    session.commit()
    return LoginResponse(access_token=token, role=user.role, email=user.email)


@router.get("/auth/me")
def current_user(
    principal: CurrentPrincipal,
) -> dict[str, object]:
    return {
        "id": str(principal.id) if principal.id else None,
        "email": principal.label,
        "role": principal.role,
        "permissions": sorted(principal.permissions),
    }


def _latest_rule_runs(session: Session, dataset_key: str | None = None) -> list[QualityRuleRun]:
    statement = select(QualityRuleRun).order_by(QualityRuleRun.executed_at.desc()).limit(5000)
    if dataset_key is not None:
        statement = statement.where(QualityRuleRun.dataset_key == dataset_key)
    latest: dict[tuple[str, str], QualityRuleRun] = {}
    for run in session.scalars(statement):
        key = (run.dataset_key, str(run.rule_id or run.rule_name))
        latest.setdefault(key, run)
    return list(latest.values())


def _score_summary(runs: list[QualityRuleRun]) -> dict[str, object]:
    applicable = [run for run in runs if run.pass_rate is not None]
    evaluated = sum(run.records_evaluated for run in applicable)
    failed = sum(run.records_failed for run in applicable)
    score = round((evaluated - failed) / evaluated * 100, 2) if evaluated else None
    evaluated_rules = [run for run in runs if run.status not in {"not_applicable", "error"}]
    rule_pass_rate = (
        round(
            sum(run.status == "pass" for run in evaluated_rules) / len(evaluated_rules) * 100,
            2,
        )
        if evaluated_rules
        else None
    )
    dimensions: dict[str, dict[str, int]] = {}
    for run in applicable:
        metric = dimensions.setdefault(run.dimension, {"evaluated": 0, "failed": 0})
        metric["evaluated"] += run.records_evaluated
        metric["failed"] += run.records_failed
    dimension_scores = {
        dimension: (
            round((metric["evaluated"] - metric["failed"]) / metric["evaluated"] * 100, 2)
            if metric["evaluated"]
            else None
        )
        for dimension, metric in dimensions.items()
    }
    return {
        "score": score,
        "classification": classify(score),
        "rule_pass_rate": rule_pass_rate,
        "records_evaluated": evaluated,
        "records_failed": failed,
        "rules_total": len(runs),
        "rules_applicable": len(evaluated_rules),
        "rules_failing": sum(run.status == "fail" for run in evaluated_rules),
        "rules_warning": sum(run.status == "warning" for run in evaluated_rules),
        "dimension_scores": dimension_scores,
    }


@router.post("/auth/logout", status_code=204)
def logout(
    request: Request,
    session: DbSession,
    principal: CurrentPrincipal,
) -> None:
    authorization = request.headers.get("Authorization", "")
    token = authorization[7:].strip() if authorization.lower().startswith("bearer ") else ""
    if principal.id and token:
        session.add(
            RevokedToken(
                token_hash=hashlib.sha256(token.encode()).hexdigest(),
                user_id=principal.id,
            )
        )
    record_audit(
        session,
        actor=principal.label,
        action="logout",
        resource_type="auth",
        user_id=principal.id,
    )
    session.commit()


@router.get("/governance/quality/overview")
def quality_overview(
    session: DbSession,
    principal: Annotated[Principal, Depends(require("dataset.view"))],
) -> dict[str, object]:
    issue_rows = list(session.scalars(select(QualityIssue)))
    dataset_count = len(set(session.scalars(select(DatasetImport.dataset_name))))
    overall = _score_summary(_latest_rule_runs(session))
    open_statuses = {"Open", "Investigating", "In Progress"}
    return {
        "overall_quality_score": overall["score"],
        "quality_classification": overall["classification"],
        "rule_pass_rate": overall["rule_pass_rate"],
        "records_evaluated": overall["records_evaluated"],
        "records_failed": overall["records_failed"],
        "dimension_scores": overall["dimension_scores"],
        "total_datasets_monitored": dataset_count,
        "open_issues": sum(issue.status in open_statuses for issue in issue_rows),
        "critical_failures": sum(
            issue.status in open_statuses and issue.severity == "critical" for issue in issue_rows
        ),
        "recent_audit": [
            {
                "id": str(event.id),
                "action": event.action,
                "actor": event.actor,
                "resource_type": event.resource_type,
                "resource_id": event.resource_id,
                "outcome": event.outcome,
                "timestamp": event.created_at,
            }
            for event in session.scalars(
                select(AuditEvent).order_by(AuditEvent.created_at.desc()).limit(10)
            )
        ],
    }


@router.get("/governance/quality/scores")
def quality_scores(
    session: DbSession,
    principal: Annotated[Principal, Depends(require("dataset.view"))],
) -> list[dict[str, object]]:
    dataset_keys = set(session.scalars(select(DatasetImport.dataset_name)))
    dataset_keys.update(run.dataset_key for run in _latest_rule_runs(session))
    result = []
    for dataset_key in sorted(dataset_keys):
        if not _has_dataset_access(session, principal, dataset_key):
            continue
        summary = _score_summary(_latest_rule_runs(session, dataset_key))
        latest_transformation = session.scalar(
            select(TransformationRun)
            .join(DatasetImport, TransformationRun.dataset_import_id == DatasetImport.id)
            .where(DatasetImport.dataset_name == dataset_key)
            .order_by(TransformationRun.started_at.desc())
        )
        result.append(
            {
                "dataset_key": dataset_key,
                "source_name": (
                    session.scalar(
                        select(DatasetImport.source_name)
                        .where(DatasetImport.dataset_name == dataset_key)
                        .order_by(DatasetImport.created_at.desc())
                    )
                ),
                **summary,
                "missing_values": latest_transformation.missing_values
                if latest_transformation
                else 0,
                "duplicate_records": latest_transformation.duplicate_records
                if latest_transformation
                else 0,
            }
        )
    return result


@router.get("/governance/quality/datasets")
def quality_datasets(
    session: DbSession,
    principal: Annotated[Principal, Depends(require("dataset.view"))],
) -> list[dict[str, object]]:
    imports = list(
        session.scalars(select(DatasetImport).order_by(DatasetImport.created_at.desc()).limit(100))
    )
    result = []
    for item in imports:
        if not _has_dataset_access(session, principal, item.dataset_name):
            continue
        run = session.scalar(
            select(TransformationRun)
            .where(TransformationRun.dataset_import_id == item.id)
            .order_by(TransformationRun.started_at.desc())
        )
        result.append(
            {
                "dataset_key": item.dataset_name,
                "import_id": str(item.id),
                "source_name": item.source_name,
                "records": run.records_received if run else item.records_received,
                "quality_score": run.quality_score if run else None,
                "status": run.status if run else item.status,
                "last_updated": run.completed_at if run and run.completed_at else item.created_at,
            }
        )
    return result


@router.post("/governance/quality/rules", status_code=201)
def create_rule(
    payload: RuleCreate,
    session: DbSession,
    principal: Annotated[object, Depends(require("quality.rule.manage"))],
):
    if not session.scalar(
        select(Dataset.id).where(Dataset.name == payload.dataset_key)
    ) and not session.scalar(
        select(DatasetImport.id).where(DatasetImport.dataset_name == payload.dataset_key)
    ):
        raise HTTPException(404, "Dataset not found.")
    rule = QualityRule(**payload.model_dump())
    session.add(rule)
    session.flush()
    record_audit(
        session,
        actor=getattr(principal, "label", "unknown"),
        action="quality_rule.created",
        resource_type="quality_rule",
        resource_id=str(rule.id),
        user_id=getattr(principal, "id", None),
        details={"name": rule.name, "dataset_key": rule.dataset_key},
    )
    session.commit()
    session.refresh(rule)
    return rule


@router.get("/governance/quality/rules")
def list_rules(
    session: DbSession,
    principal: Annotated[Principal, Depends(require("dataset.view"))],
):
    return [
        rule
        for rule in session.scalars(select(QualityRule).order_by(QualityRule.name))
        if _has_dataset_access(session, principal, rule.dataset_key)
    ]


@router.put("/governance/quality/rules/{rule_id}")
def update_rule(
    rule_id: UUID,
    payload: RuleCreate,
    session: DbSession,
    principal: Annotated[object, Depends(require("quality.rule.manage"))],
):
    rule = session.get(QualityRule, rule_id)
    if rule is None:
        raise HTTPException(404, "Quality rule not found.")
    for field, value in payload.model_dump().items():
        setattr(rule, field, value)
    rule.updated_at = datetime.now(UTC)
    record_audit(
        session,
        actor=getattr(principal, "label", "unknown"),
        action="quality_rule.updated",
        resource_type="quality_rule",
        resource_id=str(rule.id),
        user_id=getattr(principal, "id", None),
        details={"name": rule.name},
    )
    session.commit()
    session.refresh(rule)
    return rule


@router.post("/governance/quality/run")
def run_quality_rules(
    payload: QualityRunRequest,
    request: Request,
    session: DbSession,
    principal: Annotated[Principal, Depends(require("quality.run"))],
) -> dict[str, object]:
    transformation = None
    if payload.transformation_run_id:
        transformation = session.get(TransformationRun, payload.transformation_run_id)
    else:
        transformation = session.scalar(
            select(TransformationRun)
            .join(DatasetImport, TransformationRun.dataset_import_id == DatasetImport.id)
            .where(DatasetImport.dataset_name == payload.dataset_key)
            .order_by(TransformationRun.started_at.desc())
        )
    if transformation is None:
        raise HTTPException(404, "No transformation run found for this dataset.")
    dataset_import = session.get(DatasetImport, transformation.dataset_import_id)
    if dataset_import is None or dataset_import.dataset_name != payload.dataset_key:
        raise HTTPException(409, "Transformation run does not belong to this dataset.")
    if not _has_dataset_access(session, principal, payload.dataset_key):
        raise HTTPException(403, "Sensitive dataset access is not approved.")
    settings = request.app.state.settings
    if not transformation.silver_path:
        raise HTTPException(409, "The Silver dataset is unavailable for quality evaluation.")
    root = settings.silver_dir.resolve()
    silver_path = (root / transformation.silver_path).resolve()
    if root not in silver_path.parents or not silver_path.is_file():
        raise HTTPException(409, "The Silver dataset is unavailable for quality evaluation.")
    try:
        rows = json.loads(silver_path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as error:
        raise HTTPException(503, "The Silver dataset could not be read.") from error
    if not isinstance(rows, list) or not all(isinstance(row, dict) for row in rows):
        raise HTTPException(503, "The Silver dataset is invalid.")
    results, quarantined = evaluate_configured_rules(
        session,
        settings,
        dataset_key=payload.dataset_key,
        records=rows,
        transformation_run_id=transformation.id,
        source_name=dataset_import.source_name,
        actor=principal.label,
        trigger="manual",
    )
    session.commit()
    return {
        "dataset_key": payload.dataset_key,
        "transformation_run_id": str(transformation.id),
        "results": results,
        "records_evaluated": len(rows),
        "records_failed": len(quarantined),
        "records_flagged_for_quarantine": len(quarantined),
    }


@router.get("/governance/quality/runs", response_model=None)
def quality_run_history(
    session: DbSession,
    principal: Annotated[Principal, Depends(require("dataset.view"))],
    dataset_key: Annotated[str | None, Query(max_length=200)] = None,
    limit: Annotated[int, Query(ge=1, le=200)] = 50,
) -> list[QualityRuleRun]:
    statement = select(QualityRuleRun).order_by(QualityRuleRun.executed_at.desc()).limit(limit)
    if dataset_key:
        statement = statement.where(QualityRuleRun.dataset_key == dataset_key)
    return list(session.scalars(statement))


@router.get("/governance/quality/rules/{rule_id}/history")
def rule_history(
    rule_id: UUID,
    session: DbSession,
    principal: Annotated[object, Depends(require("dataset.view"))],
):
    if session.get(QualityRule, rule_id) is None:
        raise HTTPException(404, "Quality rule not found.")
    return list(
        session.scalars(
            select(QualityRuleRun)
            .where(QualityRuleRun.rule_id == rule_id)
            .order_by(QualityRuleRun.executed_at.desc())
            .limit(100)
        )
    )


@router.get("/governance/quality/issues/{issue_id}/history")
def issue_history(
    issue_id: UUID,
    session: DbSession,
    principal: Annotated[object, Depends(require("dataset.view"))],
):
    if session.get(QualityIssue, issue_id) is None:
        raise HTTPException(404, "Quality issue not found.")
    return list(
        session.scalars(
            select(QualityIssueEvent)
            .where(QualityIssueEvent.issue_id == issue_id)
            .order_by(QualityIssueEvent.created_at.desc())
        )
    )


@router.get("/governance/quality/issues")
def list_issues(
    session: DbSession,
    principal: Annotated[Principal, Depends(require("dataset.view"))],
    status_filter: Annotated[str | None, Query(alias="status")] = None,
    severity: Annotated[str | None, Query(max_length=10)] = None,
    dataset_key: Annotated[str | None, Query(max_length=200)] = None,
    limit: Annotated[int, Query(ge=1, le=200)] = 100,
):
    statement = select(QualityIssue).order_by(QualityIssue.detected_at.desc()).limit(limit)
    if status_filter:
        if status_filter not in ISSUE_STATUSES:
            raise HTTPException(422, "Invalid issue status.")
        statement = statement.where(QualityIssue.status == status_filter)
    if severity:
        if severity not in {"low", "medium", "high", "critical"}:
            raise HTTPException(422, "Invalid issue severity.")
        statement = statement.where(QualityIssue.severity == severity)
    if dataset_key:
        statement = statement.where(QualityIssue.dataset_key == dataset_key)
    return [
        issue
        for issue in session.scalars(statement)
        if _has_dataset_access(session, principal, issue.dataset_key)
    ]


@router.patch("/governance/quality/issues/{issue_id}")
def update_issue(
    issue_id: UUID,
    payload: IssueUpdate,
    session: DbSession,
    principal: Annotated[Principal, Depends(require("quality.issue.manage"))],
):
    issue = session.get(QualityIssue, issue_id)
    if issue is None:
        raise HTTPException(404, "Quality issue not found.")
    if payload.status not in ISSUE_STATUSES:
        raise HTTPException(422, "Invalid issue status.")
    if "assigned_to" in payload.model_fields_set:
        _validate_user_role(
            session,
            payload.assigned_to,
            {"admin", "data_steward", "data_engineer"},
        )
    old_status = issue.status
    issue.status = payload.status
    changes = payload.model_dump(exclude_unset=True)
    if "assigned_to" in changes:
        issue.assigned_to = payload.assigned_to
    if "resolution_notes" in changes:
        issue.resolution_notes = payload.resolution_notes
    if payload.status in {"Resolved", "Accepted Risk"}:
        issue.resolved_at = datetime.now(UTC)
    else:
        issue.resolved_at = None
    event = QualityIssueEvent(
        issue_id=issue.id,
        event="status_changed",
        from_status=old_status,
        to_status=payload.status,
        note=payload.resolution_notes,
        actor=getattr(principal, "label", "unknown"),
    )
    session.add(event)
    record_audit(
        session,
        actor=getattr(principal, "label", "unknown"),
        action="quality_issue.updated",
        resource_type="quality_issue",
        resource_id=str(issue.id),
        user_id=getattr(principal, "id", None),
        details={"from_status": old_status, "to_status": payload.status},
    )
    session.commit()
    session.refresh(issue)
    return issue


@router.get("/governance/catalogue")
def catalogue(
    session: DbSession,
    request: Request,
    principal: Annotated[Principal, Depends(require("dataset.view"))],
    search: Annotated[str | None, Query(max_length=200)] = None,
) -> list[dict[str, object]]:
    items = list(session.scalars(select(Dataset).order_by(Dataset.name)))
    result = []
    for dataset in items:
        metadata = session.scalar(
            select(CatalogueEntry).where(CatalogueEntry.dataset_key == dataset.name)
        )
        if not _has_dataset_access(session, principal, dataset.name):
            continue
        description = (
            metadata.description if metadata and metadata.description else dataset.description
        )
        if search and search.casefold() not in f"{dataset.name} {description or ''}".casefold():
            continue
        source = session.get(DataSource, dataset.source_id) if dataset.source_id else None
        latest_import = session.scalar(
            select(DatasetImport)
            .where(DatasetImport.dataset_name == dataset.name)
            .order_by(DatasetImport.created_at.desc())
        )
        latest_run = (
            session.scalar(
                select(TransformationRun)
                .where(TransformationRun.dataset_import_id == latest_import.id)
                .order_by(TransformationRun.started_at.desc())
            )
            if latest_import
            else None
        )
        layer = (
            "gold"
            if latest_run and latest_run.gold_files
            else "silver"
            if latest_run and latest_run.silver_path
            else "bronze"
            if latest_import and latest_import.raw_path
            else "source"
        )
        storage_location = None
        if layer == "gold" and latest_run and latest_run.gold_files:
            storage_location = f"gold/{next(iter(latest_run.gold_files.values()))}"
        elif layer == "silver" and latest_run:
            storage_location = f"silver/{latest_run.silver_path}"
        elif layer == "bronze" and latest_import:
            storage_location = f"bronze/{latest_import.raw_path}"
        column_names = list((metadata.column_definitions if metadata else {}).keys())
        data_types: dict[str, str] = {}
        if latest_run and latest_run.silver_path:
            try:
                root = request.app.state.settings.silver_dir.resolve()
                path = (root / latest_run.silver_path).resolve()
                if root in path.parents:
                    rows = json.loads(path.read_text(encoding="utf-8"))
                    if isinstance(rows, list) and rows and isinstance(rows[0], dict):
                        data_types = {
                            str(key): type(value).__name__ for key, value in rows[0].items()
                        }
                        if not column_names:
                            column_names = list(data_types)
            except (OSError, json.JSONDecodeError):
                data_types = {}
        owner = session.get(User, metadata.owner_id) if metadata and metadata.owner_id else None
        steward = (
            session.get(User, metadata.steward_id) if metadata and metadata.steward_id else None
        )
        result.append(
            {
                "dataset_id": str(dataset.id),
                "dataset_key": dataset.name,
                "name": dataset.name,
                "description": description,
                "source_system": getattr(source, "name", None),
                "layer": layer,
                "storage_location": storage_location,
                "record_count": latest_run.records_processed
                if latest_run
                else latest_import.records_received
                if latest_import
                else 0,
                "column_names": column_names,
                "data_types": data_types,
                "last_updated": latest_run.completed_at
                if latest_run and latest_run.completed_at
                else latest_import.created_at
                if latest_import
                else dataset.created_at,
                "quality_status": latest_run.status if latest_run else None,
                "quality_score": latest_run.quality_score if latest_run else None,
                "classification": metadata.classification if metadata else "unclassified",
                "owner_id": str(metadata.owner_id) if metadata and metadata.owner_id else None,
                "steward_id": str(metadata.steward_id)
                if metadata and metadata.steward_id
                else None,
                "owner": owner.email if owner else None,
                "steward": steward.email if steward else None,
                "column_definitions": metadata.column_definitions if metadata else {},
            }
        )
    return result


@router.get("/governance/stewards")
def governance_stewards(
    session: DbSession,
    principal: Annotated[Principal, Depends(require("metadata.modify"))],
) -> list[dict[str, str]]:
    return [
        {"id": str(user.id), "email": user.email, "role": user.role}
        for user in session.scalars(
            select(User)
            .where(
                User.is_active.is_(True),
                User.role.in_(("admin", "data_owner", "data_steward")),
            )
            .order_by(User.email)
        )
    ]


@router.put("/governance/catalogue/{dataset_id}")
def update_catalogue(
    dataset_id: UUID,
    payload: CatalogueUpdate,
    session: DbSession,
    principal: Annotated[Principal, Depends(require("metadata.modify"))],
) -> dict[str, object]:
    dataset = session.get(Dataset, dataset_id)
    if dataset is None:
        raise HTTPException(404, "Dataset not found.")
    if not _has_dataset_access(session, principal, dataset.name):
        raise HTTPException(403, "Sensitive dataset access is not approved.")
    if payload.classification not in {None, "public", "internal", "confidential", "restricted"}:
        raise HTTPException(422, "Invalid classification.")
    _validate_user_role(session, payload.owner_id, {"admin", "data_owner"})
    _validate_user_role(session, payload.steward_id, {"admin", "data_steward"})
    entry = session.scalar(select(CatalogueEntry).where(CatalogueEntry.dataset_key == dataset.name))
    if entry is None:
        entry = CatalogueEntry(dataset_key=dataset.name)
        session.add(entry)
    for field, value in payload.model_dump(exclude_unset=True).items():
        setattr(entry, field, value)
    if entry.column_definitions is None:
        entry.column_definitions = {}
    entry.updated_by = getattr(principal, "label", "unknown")
    entry.updated_at = datetime.now(UTC)
    record_audit(
        session,
        actor=entry.updated_by,
        action="catalogue.updated",
        resource_type="dataset",
        resource_id=str(dataset.id),
        user_id=getattr(principal, "id", None),
        details={"dataset_key": dataset.name, "classification": entry.classification},
    )
    session.commit()
    session.refresh(entry)
    return {
        "dataset_id": str(dataset.id),
        "dataset_key": dataset.name,
        "description": entry.description,
        "owner_id": str(entry.owner_id) if entry.owner_id else None,
        "steward_id": str(entry.steward_id) if entry.steward_id else None,
        "classification": entry.classification,
        "column_definitions": entry.column_definitions,
        "updated_by": entry.updated_by,
        "updated_at": entry.updated_at,
    }


@router.get("/governance/lineage/datasets/{dataset_id}")
def lineage_dataset(
    dataset_id: UUID,
    session: DbSession,
    principal: Annotated[object, Depends(require("dataset.view"))],
) -> dict[str, object]:
    dataset = session.get(Dataset, dataset_id)
    if dataset is None:
        raise HTTPException(404, "Dataset not found.")
    if not _has_dataset_access(session, principal, dataset.name):
        raise HTTPException(403, "Sensitive dataset access is not approved.")
    keys = {
        dataset.name,
        f"bronze:{dataset.name}",
        f"silver:{dataset.name}",
        f"gold:{dataset.name}",
    }
    edges = list(
        session.scalars(
            select(LineageEdge)
            .where(
                (LineageEdge.source_dataset_key.in_(keys))
                | (LineageEdge.target_dataset_key.in_(keys))
            )
            .order_by(LineageEdge.execution_timestamp.desc())
        )
    )
    return {
        "dataset_id": str(dataset.id),
        "dataset_key": dataset.name,
        "edges": [
            {
                "id": str(edge.id),
                "source": edge.source_dataset_key,
                "target": edge.target_dataset_key,
                "relationship": edge.relationship,
                "pipeline_run_id": str(edge.pipeline_run_id) if edge.pipeline_run_id else None,
                "transformation_name": edge.transformation_name,
                "execution_timestamp": edge.execution_timestamp,
                "status": edge.status,
            }
            for edge in edges
        ],
    }


@router.get("/governance/lineage/graph/{dataset_id}")
def lineage_graph(
    dataset_id: UUID,
    session: DbSession,
    principal: Annotated[Principal, Depends(require("dataset.view"))],
) -> dict[str, object]:
    dataset = session.get(Dataset, dataset_id)
    if dataset is None:
        raise HTTPException(404, "Dataset not found.")
    root_keys = {
        dataset.name,
        f"bronze:{dataset.name}",
        f"silver:{dataset.name}",
        f"gold:{dataset.name}",
    }
    all_edges = list(
        session.scalars(
            select(LineageEdge).order_by(LineageEdge.execution_timestamp.desc()).limit(5000)
        )
    )
    reachable = set(root_keys)
    selected_edges: dict[UUID, LineageEdge] = {}
    changed = True
    while changed:
        changed = False
        for edge in all_edges:
            if edge.id in selected_edges:
                continue
            if edge.source_dataset_key in reachable or edge.target_dataset_key in reachable:
                selected_edges[edge.id] = edge
                before = len(reachable)
                reachable.update((edge.source_dataset_key, edge.target_dataset_key))
                changed = changed or len(reachable) != before
    edges = list(selected_edges.values())
    nodes = {}
    links = []
    for edge in edges:
        source = edge.source_dataset_key
        target = edge.target_dataset_key
        for key in (source, target):
            nodes.setdefault(str(key), {"id": str(key), "label": str(key)})
        links.append(
            {
                "id": str(edge.id),
                "source": source,
                "target": target,
                "relationship": edge.relationship,
                "pipeline_run_id": str(edge.pipeline_run_id) if edge.pipeline_run_id else None,
                "transformation_name": edge.transformation_name,
                "execution_timestamp": edge.execution_timestamp,
                "status": edge.status,
            }
        )
    return {
        "dataset_id": str(dataset.id),
        "dataset_key": dataset.name,
        "nodes": list(nodes.values()),
        "links": links,
    }


@router.get("/governance/audit-logs")
def audit_logs(
    session: DbSession,
    principal: Annotated[Principal, Depends(require("audit.view"))],
    limit: Annotated[int, Query(ge=1, le=200)] = 50,
    offset: Annotated[int, Query(ge=0)] = 0,
    user_id: UUID | None = None,
    action: Annotated[str | None, Query(max_length=80)] = None,
    resource_type: Annotated[str | None, Query(max_length=60)] = None,
    start_date: datetime | None = None,
    end_date: datetime | None = None,
):
    if start_date and end_date and start_date > end_date:
        raise HTTPException(422, "Start date must not be after end date.")
    statement = (
        select(AuditEvent).order_by(AuditEvent.created_at.desc()).limit(limit).offset(offset)
    )
    if user_id:
        statement = statement.where(AuditEvent.user_id == user_id)
    if action:
        statement = statement.where(AuditEvent.action == action)
    if resource_type:
        statement = statement.where(AuditEvent.resource_type == resource_type)
    if start_date:
        statement = statement.where(AuditEvent.created_at >= start_date)
    if end_date:
        statement = statement.where(AuditEvent.created_at <= end_date)
    return list(session.scalars(statement))


@router.get("/governance/policies")
def list_policies(
    session: DbSession,
    principal: Annotated[object, Depends(require("dataset.view"))],
) -> list[dict[str, object]]:
    now = datetime.now(UTC)
    policies = list(
        session.scalars(select(GovernancePolicy).order_by(GovernancePolicy.updated_at.desc()))
    )
    result = []
    for policy in policies:
        if not _has_dataset_access(session, principal, policy.dataset_key):
            continue
        latest_import = session.scalar(
            select(DatasetImport)
            .where(DatasetImport.dataset_name == policy.dataset_key)
            .order_by(DatasetImport.created_at.desc())
        )
        retention_due = (
            _utc_datetime(latest_import.created_at) + timedelta(days=policy.retention_days)
            if latest_import and policy.retention_days
            else None
        )
        review_date = _utc_datetime(policy.review_date) if policy.review_date else None
        result.append(
            {
                "id": str(policy.id),
                "name": policy.name,
                "dataset_key": policy.dataset_key,
                "classification": policy.classification,
                "purpose": policy.purpose,
                "retention_days": policy.retention_days,
                "review_date": review_date,
                "review_due": bool(review_date and review_date <= now),
                "retention_due_date": retention_due,
                "deletion_eligible": bool(
                    policy.status == "active"
                    and policy.archival_status != "archived"
                    and retention_due
                    and retention_due <= now
                ),
                "deletion_action_enabled": False,
                "archival_status": policy.archival_status,
                "owner_id": str(policy.owner_id) if policy.owner_id else None,
                "status": policy.status,
                "updated_at": policy.updated_at,
            }
        )
    return result


@router.post("/governance/policies", status_code=201)
def create_policy(
    payload: PolicyCreate,
    session: DbSession,
    principal: Annotated[object, Depends(require("policy.manage"))],
):
    if not session.scalar(
        select(Dataset.id).where(Dataset.name == payload.dataset_key)
    ) and not session.scalar(
        select(DatasetImport.id).where(DatasetImport.dataset_name == payload.dataset_key)
    ):
        raise HTTPException(404, "Dataset not found.")
    _validate_user_role(session, payload.owner_id, {"admin", "data_owner"})
    policy = GovernancePolicy(**payload.model_dump())
    session.add(policy)
    session.flush()
    record_audit(
        session,
        actor=getattr(principal, "label", "unknown"),
        action="policy.created",
        resource_type="governance_policy",
        resource_id=str(policy.id),
        user_id=getattr(principal, "id", None),
        details={"name": policy.name},
    )
    session.commit()
    session.refresh(policy)
    return policy


@router.put("/governance/policies/{policy_id}")
def update_policy(
    policy_id: UUID,
    payload: PolicyCreate,
    session: DbSession,
    principal: Annotated[object, Depends(require("policy.manage"))],
):
    policy = session.get(GovernancePolicy, policy_id)
    if policy is None:
        raise HTTPException(404, "Governance policy not found.")
    if not session.scalar(
        select(Dataset.id).where(Dataset.name == payload.dataset_key)
    ) and not session.scalar(
        select(DatasetImport.id).where(DatasetImport.dataset_name == payload.dataset_key)
    ):
        raise HTTPException(404, "Dataset not found.")
    _validate_user_role(session, payload.owner_id, {"admin", "data_owner"})
    for field, value in payload.model_dump().items():
        setattr(policy, field, value)
    policy.updated_at = datetime.now(UTC)
    record_audit(
        session,
        actor=getattr(principal, "label", "unknown"),
        action="policy.updated",
        resource_type="governance_policy",
        resource_id=str(policy.id),
        user_id=getattr(principal, "id", None),
        details={"name": policy.name},
    )
    session.commit()
    session.refresh(policy)
    return policy


@router.get("/governance/access")
def list_access(
    session: DbSession,
    principal: Annotated[Principal, Depends(require("access.request"))],
    status_filter: Annotated[str | None, Query(alias="status")] = None,
    limit: Annotated[int, Query(ge=1, le=200)] = 100,
):
    statement = select(AccessRequest).order_by(AccessRequest.created_at.desc()).limit(limit)
    if status_filter and status_filter not in {"pending", "approved", "denied"}:
        raise HTTPException(422, "Invalid access request status.")
    if status_filter:
        statement = statement.where(AccessRequest.status == status_filter)
    if not principal.has("access.approve"):
        statement = statement.where(AccessRequest.requester_id == principal.id)
    return list(session.scalars(statement))


@router.post("/governance/access-requests", status_code=201)
def create_access_request(
    payload: AccessRequestCreate,
    session: DbSession,
    principal: Annotated[Principal, Depends(require("access.request"))],
):
    requester_id = principal.id
    if requester_id is None:
        raise HTTPException(403, "Service accounts cannot request dataset access.")
    if not session.scalar(
        select(Dataset.id).where(Dataset.name == payload.dataset_key)
    ) and not session.scalar(
        select(DatasetImport.id).where(DatasetImport.dataset_name == payload.dataset_key)
    ):
        raise HTTPException(404, "Dataset not found.")
    request = AccessRequest(requester_id=requester_id, **payload.model_dump())
    session.add(request)
    session.flush()
    record_audit(
        session,
        actor=getattr(principal, "label", "unknown"),
        action="access_request.created",
        resource_type="access_request",
        resource_id=str(request.id),
        user_id=requester_id,
        details={"dataset_key": request.dataset_key},
    )
    session.commit()
    session.refresh(request)
    return request


@router.patch("/governance/access-requests/{request_id}")
def decide_access_request(
    request_id: UUID,
    payload: AccessDecision,
    session: DbSession,
    principal: Annotated[Principal, Depends(require("access.approve"))],
):
    access_request = session.get(AccessRequest, request_id)
    if access_request is None:
        raise HTTPException(404, "Access request not found.")
    if access_request.status != "pending":
        raise HTTPException(409, "Only pending access requests can be decided.")
    access_request.status = payload.status
    access_request.decided_by = principal.label
    access_request.decision_note = payload.decision_note
    access_request.decided_at = datetime.now(UTC)
    grant = session.scalar(
        select(DatasetAccessGrant).where(
            DatasetAccessGrant.dataset_key == access_request.dataset_key,
            DatasetAccessGrant.user_id == access_request.requester_id,
        )
    )
    if payload.status == "approved":
        if grant is None:
            grant = DatasetAccessGrant(
                dataset_key=access_request.dataset_key,
                user_id=access_request.requester_id,
                approved_by=principal.label,
                expires_at=access_request.expires_at,
            )
            session.add(grant)
        else:
            grant.approved_by = principal.label
            grant.expires_at = access_request.expires_at
    elif grant is not None:
        session.delete(grant)
    record_audit(
        session,
        actor=access_request.decided_by,
        action="access_request.decided",
        resource_type="access_request",
        resource_id=str(access_request.id),
        user_id=getattr(principal, "id", None),
        details={"status": payload.status, "dataset_key": access_request.dataset_key},
    )
    session.commit()
    session.refresh(access_request)
    return access_request
