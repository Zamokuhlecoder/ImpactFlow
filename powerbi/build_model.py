from __future__ import annotations

import json
from pathlib import Path
from typing import Any


ROOT = Path(__file__).resolve().parent
SOURCE_MODEL = ROOT / "model.bim"
PROJECT_MODEL = ROOT / "ImpactFlow.SemanticModel" / "model.bim"


def _m_expression(table_name: str) -> list[str]:
    kind = "View" if table_name.startswith("bi_v_") else "Table"
    return [
        "let",
        "    Source = PostgreSQL.Database(Server, Database)",
        "    SelectedSchema = Source{[Name=Schema,Kind=\"Schema\"]}[Data]",
        f'    SelectedTable = SelectedSchema{{[Name="{table_name}",Kind="{kind}"]}}[Data]',
        "in",
        "    SelectedTable",
    ]


def _column(name: str, data_type: str, *, hidden: bool = False) -> dict[str, Any]:
    column: dict[str, Any] = {
        "name": name,
        "dataType": data_type,
        "sourceColumn": name,
    }
    if hidden:
        column["isHidden"] = True
    return column


def _view_tables() -> list[dict[str, Any]]:
    definitions = {
        "bi_v_programme_performance": [
            _column("outcome_key", "int64", hidden=True),
            _column("programme_id", "string"),
            _column("programme_name", "string"),
            _column("programme_category", "string"),
            _column("programme_status", "string"),
            _column("province", "string"),
            _column("indicator_id", "string"),
            _column("indicator_name", "string"),
            _column("indicator_category", "string"),
            _column("measurement_unit", "string"),
            _column("outcome_date", "dateTime"),
            _column("year", "int64"),
            _column("quarter", "int64"),
            _column("month", "int64"),
            _column("month_name", "string"),
            _column("baseline_value", "double"),
            _column("target_value", "double"),
            _column("actual_value", "double"),
            _column("achievement_percentage", "double"),
        ],
        "bi_v_beneficiary_participation": [
            _column("programme_id", "string"),
            _column("programme_name", "string"),
            _column("programme_category", "string"),
            _column("programme_status", "string"),
            _column("province", "string"),
            _column("participation_date", "dateTime"),
            _column("year", "int64"),
            _column("quarter", "int64"),
            _column("month", "int64"),
            _column("month_name", "string"),
            _column("participation_count", "int64"),
            _column("active_beneficiaries", "int64"),
        ],
        "bi_v_financial_performance": [
            _column("expenditure_key", "int64", hidden=True),
            _column("programme_id", "string"),
            _column("programme_name", "string"),
            _column("programme_category", "string"),
            _column("programme_status", "string"),
            _column("organisation_id", "string"),
            _column("organisation_name", "string"),
            _column("organisation_type", "string"),
            _column("province", "string"),
            _column("expenditure_date", "dateTime"),
            _column("year", "int64"),
            _column("quarter", "int64"),
            _column("month", "int64"),
            _column("month_name", "string"),
            _column("budget_amount", "double"),
            _column("actual_expenditure", "double"),
            _column("remaining_budget", "double"),
        ],
        "bi_v_quality_summary": [
            _column("dataset_key", "string"),
            _column("dimension", "string"),
            _column("records_evaluated", "int64"),
            _column("records_failed", "int64"),
            _column("quality_score", "double"),
            _column("validation_checks", "int64"),
            _column("failed_checks", "int64"),
        ],
        "bi_v_quality_issues": [
            _column("id", "int64", hidden=True),
            _column("title", "string"),
            _column("dataset_key", "string"),
            _column("source_name", "string"),
            _column("severity", "string"),
            _column("affected_records", "int64"),
            _column("status", "string"),
            _column("detected_at", "dateTime"),
            _column("resolved_at", "dateTime"),
        ],
        "bi_v_refresh_status": [
            _column("warehouse_load_id", "int64", hidden=True),
            _column("warehouse_load_status", "string"),
            _column("records_received", "int64"),
            _column("records_loaded", "int64"),
            _column("records_skipped", "int64"),
            _column("error_details", "string"),
            _column("started_at", "dateTime"),
            _column("completed_at", "dateTime"),
            _column("last_successful_warehouse_load_at", "dateTime"),
            _column("warehouse_ready", "boolean"),
        ],
    }
    return [{"name": name, "columns": columns} for name, columns in definitions.items()]


def _measure(
    name: str,
    expression: list[str],
    *,
    display_folder: str,
    format_string: str,
) -> dict[str, Any]:
    return {
        "name": name,
        "expression": expression,
        "formatString": format_string,
        "displayFolder": display_folder,
    }


def _measures() -> dict[str, list[dict[str, Any]]]:
    return {
        "dim_beneficiary": [
            _measure(
                "Total Beneficiaries",
                ["DISTINCTCOUNT(dim_beneficiary[beneficiary_id])"],
                display_folder="Beneficiary",
                format_string="0",
            ),
            _measure(
                "Total Participation",
                ["SUM(fact_beneficiary_participation[participation_count])"],
                display_folder="Beneficiary",
                format_string="0",
            ),
            _measure(
                "Programme Attendance",
                [
                    "CALCULATE(",
                    "    [Total Participation],",
                    '    fact_beneficiary_participation[attendance_status] = "Attended"',
                    ")",
                ],
                display_folder="Beneficiary",
                format_string="0",
            ),
            _measure(
                "Programme Completion",
                [
                    "CALCULATE(",
                    "    [Total Participation],",
                    '    fact_beneficiary_participation[attendance_status] = "Completed"',
                    ")",
                ],
                display_folder="Beneficiary",
                format_string="0",
            ),
            _measure(
                "Active Beneficiaries",
                ["DISTINCTCOUNT(dim_beneficiary[beneficiary_id])"],
                display_folder="Beneficiary",
                format_string="0",
            ),
        ],
        "dim_programme": [
            _measure(
                "Total Programmes",
                ["DISTINCTCOUNT(dim_programme[programme_id])"],
                display_folder="Programme Performance",
                format_string="0",
            ),
            _measure(
                "Total Indicators",
                ["DISTINCTCOUNT(dim_indicator[indicator_id])"],
                display_folder="Programme Performance",
                format_string="0",
            ),
            _measure(
                "Total Target",
                ["SUM(fact_programme_outcomes[target_value])"],
                display_folder="Programme Performance",
                format_string="0",
            ),
            _measure(
                "Total Actual",
                ["SUM(fact_programme_outcomes[actual_value])"],
                display_folder="Programme Performance",
                format_string="0",
            ),
            _measure(
                "Achievement Percentage",
                ["DIVIDE([Total Actual], [Total Target], 0) * 100"],
                display_folder="Programme Performance",
                format_string="0.0",
            ),
            _measure(
                "Programme Performance Status",
                [
                    "SWITCH(",
                    "    TRUE(),",
                    '    [Total Target] = 0, "Target unavailable",',
                    '    [Achievement Percentage] >= 100, "On target",',
                    '    "Below target"',
                    ")",
                ],
                display_folder="Programme Performance",
                format_string="General",
            ),
        ],
        "fact_expenditure": [
            _measure(
                "Total Budget",
                ["SUM(fact_expenditure[budget_amount])"],
                display_folder="Financial",
                format_string="R #,0.00",
            ),
            _measure(
                "Actual Expenditure",
                ["SUM(fact_expenditure[actual_expenditure])"],
                display_folder="Financial",
                format_string="R #,0.00",
            ),
            _measure(
                "Remaining Budget",
                ["[Total Budget] - [Actual Expenditure]"],
                display_folder="Financial",
                format_string="R #,0.00",
            ),
            _measure(
                "Budget Utilisation Percentage",
                ["DIVIDE([Actual Expenditure], [Total Budget], 0) * 100"],
                display_folder="Financial",
                format_string="0.0",
            ),
        ],
        "bi_v_quality_summary": [
            _measure(
                "Overall Data Quality Score",
                [
                    "DIVIDE(",
                    "    SUM(bi_v_quality_summary[records_evaluated])",
                    "        - SUM(bi_v_quality_summary[records_failed]),",
                    "    SUM(bi_v_quality_summary[records_evaluated]),",
                    "    BLANK()",
                    ") * 100",
                ],
                display_folder="Data Quality",
                format_string="0.0",
            ),
            _measure(
                "Total Datasets",
                ["DISTINCTCOUNT(bi_v_quality_summary[dataset_key])"],
                display_folder="Data Quality",
                format_string="0",
            ),
            _measure(
                "Failed Validation Checks",
                ["SUM(bi_v_quality_summary[failed_checks])"],
                display_folder="Data Quality",
                format_string="0",
            ),
            _measure(
                "Open Quality Issues",
                [
                    "CALCULATE(",
                    "    COUNTROWS(bi_v_quality_issues),",
                    '    bi_v_quality_issues[status] IN {"Open", "Investigating", "In Progress"}',
                    ")",
                ],
                display_folder="Data Quality",
                format_string="0",
            ),
            _measure(
                "Rejected Records",
                ["SUM(bi_v_quality_summary[records_failed])"],
                display_folder="Data Quality",
                format_string="0",
            ),
            _measure(
                "Data Quality Pass Rate",
                [
                    "DIVIDE(",
                    "    SUM(bi_v_quality_summary[validation_checks])",
                    "        - [Failed Validation Checks],",
                    "    SUM(bi_v_quality_summary[validation_checks]),",
                    "    BLANK()",
                    ") * 100",
                ],
                display_folder="Data Quality",
                format_string="0.0",
            ),
        ],
        "dim_date": [
            _measure(
                "Monthly Participation",
                [
                    "CALCULATE(",
                    "    [Total Participation],",
                    "    DATESMTD(dim_date[full_date])",
                    ")",
                ],
                display_folder="Time Intelligence",
                format_string="0",
            ),
            _measure(
                "Quarterly Performance",
                [
                    "DIVIDE(",
                    "    CALCULATE([Total Actual], DATESQTD(dim_date[full_date])),",
                    "    CALCULATE([Total Target], DATESQTD(dim_date[full_date])),",
                    "    0",
                    ") * 100",
                ],
                display_folder="Time Intelligence",
                format_string="0.0",
            ),
            _measure(
                "Year-to-Date Expenditure",
                [
                    "CALCULATE(",
                    "    [Actual Expenditure],",
                    "    DATESYTD(dim_date[full_date])",
                    ")",
                ],
                display_folder="Time Intelligence",
                format_string="R #,0.00",
            ),
            _measure(
                "Year-over-Year Performance",
                [
                    "DIVIDE(",
                    "    [Achievement Percentage]",
                    "        - CALCULATE(",
                    "            [Achievement Percentage],",
                    "            SAMEPERIODLASTYEAR(dim_date[full_date])",
                    "        ),",
                    "    CALCULATE(",
                    "        [Achievement Percentage],",
                    "        SAMEPERIODLASTYEAR(dim_date[full_date])",
                    "    ),",
                    "    0",
                    ") * 100",
                ],
                display_folder="Time Intelligence",
                format_string="0.0",
            ),
            _measure(
                "Monthly Programme Outcomes",
                [
                    "CALCULATE(",
                    "    [Total Actual],",
                    "    DATESMTD(dim_date[full_date])",
                    ")",
                ],
                display_folder="Time Intelligence",
                format_string="0",
            ),
        ],
    }


def build_model() -> dict[str, Any]:
    model = json.loads(SOURCE_MODEL.read_text(encoding="utf-8"))
    model_tables = model["model"]["tables"]

    existing_names = {table["name"] for table in model_tables}
    model_tables.extend(
        table
        for table in _view_tables()
        if table["name"] not in existing_names
    )

    for table in model_tables:
        table["partitions"] = [
            {
                "name": table["name"],
                "mode": "import",
                "source": {
                    "type": "m",
                    "expression": _m_expression(table["name"]),
                },
            }
        ]

    measures = _measures()
    for table in model_tables:
        table_measures = measures.get(table["name"])
        if table_measures:
            table["measures"] = table_measures

    date_table = next(table for table in model_tables if table["name"] == "dim_date")
    date_table.pop("isDateTable", None)
    date_table["hierarchies"] = [
        {
            "name": "Date Hierarchy",
            "levels": [
                {"name": "Year", "column": "year", "ordinal": 0},
                {"name": "Quarter", "column": "quarter", "ordinal": 1},
                {"name": "Month", "column": "month_name", "ordinal": 2},
                {"name": "Date", "column": "full_date", "ordinal": 3},
            ],
        }
    ]

    location_table = next(
        table for table in model_tables if table["name"] == "dim_location"
    )
    location_table["hierarchies"] = [
        {
            "name": "Geography",
            "levels": [
                {"name": "Province", "column": "province", "ordinal": 0},
                {"name": "District", "column": "district", "ordinal": 1},
                {"name": "Municipality", "column": "municipality", "ordinal": 2},
                {"name": "Location", "column": "location_name", "ordinal": 3},
            ],
        }
    ]

    for table in model_tables:
        if table["name"].startswith("fact_") or table["name"] == "dim_beneficiary":
            table["isHidden"] = True

    for relationship in model["model"]["relationships"]:
        relationship["fromCardinality"] = "many"
        relationship["toCardinality"] = "one"
        relationship["securityFilteringBehavior"] = "none"

    model["model"]["expressions"] = [
        {
            "name": "Server",
            "kind": "m",
            "expression": '"localhost"',
        },
        {
            "name": "Database",
            "kind": "m",
            "expression": '"impactflow"',
        },
        {
            "name": "Schema",
            "kind": "m",
            "expression": '"public"',
        },
    ]
    return model


def write_model(path: Path, model: dict[str, Any]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(
        json.dumps(model, indent=2, ensure_ascii=True) + "\n",
        encoding="utf-8",
    )


def main() -> None:
    model = build_model()
    write_model(SOURCE_MODEL, model)
    write_model(PROJECT_MODEL, model)


if __name__ == "__main__":
    main()
