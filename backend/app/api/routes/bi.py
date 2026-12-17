from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.database.session import get_db_session
from app.governance_models import QualityIssue, QualityRuleRun
from app.models import (
    DimBeneficiary,
    DimProgramme,
    FactBeneficiaryParticipation,
    FactExpenditure,
    FactProgrammeOutcome,
    TransformationRun,
    WarehouseLoad,
)
from app.quality_engine import aggregate
from app.schemas.bi import (
    BiDatasetRead,
    BiMetricsSummaryRead,
    BiRefreshEventRead,
    BiRefreshHistoryRead,
    BiRefreshStatusRead,
    BiReportRead,
)

router = APIRouter(prefix="/bi", tags=["Business intelligence"])
DbSession = Annotated[Session, Depends(get_db_session)]

REPORTS = (
    BiReportRead(
        report_id="executive-overview",
        name="Executive Overview",
        category="Executive",
        description="Organisation performance, programme achievement and budget utilisation.",
        status="configuration_required",
        power_bi_url=None,
        data_sources=["bi_v_programme_performance", "bi_v_beneficiary_participation"],
        pages=["Executive overview", "Programme performance", "Provincial performance"],
    ),
    BiReportRead(
        report_id="monitoring-evaluation",
        name="Monitoring & Evaluation",
        category="M&E",
        description="Indicator targets, actual results and achievement trends.",
        status="configuration_required",
        power_bi_url=None,
        data_sources=["bi_v_programme_performance"],
        pages=["Indicator performance", "Programme comparison", "Provincial comparison"],
    ),
    BiReportRead(
        report_id="financial-performance",
        name="Financial Performance",
        category="Financial",
        description="Budget allocation, expenditure and variance analysis.",
        status="configuration_required",
        power_bi_url=None,
        data_sources=["bi_v_financial_performance"],
        pages=["Financial overview", "Programme expenditure", "Provincial expenditure"],
    ),
    BiReportRead(
        report_id="beneficiary-programme",
        name="Beneficiary & Programme Analytics",
        category="Programme",
        description="Aggregated participation and programme delivery analysis.",
        status="configuration_required",
        power_bi_url=None,
        data_sources=["bi_v_beneficiary_participation"],
        pages=["Participation overview", "Programme comparison", "Provincial distribution"],
    ),
    BiReportRead(
        report_id="data-quality-governance",
        name="Data Quality & Governance",
        category="Governance",
        description="Configured quality-rule results, issues and rejected records.",
        status="configuration_required",
        power_bi_url=None,
        data_sources=["bi_v_quality_summary", "bi_v_quality_issues"],
        pages=["Quality overview", "Dataset quality", "Issue drill-down"],
    ),
)

DATASETS = (
    BiDatasetRead(
        dataset_name="bi_v_programme_performance",
        source="postgresql_view",
        purpose="Programme targets, actual results and achievement.",
        availability="supported",
    ),
    BiDatasetRead(
        dataset_name="bi_v_beneficiary_participation",
        source="postgresql_view",
        purpose="Aggregated programme participation without beneficiary identities.",
        availability="supported",
    ),
    BiDatasetRead(
        dataset_name="bi_v_financial_performance",
        source="postgresql_view",
        purpose="Budget and expenditure facts when the Silver contract supplies them.",
        availability="schema_only",
    ),
    BiDatasetRead(
        dataset_name="bi_v_quality_summary",
        source="postgresql_view",
        purpose="Quality scores calculated with the existing governance methodology.",
        availability="supported",
    ),
    BiDatasetRead(
        dataset_name="bi_v_quality_issues",
        source="postgresql_view",
        purpose="Quality issue status and affected-record counts.",
        availability="supported",
    ),
)


@router.get("/reports", response_model=list[BiReportRead])
def list_reports() -> list[BiReportRead]:
    return list(REPORTS)


@router.get("/reports/{report_id}", response_model=BiReportRead)
def report_detail(report_id: str) -> BiReportRead:
    report = next((item for item in REPORTS if item.report_id == report_id), None)
    if report is None:
        raise HTTPException(status_code=404, detail="Report not found.")
    return report


@router.get("/datasets", response_model=list[BiDatasetRead])
def list_datasets() -> list[BiDatasetRead]:
    return list(DATASETS)


@router.get("/refresh/status", response_model=BiRefreshStatusRead)
def refresh_status(session: DbSession) -> BiRefreshStatusRead:
    latest = session.scalar(
        select(WarehouseLoad).order_by(WarehouseLoad.started_at.desc())
    )
    successful = session.scalar(
        select(func.max(WarehouseLoad.completed_at)).where(
            WarehouseLoad.status.in_(("succeeded", "warning"))
        )
    )
    return BiRefreshStatusRead(
        status="not_configured",
        power_bi_service_configured=False,
        warehouse_ready=bool(
            latest and latest.status in {"succeeded", "warning"} and latest.completed_at
        ),
        last_warehouse_load_at=latest.completed_at if latest else None,
        last_successful_warehouse_load_at=successful,
        last_successful_power_bi_refresh_at=None,
        refresh_sequence=[
            "Data ingestion",
            "ETL processing",
            "Data quality validation",
            "Warehouse loading",
            "dbt transformations",
            "Gold dataset publication",
            "Power BI refresh",
        ],
    )


@router.get("/refresh/history", response_model=BiRefreshHistoryRead)
def refresh_history(
    session: DbSession,
    limit: Annotated[int, Query(ge=1, le=100)] = 50,
) -> BiRefreshHistoryRead:
    loads = session.scalars(
        select(WarehouseLoad)
        .order_by(WarehouseLoad.started_at.desc())
        .limit(limit)
    )
    return BiRefreshHistoryRead(
        power_bi_service_configured=False,
        power_bi_refresh_history=[],
        warehouse_load_history=[
            BiRefreshEventRead(
                source="warehouse_load",
                status=load.status,
                started_at=load.started_at,
                completed_at=load.completed_at,
                records_received=load.records_received,
                records_loaded=load.records_loaded,
                records_skipped=load.records_skipped,
                error_details=load.error_details,
            )
            for load in loads
        ],
    )


@router.post("/refresh/trigger")
def trigger_refresh() -> dict[str, str]:
    raise HTTPException(
        status_code=503,
        detail=(
            "Power BI refresh integration is not configured. "
            "Configure a tenant, workspace, dataset and credentials before triggering."
        ),
    )


@router.get("/metrics/summary", response_model=BiMetricsSummaryRead)
def metrics_summary(session: DbSession) -> BiMetricsSummaryRead:
    total_programmes = session.scalar(select(func.count()).select_from(DimProgramme)) or 0
    total_beneficiaries = (
        session.scalar(select(func.count()).select_from(DimBeneficiary)) or 0
    )
    total_participation = (
        session.scalar(
            select(func.coalesce(func.sum(FactBeneficiaryParticipation.participation_count), 0))
        )
        or 0
    )
    target, actual = session.execute(
        select(
            func.coalesce(func.sum(FactProgrammeOutcome.target_value), 0),
            func.coalesce(func.sum(FactProgrammeOutcome.actual_value), 0),
        )
    ).one()
    budget, expenditure = session.execute(
        select(
            func.coalesce(func.sum(FactExpenditure.budget_amount), 0),
            func.coalesce(func.sum(FactExpenditure.actual_expenditure), 0),
        )
    ).one()
    quality_rows = session.execute(
        select(
            QualityRuleRun.records_evaluated,
            QualityRuleRun.records_failed,
            QualityRuleRun.status,
        )
    )
    quality = aggregate(
        [
            (records_evaluated, records_failed, status)
            for records_evaluated, records_failed, status in quality_rows
        ]
    )
    total_datasets = session.scalar(
        select(func.count(func.distinct(QualityRuleRun.dataset_key)))
    ) or 0
    open_issues = (
        session.scalar(
            select(func.count()).select_from(QualityIssue).where(
                QualityIssue.status.in_(("Open", "Investigating", "In Progress"))
            )
        )
        or 0
    )
    rejected_records = (
        session.scalar(
            select(func.coalesce(func.sum(TransformationRun.records_rejected), 0))
        )
        or 0
    )
    financial_data_available = bool(
        session.scalar(select(func.count()).select_from(FactExpenditure))
    )
    return BiMetricsSummaryRead(
        total_programmes=total_programmes,
        total_beneficiaries=total_beneficiaries,
        total_participation=total_participation,
        total_target=float(target),
        total_actual=float(actual),
        achievement_percentage=(
            round(float(actual) / float(target) * 100, 2) if target else None
        ),
        total_budget=float(budget),
        actual_expenditure=float(expenditure),
        remaining_budget=float(budget) - float(expenditure),
        budget_utilisation_percentage=(
            round(float(expenditure) / float(budget) * 100, 2) if budget else None
        ),
        overall_data_quality_score=quality["score"],
        total_datasets=total_datasets,
        failed_validation_checks=quality["rules_failing"],
        open_quality_issues=open_issues,
        rejected_records=rejected_records,
        data_quality_pass_rate=quality["rule_pass_rate"],
        financial_data_available=financial_data_available,
    )
