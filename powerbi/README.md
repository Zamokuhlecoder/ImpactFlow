# ImpactFlow Power BI Phase 8 assets

This directory contains the source assets for the ImpactFlow Power BI semantic model and report specifications. It does not contain a `.pbix` or a Power BI Service deployment because this development environment has no Power BI Desktop, tenant, workspace, gateway or service credentials.

## Files

- `model.bim` — tabular semantic-model source with warehouse dimensions, facts and relationships.
- `power-query.m` — parameterised PostgreSQL queries for the supported warehouse tables and curated views.
- `measures.dax` — reusable DAX measures, organised by analytical domain.
- `semantic-model.md` — model grain, relationships, filters, field names and access guidance.
- `report-specs.md` — page layouts and visual requirements for the five reports.
- `refresh-and-access.md` — refresh, gateway, licensing, embedding and access setup.

## Create the Power BI project

1. Install Power BI Desktop in a Windows environment with access to the PostgreSQL host.
2. Create a new blank report.
3. Use `power-query.m` as the basis for parameterised queries. Configure `Server`, `Database`, `Schema`, `Username` and `Password` through Power BI credential prompts; never store passwords in source control.
4. Prefer the `bi_v_*` curated views for reporting. Use warehouse tables only for the semantic-model star schema.
5. Import `model.bim` only when using a compatible tabular model deployment workflow. Power BI Desktop normally creates the model through the query and relationship UI.
6. Add the measures from `measures.dax`, configure `dim_date[full_date]` as the date table, and validate the model.
7. Build the pages described in `report-specs.md`.
8. Publish only to a tenant/workspace that has approved licensing, gateway and access controls.

The repository cannot prove a Power BI Desktop build, PostgreSQL connection or Service refresh. Validate those steps separately in an authorised environment.
