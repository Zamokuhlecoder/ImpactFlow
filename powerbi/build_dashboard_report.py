from __future__ import annotations

import json
from pathlib import Path
from typing import Any


ROOT = Path(__file__).resolve().parent
REPORT_PATH = ROOT / "ImpactFlow.Report" / "report.json"
PLAN_PATH = ROOT / "dashboard-plan.json"

TABLE = "impactflow_dashboard"


def _column(field: str) -> dict[str, str]:
    return {"table": TABLE, "field": field, "kind": "column"}


def _measure(field: str) -> dict[str, str]:
    return {"table": TABLE, "field": field, "kind": "measure"}


def _pos(
    x: int,
    y: int,
    width: int,
    height: int,
    z: int,
    tab_order: int,
) -> dict[str, int]:
    return {
        "x": x,
        "y": y,
        "width": width,
        "height": height,
        "z": z,
        "tabOrder": tab_order,
    }


def _visual(
    page: str,
    visual_type: str,
    title: str,
    position: dict[str, int],
    bindings: dict[str, list[dict[str, str]]],
    *,
    sort: dict[str, Any] | None = None,
    formatting: dict[str, Any] | None = None,
) -> dict[str, Any]:
    visual: dict[str, Any] = {
        "page": page,
        "visualType": visual_type,
        "title": title,
        "position": position,
        "bindings": bindings,
    }
    if sort:
        visual["sort"] = sort
    if formatting:
        visual["formatting"] = formatting
    return visual


def _card(
    page: str,
    title: str,
    measure: str,
    position: dict[str, int],
) -> dict[str, Any]:
    return _visual(
        page,
        "card",
        title,
        position,
        {"Values": [_measure(measure)]},
        formatting={
            "background": "#151027",
            "border": "#8B5CF6",
            "dropShadow": True,
            "title": {"fontColor": "#A78BFA", "fontSize": 11},
        },
    )


def _chart(
    page: str,
    visual_type: str,
    title: str,
    position: dict[str, int],
    category: str,
    measures: list[str],
    *,
    sort: dict[str, Any] | None = None,
) -> dict[str, Any]:
    return _visual(
        page,
        visual_type,
        title,
        position,
        {
            "Category": [_column(category)],
            "Y": [_measure(measure) for measure in measures],
        },
        sort=sort,
        formatting={
            "background": "#100C20",
            "border": "#8B5CF6",
            "dropShadow": True,
            "dataLabels": True,
            "title": {"fontColor": "#F5F3FF", "fontSize": 12},
        },
    )


def _donut(
    page: str,
    title: str,
    position: dict[str, int],
    category: str,
    measure: str,
) -> dict[str, Any]:
    return _visual(
        page,
        "donutChart",
        title,
        position,
        {
            "Category": [_column(category)],
            "Values": [_measure(measure)],
        },
        formatting={
            "background": "#100C20",
            "border": "#8B5CF6",
            "dropShadow": True,
            "dataLabels": True,
            "title": {"fontColor": "#F5F3FF", "fontSize": 12},
        },
    )


def _table(
    page: str,
    title: str,
    position: dict[str, int],
    fields: list[dict[str, str]],
) -> dict[str, Any]:
    return _visual(
        page,
        "table",
        title,
        position,
        {"Values": fields},
        formatting={
            "background": "#100C20",
            "border": "#8B5CF6",
            "dropShadow": True,
            "title": {"fontColor": "#F5F3FF", "fontSize": 12},
        },
    )


def _slicer(
    page: str,
    title: str,
    position: dict[str, int],
    field: str,
) -> dict[str, Any]:
    return _visual(
        page,
        "slicer",
        title,
        position,
        {"Values": [_column(field)]},
        formatting={
            "background": "#151027",
            "border": "#8B5CF6",
            "slicerMode": "Dropdown",
            "title": {"fontColor": "#A78BFA", "fontSize": 11},
        },
    )


def _page_config(name: str, title: str, description: str) -> str:
    config = {
        "name": name,
        "layouts": [
            {
                "id": 0,
                "position": {
                    "x": 0,
                    "y": 0,
                    "z": 0,
                    "width": 1280,
                    "height": 720,
                    "tabOrder": 0,
                },
            }
        ],
        "singleVisual": {
            "visualType": "textbox",
            "drillFilterOtherVisuals": True,
            "objects": {
                "general": [
                    {
                        "properties": {
                            "paragraphs": [
                                {
                                    "textRuns": [
                                        {
                                            "value": title,
                                            "textStyle": {
                                                "fontWeight": "bold",
                                                "fontSize": "26pt",
                                                "color": "#F5F3FF",
                                            },
                                        }
                                    ]
                                },
                                {
                                    "textRuns": [
                                        {
                                            "value": description,
                                            "textStyle": {
                                                "fontSize": "11pt",
                                                "color": "#A5A0B8",
                                            },
                                        }
                                    ]
                                },
                            ]
                        }
                    }
                ]
            },
        },
    }
    return json.dumps(config, ensure_ascii=False)


def _section(name: str, display_name: str, description: str) -> dict[str, Any]:
    return {
        "id": 0,
        "name": name,
        "displayName": display_name,
        "filters": "[]",
        "ordinal": 0,
        "visualContainers": [],
        "config": _page_config(name, display_name, description),
    }


def _base_visuals(page: str) -> list[dict[str, Any]]:
    cards = [
        _card(page, "Total Beneficiaries", "Total Beneficiaries", _pos(24, 92, 270, 94, 10, 0)),
        _card(page, "Active Programmes", "Active Programmes", _pos(338, 92, 270, 94, 11, 1)),
        _card(page, "Total Budget", "Total Budget", _pos(652, 92, 270, 94, 12, 2)),
        _card(page, "Total Expenditure", "Total Expenditure", _pos(966, 92, 270, 94, 13, 3)),
    ]
    slicers = [
        _slicer(page, "Date", _pos(24, 526, 390, 88, 20, 10), "date"),
        _slicer(page, "Programme", _pos(446, 526, 390, 88, 21, 11), "programme_name"),
        _slicer(page, "Province", _pos(868, 526, 388, 88, 22, 12), "province"),
    ]
    return cards + slicers


def _executive_overview() -> list[dict[str, Any]]:
    page = "Executive Overview"
    visuals = _base_visuals(page)
    visuals += [
        _chart(page, "lineChart", "Beneficiaries over time", _pos(24, 216, 390, 280, 30, 4), "date", ["Total Beneficiaries"]),
        _chart(page, "clusteredBarChart", "Beneficiaries by programme", _pos(446, 216, 390, 280, 31, 5), "programme_name", ["Total Beneficiaries"]),
        _donut(page, "Programme status", _pos(868, 216, 388, 280, 32, 6), "programme_status", "Programme Count"),
        _table(page, "Executive programme summary", _pos(24, 624, 1232, 74, 40, 13), [
            _column("programme_name"),
            _measure("Total Beneficiaries"),
            _measure("Target Achievement"),
            _measure("Budget Utilisation"),
        ]),
    ]
    return visuals


def _programme_performance() -> list[dict[str, Any]]:
    page = "Programme Performance"
    visuals = _base_visuals(page)
    visuals += [
        _chart(page, "clusteredBarChart", "Target achievement ranking", _pos(24, 216, 390, 280, 30, 4), "programme_name", ["Target Achievement"]),
        _chart(page, "lineChart", "Beneficiary trend", _pos(446, 216, 390, 280, 31, 5), "date", ["Total Beneficiaries"]),
        _donut(page, "Programme status", _pos(868, 216, 388, 280, 32, 6), "programme_status", "Programme Count"),
        _table(page, "Programme detail", _pos(24, 624, 1232, 74, 40, 13), [
            _column("programme_name"),
            _column("programme_status"),
            _measure("Total Beneficiaries"),
            _measure("Target Achievement"),
            _measure("Budget Utilisation"),
        ]),
    ]
    return visuals


def _monitoring_evaluation() -> list[dict[str, Any]]:
    page = "Monitoring & Evaluation"
    visuals = _base_visuals(page)
    visuals += [
        _chart(page, "clusteredBarChart", "Target vs actual achievement", _pos(24, 216, 390, 280, 30, 4), "indicator_name", ["Target Achievement"]),
        _chart(page, "lineChart", "Progress over time", _pos(446, 216, 390, 280, 31, 5), "date", ["Target Achievement"]),
        _donut(page, "Programme status", _pos(868, 216, 388, 280, 32, 6), "programme_status", "Programme Count"),
        _table(page, "Indicator performance", _pos(24, 624, 1232, 74, 40, 13), [
            _column("indicator_name"),
            _column("indicator_unit"),
            _measure("Target Achievement"),
            _measure("Performance Gap"),
        ]),
    ]
    return visuals


def _beneficiary_insights() -> list[dict[str, Any]]:
    page = "Beneficiary Insights"
    visuals = _base_visuals(page)
    visuals += [
        _chart(page, "lineChart", "Participation trend", _pos(24, 216, 390, 280, 30, 4), "date", ["Total Beneficiaries"]),
        _chart(page, "clusteredBarChart", "Participation by province", _pos(446, 216, 390, 280, 31, 5), "province", ["Total Beneficiaries"]),
        _chart(page, "clusteredBarChart", "Participation by age group", _pos(868, 216, 388, 280, 32, 6), "age_group", ["Total Beneficiaries"]),
        _table(page, "Beneficiary profile", _pos(24, 624, 1232, 74, 40, 13), [
            _column("age_group"),
            _column("gender"),
            _column("beneficiary_type"),
            _measure("Total Beneficiaries"),
        ]),
    ]
    return visuals


def _financial_performance() -> list[dict[str, Any]]:
    page = "Financial Performance"
    visuals = _base_visuals(page)
    visuals += [
        _chart(page, "clusteredBarChart", "Budget versus expenditure", _pos(24, 216, 390, 280, 30, 4), "programme_name", ["Total Budget", "Total Expenditure"]),
        _chart(page, "lineChart", "Expenditure trend", _pos(446, 216, 390, 280, 31, 5), "date", ["Total Expenditure"]),
        _chart(page, "clusteredBarChart", "Budget utilisation ranking", _pos(868, 216, 388, 280, 32, 6), "programme_name", ["Budget Utilisation"]),
        _table(page, "Financial programme comparison", _pos(24, 624, 1232, 74, 40, 13), [
            _column("programme_name"),
            _measure("Total Budget"),
            _measure("Total Expenditure"),
            _measure("Remaining Budget"),
            _measure("Budget Utilisation"),
        ]),
    ]
    return visuals


def _data_quality() -> list[dict[str, Any]]:
    page = "Data Quality & Governance"
    visuals = _base_visuals(page)
    visuals += [
        _chart(page, "lineChart", "Data quality trend", _pos(24, 216, 390, 280, 30, 4), "date", ["Data Quality Score"]),
        _chart(page, "clusteredBarChart", "Issues by severity", _pos(446, 216, 390, 280, 31, 5), "issue_severity", ["Data Quality Issues"]),
        _chart(page, "clusteredBarChart", "Quality dimensions", _pos(868, 216, 388, 280, 32, 6), "quality_dimension", ["Data Quality Score"]),
        _table(page, "Quality issue analysis", _pos(24, 624, 1232, 74, 40, 13), [
            _column("issue_severity"),
            _column("issue_reason"),
            _column("pipeline_status"),
            _measure("Rejected Records"),
            _measure("Duplicate Records"),
        ]),
    ]
    return visuals


def _geographic_insights() -> list[dict[str, Any]]:
    page = "Geographic Insights"
    visuals = _base_visuals(page)
    visuals += [
        _chart(page, "clusteredBarChart", "Beneficiaries by province", _pos(24, 216, 390, 280, 30, 4), "province", ["Total Beneficiaries"]),
        _chart(page, "clusteredBarChart", "Participation by municipality", _pos(446, 216, 390, 280, 31, 5), "municipality", ["Total Beneficiaries"]),
        _chart(page, "clusteredBarChart", "Programme performance by province", _pos(868, 216, 388, 280, 32, 6), "province", ["Target Achievement"]),
        _table(page, "Geographic programme summary", _pos(24, 624, 1232, 74, 40, 13), [
            _column("province"),
            _column("municipality"),
            _measure("Programme Count"),
            _measure("Total Beneficiaries"),
            _measure("Target Achievement"),
        ]),
    ]
    return visuals


def _write_report() -> None:
    report = json.loads(REPORT_PATH.read_text(encoding="utf-8"))
    pages = [
        ("ExecutiveOverview", "Executive Overview", "Portfolio performance, beneficiaries, budget and management attention."),
        ("ProgrammePerformance", "Programme Performance", "Programme-level delivery, ranking and performance gaps."),
        ("MonitoringEvaluation", "Monitoring & Evaluation", "Indicator targets, actual results and progress over time."),
        ("BeneficiaryInsights", "Beneficiary Insights", "Participation by programme, province, age group and beneficiary type."),
        ("FinancialPerformance", "Financial Performance", "Budget, expenditure, utilisation and programme-level financial comparison."),
        ("DataQualityGovernance", "Data Quality & Governance", "Quality, validity, duplication, rejection and pipeline health."),
        ("GeographicInsights", "Geographic Insights", "Programme reach and performance by province and municipality."),
    ]
    report["sections"] = [
        _section(name, display_name, description)
        for name, display_name, description in pages
    ]
    report["config"] = json.dumps(
        {
            "version": "5.59",
            "themeCollection": {
                "baseTheme": {
                    "name": "CY24SU06",
                    "reportVersionAtImport": "5.59",
                    "type": "SharedResources",
                }
            },
            "activeSectionIndex": 0,
            "defaultDrillFilterOtherVisuals": True,
            "linguisticSchemaSyncVersion": 2,
            "settings": {
                "useStylableVisualContainerHeader": True,
                "exportDataMode": 1,
                "useEnhancedTooltips": True,
            },
        },
        ensure_ascii=False,
    )
    REPORT_PATH.write_text(
        json.dumps(report, indent=2, ensure_ascii=False) + "\n",
        encoding="utf-8",
    )


def _write_plan() -> None:
    plan = {
        "theme": {
            "background": "#080611",
            "fontFamily": "Segoe UI",
            "fontSize": 10,
            "dataLabels": True,
            "dataColors": [
                "#8B5CF6",
                "#A78BFA",
                "#E879F9",
                "#22C55E",
                "#FACC15",
                "#F43F5E",
            ],
            "title": {"fontColor": "#F5F3FF", "fontSize": 12},
            "slicer": {"fill": "#151027", "font": "#F5F3FF"},
        },
        "page_background": True,
        "visuals": (
            _executive_overview()
            + _programme_performance()
            + _monitoring_evaluation()
            + _beneficiary_insights()
            + _financial_performance()
            + _data_quality()
            + _geographic_insights()
        ),
    }
    PLAN_PATH.write_text(
        json.dumps(plan, indent=2, ensure_ascii=False) + "\n",
        encoding="utf-8",
    )


def main() -> None:
    _write_report()
    _write_plan()


if __name__ == "__main__":
    main()
