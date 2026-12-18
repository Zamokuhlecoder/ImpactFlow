# ImpactFlow semantic model

## Model design

Use a star schema. Dimensions filter facts in one direction; facts do not filter dimensions.

`ImpactFlow.SemanticModel/definition/` contains the runnable TMDL source used
by the `ImpactFlow.pbip` project. `build_model.py` regenerates the repository's
source `model.bim`, which can be converted to TMDL with pbi-tools. The generated
model adds PostgreSQL partition sources, curated reporting views, DAX measures,
cardinality metadata and hierarchies.

### Dimensions

- `dim_date`: date key, full date, day, month, month name, quarter and year.
- `dim_programme`: programme ID, name, category and status.
- `dim_location`: province, district, municipality and location name.
- `dim_beneficiary`: pseudonymous beneficiary ID, gender, age group, province and registration date.
- `dim_indicator`: indicator ID, name, category, measurement unit and description.
- `dim_organisation`: organisation ID, name and type.

### Facts

- `fact_beneficiary_participation`: beneficiary + programme + location + date. `participation_count` is additive.
- `fact_programme_outcomes`: programme + location + indicator + date. Target, actual and achievement are additive only when the report uses the intended grain.
- `fact_expenditure`: programme + organisation + location + date. The current Silver contract does not populate this table.
- `fact_assessments`: beneficiary + programme + indicator + date. The current Silver contract does not populate this table.

## Relationships

All relationships are many-to-one, single-direction:

- `fact_beneficiary_participation` -> `dim_beneficiary`
- `fact_beneficiary_participation` -> `dim_programme`
- `fact_beneficiary_participation` -> `dim_location`
- `fact_beneficiary_participation` -> `dim_date`
- `fact_programme_outcomes` -> `dim_programme`
- `fact_programme_outcomes` -> `dim_location`
- `fact_programme_outcomes` -> `dim_indicator`
- `fact_programme_outcomes` -> `dim_date`
- `fact_expenditure` -> `dim_programme`
- `fact_expenditure` -> `dim_organisation`
- `fact_expenditure` -> `dim_location`
- `fact_expenditure` -> `dim_date`
- `fact_assessments` -> `dim_beneficiary`
- `fact_assessments` -> `dim_programme`
- `fact_assessments` -> `dim_indicator`
- `fact_assessments` -> `dim_date`

Do not create many-to-many relationships. Use `dim_date[full_date]` as the date table and mark it as a date table. Create date and province hierarchies in the model.

## Curated reporting views

Use these views for report visuals:

- `bi_v_programme_performance`
- `bi_v_beneficiary_participation`
- `bi_v_financial_performance`
- `bi_v_quality_summary`
- `bi_v_quality_issues`
- `bi_v_refresh_status`

The beneficiary view aggregates participation at programme + province + date level and does not expose beneficiary IDs. Hide technical keys and the beneficiary dimension where reports are authorised only for aggregate analysis.

The project uses `Server`, `Database` and `Schema` M expressions. Defaults are
`localhost`, `impactflow` and `public`. Database credentials are prompted by
Power BI Desktop and are never stored in the project.

## Field formatting

- Date fields: `dd MMM yyyy`.
- Currency: South African rand (`R`), with two decimals.
- Percentages: one decimal.
- Counts: whole numbers.
- Hide surrogate keys, technical IDs and sample values not intended for report users.
