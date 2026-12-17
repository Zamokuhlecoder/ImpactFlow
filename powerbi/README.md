# ImpactFlow Power BI Phase 8 assets

This directory contains a runnable Power BI Desktop project (`ImpactFlow.pbip`) plus the source assets for the ImpactFlow semantic model and report specifications. The project opens in Power BI Desktop without tenant, workspace, gateway or service credentials. A live PostgreSQL refresh still requires an available ImpactFlow database.

## Files

- `model.bim` — tabular semantic-model source with warehouse dimensions, facts and relationships.
- `ImpactFlow.pbip` — runnable Power BI Desktop project entry point.
- `ImpactFlow.Report/` — report definition with the five Phase 8 pages.
- `ImpactFlow.SemanticModel/` — semantic-model definition and PostgreSQL partition sources.
- `build_model.py` — deterministic generator for the TMSL semantic-model source.
- `power-query.m` — parameterised PostgreSQL queries for the supported warehouse tables and curated views.
- `measures.dax` — reusable DAX measures, organised by analytical domain.
- `semantic-model.md` — model grain, relationships, filters, field names and access guidance.
- `report-specs.md` — page layouts and visual requirements for the five reports.
- `refresh-and-access.md` — refresh, gateway, licensing, embedding and access setup.

## Open the Power BI project

1. Open `ImpactFlow.pbip` in Power BI Desktop. The project contains the report pages and semantic-model metadata.
2. The model uses parameter expressions for `Server`, `Database` and `Schema`; the project defaults are `localhost`, `impactflow` and `public`.
3. When the database is available, select **Refresh** and authenticate to PostgreSQL through the Power BI credential prompt. Never store passwords in source control.
4. Prefer the `bi_v_*` curated views for reporting. The star-schema warehouse tables remain available for model authoring.
5. Validate the model relationships and DAX measures against the corresponding PostgreSQL queries.
6. Publish only to a tenant/workspace that has approved licensing, gateway and access controls.

Power BI Desktop project opening is validated in this development environment. PostgreSQL availability and Power BI Service refresh are not assumed; validate those steps separately in an authorised environment.
