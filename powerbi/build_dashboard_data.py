from __future__ import annotations

import csv
import random
from datetime import date
from pathlib import Path


ROOT = Path(__file__).resolve().parent
OUTPUT = ROOT / "data" / "impactflow-dashboard.csv"

PROGRAMMES = [
    ("Youth Skills Accelerator", "Active", "ImpactFlow North"),
    ("Rural Health Outreach", "Active", "ImpactFlow Central"),
    ("Water & Sanitation Upgrade", "Active", "ImpactFlow South"),
    ("Community Food Security", "At Risk", "ImpactFlow Central"),
    ("Digital Learning Access", "Active", "ImpactFlow North"),
    ("Women Enterprise Support", "Active", "ImpactFlow South"),
    ("Climate Resilience Programme", "At Risk", "ImpactFlow Central"),
    ("Early Childhood Development", "Active", "ImpactFlow North"),
    ("Disability Inclusion Initiative", "Completed", "ImpactFlow South"),
    ("Social Protection Navigation", "Active", "ImpactFlow Central"),
]

LOCATIONS = [
    ("Gauteng", "Synthetic Metro A"),
    ("Western Cape", "Synthetic Metro B"),
    ("KwaZulu-Natal", "Synthetic District C"),
    ("Eastern Cape", "Synthetic District D"),
    ("Limpopo", "Synthetic District E"),
    ("Mpumalanga", "Synthetic District F"),
    ("Free State", "Synthetic District G"),
    ("North West", "Synthetic District H"),
    ("Northern Cape", "Synthetic District I"),
]

INDICATORS = [
    ("OUTCOME_INDEX", "Programme outcome index", "percent"),
    ("BENEFICIARY_REACH", "Beneficiary reach", "people"),
    ("SERVICE_COMPLETION", "Service completion", "percent"),
]

AGE_GROUPS = ["0-17", "18-24", "25-44", "45-64", "65+"]
GENDERS = ["Female", "Male", "Non-binary / undisclosed"]
BENEFICIARY_TYPES = ["New", "Returning"]
QUALITY_DIMENSIONS = ["Completeness", "Validity", "Uniqueness", "Consistency"]
QUALITY_REASONS = [
    "Missing optional field",
    "Unexpected category",
    "Duplicate record",
    "Cross-field inconsistency",
]
PIPELINE_STATUSES = ["Succeeded", "Succeeded", "Succeeded", "Review Required"]

FIELDNAMES = [
    "date",
    "year",
    "quarter",
    "programme_name",
    "programme_status",
    "organisation",
    "province",
    "municipality",
    "indicator_code",
    "indicator_name",
    "indicator_unit",
    "target_outcome",
    "actual_outcome",
    "beneficiaries",
    "target_beneficiaries",
    "programme_budget_zar",
    "programme_expenditure_zar",
    "remaining_budget_zar",
    "budget_utilisation",
    "age_group",
    "gender",
    "beneficiary_type",
    "data_quality_score",
    "quality_dimension",
    "quality_dimension_score",
    "records_processed",
    "valid_records",
    "rejected_records",
    "duplicate_records",
    "quality_issue_count",
    "issue_severity",
    "issue_reason",
    "pipeline_status",
    "source",
    "data_source_type",
    "retrieved_at",
]


def _row(
    rng: random.Random,
    programme_index: int,
    year: int,
    quarter: int,
    indicator_index: int,
    age_index: int,
    gender_index: int,
    beneficiary_type_index: int,
    quality_dimension_index: int,
) -> dict[str, object]:
    programme, status, organisation = PROGRAMMES[programme_index]
    province, municipality = LOCATIONS[programme_index % len(LOCATIONS)]
    indicator_code, indicator_name, indicator_unit = INDICATORS[indicator_index]

    period = date(year, (quarter - 1) * 3 + 1, 1)
    target = (
        82 + (programme_index % 5) * 2 + indicator_index
        if indicator_unit == "percent"
        else 900 + programme_index * 80 + year - 2021
    )
    actual = target * (
        0.79
        + 0.035 * quarter
        + 0.008 * (year - 2021)
        + (programme_index % 4) * 0.012
        + rng.uniform(-0.035, 0.035)
    )

    base_beneficiaries = 600 + programme_index * 95 + (year - 2021) * 45
    age_share = [0.19, 0.22, 0.27, 0.20, 0.12][age_index]
    gender_share = [0.52, 0.46, 0.02][gender_index]
    type_share = [0.62, 0.38][beneficiary_type_index]
    beneficiaries = max(
        1,
        round(
            base_beneficiaries
            * age_share
            * gender_share
            * type_share
            * (1 + quarter * 0.025)
        ),
    )

    budget = 1_800_000 + programme_index * 280_000 + year * 18_000
    expenditure = budget * (
        0.22
        + quarter * 0.13
        + (programme_index % 3) * 0.025
        + rng.uniform(-0.025, 0.025)
    )
    expenditure = min(expenditure, budget * 1.05)

    quality_dimension_score = max(
        60,
        min(
            99,
            87
            + quality_dimension_index * 1.2
            - (programme_index % 4) * 1.7
            + rng.uniform(-4.5, 4.5),
        ),
    )
    data_quality_score = max(
        60,
        min(
            99,
            86
            + (year - 2021) * 1.1
            - (programme_index % 5) * 1.2
            + rng.uniform(-3.5, 3.5),
        ),
    )
    records = 420 + programme_index * 35 + quarter * 18 + year - 2021
    rejected = max(1, round(records * (0.035 + rng.uniform(0, 0.025))))
    duplicate = max(0, round(records * (0.006 + rng.uniform(0, 0.012))))
    valid = records - rejected - duplicate
    issue_count = max(0, round(rejected * 0.18 + duplicate * 0.35))
    issue_severity = (
        "Critical"
        if rejected > records * 0.07
        else "Warning"
        if rejected > records * 0.04
        else "Info"
    )

    return {
        "date": period.isoformat(),
        "year": year,
        "quarter": f"Q{quarter}",
        "programme_name": programme,
        "programme_status": status,
        "organisation": organisation,
        "province": province,
        "municipality": municipality,
        "indicator_code": indicator_code,
        "indicator_name": indicator_name,
        "indicator_unit": indicator_unit,
        "target_outcome": round(target, 2),
        "actual_outcome": round(actual, 2),
        "beneficiaries": beneficiaries,
        "target_beneficiaries": round(
            520 + programme_index * 80 + (year - 2021) * 35,
            0,
        ),
        "programme_budget_zar": round(budget, 2),
        "programme_expenditure_zar": round(expenditure, 2),
        "remaining_budget_zar": round(budget - expenditure, 2),
        "budget_utilisation": round(expenditure / budget, 4),
        "age_group": AGE_GROUPS[age_index],
        "gender": GENDERS[gender_index],
        "beneficiary_type": BENEFICIARY_TYPES[beneficiary_type_index],
        "data_quality_score": round(data_quality_score, 2),
        "quality_dimension": QUALITY_DIMENSIONS[quality_dimension_index],
        "quality_dimension_score": round(quality_dimension_score, 2),
        "records_processed": records,
        "valid_records": valid,
        "rejected_records": rejected,
        "duplicate_records": duplicate,
        "quality_issue_count": issue_count,
        "issue_severity": issue_severity,
        "issue_reason": QUALITY_REASONS[
            (programme_index + quality_dimension_index) % len(QUALITY_REASONS)
        ],
        "pipeline_status": PIPELINE_STATUSES[
            (programme_index + quarter + year) % len(PIPELINE_STATUSES)
        ],
        "source": "Synthetic ImpactFlow demonstration data",
        "data_source_type": "Synthetic",
        "retrieved_at": "2026-12-18",
    }


def main() -> None:
    rng = random.Random(20261218)
    OUTPUT.parent.mkdir(parents=True, exist_ok=True)
    with OUTPUT.open("w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=FIELDNAMES)
        writer.writeheader()
        for programme_index in range(len(PROGRAMMES)):
            for year in range(2021, 2026):
                for quarter in range(1, 5):
                    for indicator_index in range(len(INDICATORS)):
                        for age_index in range(len(AGE_GROUPS)):
                            for gender_index in range(len(GENDERS)):
                                for beneficiary_type_index in range(
                                    len(BENEFICIARY_TYPES)
                                ):
                                    for quality_dimension_index in range(
                                        len(QUALITY_DIMENSIONS)
                                    ):
                                        writer.writerow(
                                            _row(
                                                rng,
                                                programme_index,
                                                year,
                                                quarter,
                                                indicator_index,
                                                age_index,
                                                gender_index,
                                                beneficiary_type_index,
                                                quality_dimension_index,
                                            )
                                        )


if __name__ == "__main__":
    main()
