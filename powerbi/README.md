# ImpactFlow Power BI Phase 8 assets

This directory contains a runnable Power BI Desktop project (`ImpactFlow.pbip`) plus the source assets for a CSV-only ImpactFlow semantic model and report specifications. The project opens in Power BI Desktop without tenant, workspace, gateway or database credentials. Power BI uses the repository CSV only; it does not connect to PostgreSQL.

## Files

- `model.bim` — tabular semantic-model source for the CSV-only model.
- `ImpactFlow.pbip` — runnable Power BI Desktop project entry point.
- `ImpactFlow.Report/` — report definition with the five Phase 8 pages.
- `ImpactFlow.SemanticModel/` — runnable TMDL semantic-model definition with
  a CSV partition source.
- `build_model.py` — deterministic generator for the TMSL semantic-model source.
- `power-query.m` — reusable CSV Power Query source.
- `measures.dax` — reusable DAX measures, organised by analytical domain.
- `semantic-model.md` — model grain, relationships, filters, field names and access guidance.
- `report-specs.md` — page layouts and visual requirements for the five reports.
- `refresh-and-access.md` — refresh, gateway, licensing, embedding and access setup.
- `data/impactflow-trending.csv` — the only Power BI data source. It contains
  official World Bank South Africa trend data for 2021-2025.

## Open the Power BI project

1. Open `ImpactFlow.pbip` in Power BI Desktop. The project contains the report pages and semantic-model metadata.
2. The model uses the `CsvPath` expression, which defaults to
   `data/impactflow-trending.csv`.
3. Keep the CSV in that location, or change `CsvPath` in the local Power BI
   model to an approved local CSV path.
4. Select **Refresh** to load the CSV. Power BI does not prompt for database
   credentials.
5. Publish only to a tenant/workspace that has approved licensing and access
   controls.

The runnable semantic model uses TMDL files in
`ImpactFlow.SemanticModel/definition/`. The source `model.bim` remains the
deterministic input for the model generator. After changing `build_model.py`,
run `python build_model.py`, then convert `model.bim` to TMDL with pbi-tools
before reopening the PBIP project. Power BI requires TMDL files to be UTF-8
without a byte-order mark (BOM).

## Public-data trend CSV

The repository includes [`data/impactflow-trending.csv`](data/impactflow-trending.csv)
as the only Power BI dataset. It contains five annual observations for South
African population, total unemployment and GDP per capita.
The values come from the official World Bank API and are not programme
beneficiary counts.

Use `year_date` as the date axis and `indicator_name` as the legend. Keep
`value` in a single numeric column so the indicators can be filtered with
`indicator_code`; use the `Population`, `Unemployment` and `GDP per capita`
measures for each indicator because their units differ. The 2025 observations
are World Bank estimates and should not be presented as final survey results.

For the 2021-2025 period, the CSV supports these context insights:

- Population rose from 61.5 million to 64.7 million, about 5.3%.
- Total unemployment fell from 34.007% to 32.391%, a 1.616 percentage-point
  improvement, with a small rise after its 2023 low.
- GDP per capita recovered from 2023's low of US$6,311.75 to US$6,944.82 in
  2025, but remained below the 2021 level of US$7,122.90.

Power BI Desktop project opening is validated in this development environment.
Power BI Service refresh and database connectivity are not assumed. The model
does not require database connectivity.
