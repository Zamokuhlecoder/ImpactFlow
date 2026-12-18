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
) -> dict[str, Any]:
    return {
        "name": name,
        "expression": expression,
        "formatString": format_string,
        "displayFolder": "National context",
    }


def _table() -> dict[str, Any]:
    columns = [
        _column("year", "int64"),
        _column("country", "string"),
        _column("country_iso3", "string"),
        _column("indicator_code", "string"),
        _column("indicator_name", "string"),
        _column("value", "double"),
        _column("unit", "string"),
        _column("source", "string"),
        _column("source_url", "string", hidden=True),
        _column("retrieved_at", "dateTime"),
        _column("year_date", "dateTime"),
    ]
    measures = [
        _measure(
            "Population",
            [
                'CALCULATE(MAX(impactflow_trending[value]), '
                'impactflow_trending[indicator_code] = "SP.POP.TOTL")',
            ],
            "#,0",
        ),
        _measure(
            "Unemployment",
            [
                'CALCULATE(MAX(impactflow_trending[value]), '
                'impactflow_trending[indicator_code] = "SL.UEM.TOTL.ZS")',
            ],
            "0.000",
        ),
        _measure(
            "GDP per capita",
            [
                'CALCULATE(MAX(impactflow_trending[value]), '
                'impactflow_trending[indicator_code] = "NY.GDP.PCAP.CD")',
            ],
            'US$ #,0.00',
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
        '        {{"year", Int64.Type}, {"country", type text}, '
        '{"country_iso3", type text},',
        '         {"indicator_code", type text}, '
        '{"indicator_name", type text},',
        '         {"value", type number}, {"unit", type text}, '
        '{"source", type text},',
        '         {"source_url", type text}, '
        '{"retrieved_at", type datetime}}),',
        '    #"Added Year Date" = Table.AddColumn('
        '#"Changed Type", "year_date",',
        '        each #date([year], 12, 31), type date)',
        "in",
        '    #"Added Year Date"',
    ]
    return {
        "name": "impactflow_trending",
        "columns": columns,
        "partitions": [
            {
                "name": "impactflow_trending",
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
                    "expression": '"data/impactflow-trending.csv"',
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
