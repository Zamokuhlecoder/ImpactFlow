# ImpactFlow Power BI Phase 8 assets

This directory contains a runnable Power BI Desktop project (`ImpactFlow.pbip`) plus the source assets for the ImpactFlow semantic model and report specifications. The project opens in Power BI Desktop without tenant, workspace, gateway or service credentials. A live PostgreSQL refresh still requires an available ImpactFlow database.

## Files

- `model.bim` — tabular semantic-model source with warehouse dimensions, facts and relationships.
- `ImpactFlow.pbip` — runnable Power BI Desktop project entry point.
- `ImpactFlow.Report/` — report definition with the five Phase 8 pages.
- `ImpactFlow.SemanticModel/` — runnable TMDL semantic-model definition and
  PostgreSQL partition sources.
- `build_model.py` — deterministic generator for the TMSL semantic-model source.
- `power-query.m` — parameterised PostgreSQL queries for the supported warehouse tables and curated views.
- `measures.dax` — reusable DAX measures, organised by analytical domain.
- `semantic-model.md` — model grain, relationships, filters, field names and access guidance.
- `report-specs.md` — page layouts and visual requirements for the five reports.
- `refresh-and-access.md` — refresh, gateway, licensing, embedding and access setup.
- `data/impactflow-trending.csv` — official World Bank South Africa trend data for
  2021-2025, prepared for Power BI trend visuals.

## Open the Power BI project

1. Open `ImpactFlow.pbip` in Power BI Desktop. The project contains the report pages and semantic-model metadata.
2. The model uses parameter expressions for `Server`, `Database` and `Schema`; the project defaults are `localhost`, `impactflow` and `public`.
3. When the database is available, select **Refresh** and authenticate to PostgreSQL through the Power BI credential prompt. Never store passwords in source control.
4. Prefer the `bi_v_*` curated views for reporting. The star-schema warehouse tables remain available for model authoring.
5. Validate the model relationships and DAX measures against the corresponding PostgreSQL queries.
6. Publish only to a tenant/workspace that has approved licensing, gateway and access controls.

The runnable semantic model uses TMDL files in
`ImpactFlow.SemanticModel/definition/`. The source `model.bim` remains the
deterministic input for the model generator. After changing `build_model.py`,
run `python build_model.py`, then convert `model.bim` to TMDL with pbi-tools
before reopening the PBIP project. Power BI requires TMDL files to be UTF-8
without a byte-order mark (BOM).

## Optional public-data trend CSV

The repository includes [`data/impactflow-trending.csv`](data/impactflow-trending.csv)
as a separate, non-operational public-context dataset. It contains five annual
observations for South African population, total unemployment and GDP per capita.
The values come from the official World Bank API and are not programme
beneficiary counts.

In Power BI Desktop, load the CSV through **Get Data > Text/CSV** when you want
to explore national trends. Use `year` as the date axis and `indicator_name` as
the legend. Keep `value` in a single numeric column so the indicators can be
filtered with `indicator_code`; create separate measures or visuals for each
indicator because their units differ. The 2025 observations are World Bank
estimates and should not be presented as final survey results.

For the 2021-2025 period, the CSV supports these context insights:

- Population rose from 61.5 million to 64.7 million, about 5.3%.
- Total unemployment fell from 34.007% to 32.391%, a 1.616 percentage-point
  improvement, with a small rise after its 2023 low.
- GDP per capita recovered from 2023's low of US$6,311.75 to US$6,944.82 in
  2025, but remained below the 2021 level of US$7,122.90.

Power BI Desktop project opening is validated in this development environment. PostgreSQL availability and Power BI Service refresh are not assumed; validate those steps separately in an authorised environment.
