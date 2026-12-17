"""Add curated Power BI reporting views.

Revision ID: 0011_phase8_power_bi_views
Revises: 0010_phase7_revoked_sessions
"""

from collections.abc import Sequence

from alembic import op

revision: str = "0011_phase8_power_bi_views"
down_revision: str | None = "0010_phase7_revoked_sessions"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.execute(
        """
        CREATE VIEW bi_v_programme_performance AS
        SELECT
            f.outcome_key,
            p.programme_id,
            p.programme_name,
            p.programme_category,
            p.programme_status,
            l.province,
            i.indicator_id,
            i.indicator_name,
            i.indicator_category,
            i.measurement_unit,
            d.full_date AS outcome_date,
            d.year,
            d.quarter,
            d.month,
            d.month_name,
            f.baseline_value,
            f.target_value,
            f.actual_value,
            f.achievement_percentage
        FROM fact_programme_outcomes f
        JOIN dim_programme p ON p.programme_key = f.programme_key
        JOIN dim_location l ON l.location_key = f.location_key
        JOIN dim_indicator i ON i.indicator_key = f.indicator_key
        JOIN dim_date d ON d.date_key = f.date_key
        """
    )
    op.execute(
        """
        CREATE VIEW bi_v_beneficiary_participation AS
        SELECT
            p.programme_id,
            p.programme_name,
            p.programme_category,
            p.programme_status,
            l.province,
            d.full_date AS participation_date,
            d.year,
            d.quarter,
            d.month,
            d.month_name,
            SUM(f.participation_count) AS participation_count,
            COUNT(DISTINCT f.beneficiary_key) AS active_beneficiaries
        FROM fact_beneficiary_participation f
        JOIN dim_programme p ON p.programme_key = f.programme_key
        JOIN dim_location l ON l.location_key = f.location_key
        JOIN dim_date d ON d.date_key = f.date_key
        GROUP BY
            p.programme_id,
            p.programme_name,
            p.programme_category,
            p.programme_status,
            l.province,
            d.full_date,
            d.year,
            d.quarter,
            d.month,
            d.month_name
        """
    )
    op.execute(
        """
        CREATE VIEW bi_v_financial_performance AS
        SELECT
            f.expenditure_key,
            p.programme_id,
            p.programme_name,
            p.programme_category,
            p.programme_status,
            o.organisation_id,
            o.organisation_name,
            o.organisation_type,
            l.province,
            d.full_date AS expenditure_date,
            d.year,
            d.quarter,
            d.month,
            d.month_name,
            f.budget_amount,
            f.actual_expenditure,
            f.remaining_budget
        FROM fact_expenditure f
        JOIN dim_programme p ON p.programme_key = f.programme_key
        JOIN dim_organisation o ON o.organisation_key = f.organisation_key
        JOIN dim_location l ON l.location_key = f.location_key
        JOIN dim_date d ON d.date_key = f.date_key
        """
    )
    op.execute(
        """
        CREATE VIEW bi_v_quality_rule_runs AS
        SELECT
            r.id,
            r.batch_id,
            r.dataset_key,
            r.dimension,
            r.rule_name,
            r.records_evaluated,
            r.records_failed,
            r.pass_rate,
            r.status,
            r.transformation_run_id,
            r.trigger,
            r.executed_at
        FROM quality_rule_runs r
        """
    )
    op.execute(
        """
        CREATE VIEW bi_v_quality_issues AS
        SELECT
            i.id,
            i.title,
            i.dataset_key,
            i.source_name,
            i.severity,
            i.affected_records,
            i.status,
            i.detected_at,
            i.resolved_at
        FROM quality_issues i
        """
    )
    op.execute(
        """
        CREATE VIEW bi_v_quality_summary AS
        SELECT
            dataset_key,
            dimension,
            SUM(records_evaluated) AS records_evaluated,
            SUM(records_failed) AS records_failed,
            CASE
                WHEN SUM(records_evaluated) = 0 THEN NULL
                ELSE ROUND(
                    CAST(
                        SUM(records_evaluated) - SUM(records_failed)
                        AS NUMERIC
                    )
                    / SUM(records_evaluated) * 100,
                    2
                )
            END AS quality_score,
            COUNT(*) AS validation_checks,
            COUNT(*) FILTER (WHERE status = 'fail') AS failed_checks
        FROM quality_rule_runs
        GROUP BY dataset_key, dimension
        """
    )
    op.execute(
        """
        CREATE VIEW bi_v_refresh_status AS
        SELECT
            w.id AS warehouse_load_id,
            w.status AS warehouse_load_status,
            w.records_received,
            w.records_loaded,
            w.records_skipped,
            w.error_details,
            w.started_at,
            w.completed_at,
            (
                SELECT MAX(completed_at)
                FROM warehouse_loads
                WHERE status IN ('succeeded', 'warning')
            ) AS last_successful_warehouse_load_at,
            CASE
                WHEN w.status IN ('succeeded', 'warning') THEN TRUE
                ELSE FALSE
            END AS warehouse_ready
        FROM warehouse_loads w
        WHERE w.id = (
            SELECT id
            FROM warehouse_loads
            ORDER BY started_at DESC
            LIMIT 1
        )
        """
    )


def downgrade() -> None:
    for view_name in (
        "bi_v_refresh_status",
        "bi_v_quality_summary",
        "bi_v_quality_issues",
        "bi_v_quality_rule_runs",
        "bi_v_financial_performance",
        "bi_v_beneficiary_participation",
        "bi_v_programme_performance",
    ):
        op.execute(f"DROP VIEW IF EXISTS {view_name}")
