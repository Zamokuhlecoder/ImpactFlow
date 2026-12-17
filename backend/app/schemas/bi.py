from datetime import datetime
from typing import Literal

from pydantic import BaseModel


class BiReportRead(BaseModel):
    report_id: str
    name: str
    category: str
    description: str
    status: Literal["configuration_required"]
    power_bi_url: str | None
    data_sources: list[str]
    pages: list[str]


class BiDatasetRead(BaseModel):
    dataset_name: str
    source: Literal["postgresql_view", "warehouse_table"]
    purpose: str
    availability: Literal["supported", "schema_only"]


class BiRefreshStatusRead(BaseModel):
    status: Literal["not_configured"]
    power_bi_service_configured: bool
    warehouse_ready: bool
    last_warehouse_load_at: datetime | None
    last_successful_warehouse_load_at: datetime | None
    last_successful_power_bi_refresh_at: datetime | None
    refresh_sequence: list[str]


class BiRefreshEventRead(BaseModel):
    source: Literal["warehouse_load"]
    status: str
    started_at: datetime
    completed_at: datetime | None
    records_received: int
    records_loaded: int
    records_skipped: int
    error_details: str | None


class BiRefreshHistoryRead(BaseModel):
    power_bi_service_configured: bool
    power_bi_refresh_history: list[dict[str, object]]
    warehouse_load_history: list[BiRefreshEventRead]


class BiMetricsSummaryRead(BaseModel):
    total_programmes: int
    total_beneficiaries: int
    total_participation: int
    total_target: float
    total_actual: float
    achievement_percentage: float | None
    total_budget: float
    actual_expenditure: float
    remaining_budget: float
    budget_utilisation_percentage: float | None
    overall_data_quality_score: float | None
    total_datasets: int
    failed_validation_checks: int
    open_quality_issues: int
    rejected_records: int
    data_quality_pass_rate: float | None
    financial_data_available: bool
