from __future__ import annotations

import json
from pathlib import Path
from typing import Any


ROOT = Path(__file__).resolve().parent
SOURCE_MODEL = ROOT / "model.bim"


def _column(name: str, data_type: str, *, hidden: bool = False) -> dict[str, Any]:
    column: dict[str, Any] = {
        "name": name,
        "dataType": data_type,
        "sourceColumn": name,
    }
    if hidden:
        column["isHidden"] = True
    return column


def _measure(
    name: str,
    expression: list[str],
    format_string: str,
    display_folder: str = "ImpactFlow",
) -> dict[str, Any]:
    return {
        "name": name,
        "expression": expression,
        "formatString": format_string,
        "displayFolder": display_folder,
    }


def _table() -> dict[str, Any]:
    columns = [
        _column("date", "dateTime"),
        _column("year", "int64"),
        _column("quarter", "string"),
        _column("programme_name", "string"),
        _column("programme_status", "string"),
        _column("organisation", "string"),
        _column("province", "string"),
        _column("municipality", "string"),
        _column("indicator_code", "string"),
        _column("indicator_name", "string"),
        _column("indicator_unit", "string"),
        _column("target_outcome", "double"),
        _column("actual_outcome", "double"),
        _column("beneficiaries", "int64"),
        _column("target_beneficiaries", "int64"),
        _column("programme_budget_zar", "double"),
        _column("programme_expenditure_zar", "double"),
        _column("remaining_budget_zar", "double"),
        _column("budget_utilisation", "double"),
        _column("age_group", "string"),
        _column("gender", "string"),
        _column("beneficiary_type", "string"),
        _column("data_quality_score", "double"),
        _column("quality_dimension", "string"),
        _column("quality_dimension_score", "double"),
        _column("records_processed", "int64"),
        _column("valid_records", "int64"),
        _column("rejected_records", "int64"),
        _column("duplicate_records", "int64"),
        _column("quality_issue_count", "int64"),
        _column("issue_severity", "string"),
        _column("issue_reason", "string"),
        _column("pipeline_status", "string"),
        _column("source", "string"),
        _column("data_source_type", "string"),
        _column("retrieved_at", "dateTime"),
    ]
    measures = [
        _measure(
            "Total Beneficiaries",
            ["SUM(impactflow_dashboard[beneficiaries])"],
            "#,0",
            "Beneficiaries",
        ),
        _measure(
            "Active Programmes",
            [
                'CALCULATE(DISTINCTCOUNT(impactflow_dashboard[programme_name]), '
                'impactflow_dashboard[programme_status] = "Active")'
            ],
            "#,0",
            "Programme",
        ),
        _measure(
            "Programme Count",
            ["DISTINCTCOUNT(impactflow_dashboard[programme_name])"],
            "#,0",
            "Programme",
        ),
        _measure(
            "Total Budget",
            [
                "SUMX(VALUES(impactflow_dashboard[date]), "
                "SUMX(VALUES(impactflow_dashboard[programme_name]), "
                "CALCULATE(MAX(impactflow_dashboard[programme_budget_zar]))))"
            ],
            '"R" #,0',
            "Financial",
        ),
        _measure(
            "Total Expenditure",
            [
                "SUMX(VALUES(impactflow_dashboard[date]), "
                "SUMX(VALUES(impactflow_dashboard[programme_name]), "
                "CALCULATE(MAX(impactflow_dashboard[programme_expenditure_zar]))))"
            ],
            '"R" #,0',
            "Financial",
        ),
        _measure(
            "Remaining Budget",
            ["[Total Budget] - [Total Expenditure]"],
            '"R" #,0',
            "Financial",
        ),
        _measure(
            "Budget Utilisation",
            ["DIVIDE([Total Expenditure], [Total Budget])"],
            "0.0%",
            "Financial",
        ),
        _measure(
            "Target Achievement",
            [
                "AVERAGEX(VALUES(impactflow_dashboard[indicator_code]), "
                "DIVIDE(MAX(impactflow_dashboard[actual_outcome]), "
                "MAX(impactflow_dashboard[target_outcome])))"
            ],
            "0.0%",
            "Monitoring",
        ),
        _measure(
            "Performance Gap",
            ["[Target Achievement] - 1"],
            "0.0%",
            "Monitoring",
        ),
        _measure(
            "Total Indicators",
            ["DISTINCTCOUNT(impactflow_dashboard[indicator_code])"],
            "#,0",
            "Monitoring",
        ),
        _measure(
            "New Beneficiaries",
            [
                'CALCULATE(SUM(impactflow_dashboard[beneficiaries]), '
                'impactflow_dashboard[beneficiary_type] = "New")'
            ],
            "#,0",
            "Beneficiaries",
        ),
        _measure(
            "Returning Beneficiaries",
            [
                'CALCULATE(SUM(impactflow_dashboard[beneficiaries]), '
                'impactflow_dashboard[beneficiary_type] = "Returning")'
            ],
            "#,0",
            "Beneficiaries",
        ),
        _measure(
            "Records Processed",
            [
                "SUMX(VALUES(impactflow_dashboard[date]), "
                "SUMX(VALUES(impactflow_dashboard[programme_name]), "
                "CALCULATE(MAX(impactflow_dashboard[records_processed]))))"
            ],
            "#,0",
            "Data Quality",
        ),
        _measure(
            "Valid Records",
            [
                "SUMX(VALUES(impactflow_dashboard[date]), "
                "SUMX(VALUES(impactflow_dashboard[programme_name]), "
                "CALCULATE(MAX(impactflow_dashboard[valid_records]))))"
            ],
            "#,0",
            "Data Quality",
        ),
        _measure(
            "Rejected Records",
            [
                "SUMX(VALUES(impactflow_dashboard[date]), "
                "SUMX(VALUES(impactflow_dashboard[programme_name]), "
                "CALCULATE(MAX(impactflow_dashboard[rejected_records]))))"
            ],
            "#,0",
            "Data Quality",
        ),
        _measure(
            "Duplicate Records",
            [
                "SUMX(VALUES(impactflow_dashboard[date]), "
                "SUMX(VALUES(impactflow_dashboard[programme_name]), "
                "CALCULATE(MAX(impactflow_dashboard[duplicate_records]))))"
            ],
            "#,0",
            "Data Quality",
        ),
        _measure(
            "Data Quality Score",
            ["AVERAGE(impactflow_dashboard[data_quality_score])"],
            "0.0",
            "Data Quality",
        ),
        _measure(
            "Data Quality Issues",
            [
                "SUMX(VALUES(impactflow_dashboard[date]), "
                "SUMX(VALUES(impactflow_dashboard[programme_name]), "
                "CALCULATE(MAX(impactflow_dashboard[quality_issue_count]))))"
            ],
            "#,0",
            "Data Quality",
        ),
    ]
    partition_expression = [
        "let",
        '    Source = Csv.Document(File.Contents(CsvPath), '
        '[Delimiter=",", Encoding=65001, QuoteStyle=QuoteStyle.Csv]),',
        '    #"Promoted Headers" = Table.PromoteHeaders(Source, '
        "[PromoteAllScalars=true]),",
        '    #"Changed Type" = Table.TransformColumnTypes('
        '#"Promoted Headers",',
        '        {{"date", type datetime}, {"year", Int64.Type}, '
        '{"quarter", type text},',
        '         {"programme_name", type text}, '
        '{"programme_status", type text},',
        '         {"organisation", type text}, {"province", type text}, '
        '{"municipality", type text},',
        '         {"indicator_code", type text}, '
        '{"indicator_name", type text},',
        '         {"indicator_unit", type text}, '
        '{"target_outcome", type number},',
        '         {"actual_outcome", type number}, '
        '{"beneficiaries", Int64.Type},',
        '         {"target_beneficiaries", Int64.Type}, '
        '{"programme_budget_zar", type number},',
        '         {"programme_expenditure_zar", type number}, '
        '{"remaining_budget_zar", type number},',
        '         {"budget_utilisation", type number}, '
        '{"age_group", type text},',
        '         {"gender", type text}, '
        '{"beneficiary_type", type text},',
        '         {"data_quality_score", type number}, '
        '{"quality_dimension", type text},',
        '         {"quality_dimension_score", type number}, '
        '{"records_processed", Int64.Type},',
        '         {"valid_records", Int64.Type}, '
        '{"rejected_records", Int64.Type},',
        '         {"duplicate_records", Int64.Type}, '
        '{"quality_issue_count", Int64.Type},',
        '         {"issue_severity", type text}, '
        '{"issue_reason", type text},',
        '         {"pipeline_status", type text}, {"source", type text}, '
        '{"data_source_type", type text},',
        '         {"retrieved_at", type datetime}})',
        "in",
        '    #"Changed Type"',
    ]
    return {
        "name": "impactflow_dashboard",
        "columns": columns,
        "partitions": [
            {
                "name": "impactflow_dashboard",
                "mode": "import",
                "source": {
                    "type": "m",
                    "expression": partition_expression,
                },
            }
        ],
        "measures": measures,
    }


def _model() -> dict[str, Any]:
    return {
        "name": "ImpactFlow",
        "compatibilityLevel": 1600,
        "model": {
            "culture": "en-ZA",
            "dataAccessOptions": {
                "legacyRedirects": True,
                "returnErrorValuesAsNull": True,
            },
            "tables": [_table()],
            "expressions": [
                {
                    "name": "CsvPath",
                    "kind": "m",
                    "expression": '"data/impactflow-dashboard.csv"',
                }
            ],
        },
    }


def main() -> None:
    SOURCE_MODEL.write_text(
        json.dumps(_model(), indent=2) + "\n",
        encoding="utf-8",
    )


if __name__ == "__main__":
    main()
