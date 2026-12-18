# Refresh, gateway, embedding and access

## Refresh sequence

The CSV-only model has no database or pipeline refresh sequence:

1. Review the approved CSV in `data/impactflow-trending.csv`.
2. Keep the CSV schema and indicator codes unchanged.
3. Refresh the model in Power BI Desktop.

The repository's API and warehouse are not Power BI data sources.

## Power BI Desktop

Open `ImpactFlow.pbip` in Power BI Desktop, then select **Refresh**. The model
uses `CsvPath`, which defaults to `data/impactflow-trending.csv`. Change the
expression only in the local Power BI model when the approved CSV is stored
elsewhere. No database credentials are required.

## Power BI Service

Scheduled refresh requires an approved tenant, workspace, dataset and gateway.
The gateway must have access to the approved CSV location. Do not configure
database credentials for this model.

The repository has no tenant, workspace, gateway or licence information. The API's refresh trigger deliberately returns `503` until an authorised integration is configured.

## Embedding

Use Power BI Embedded or secure user embedding only when the tenant has the required licences and approved configuration. Embed tokens must be generated server-side and expire. Never place confidential tokens or credentials in React source code.

If embedding is unavailable, publish professional report links from a controlled backend configuration and display the integration status honestly.

## Access controls

- Limit report access by role and workspace.
- Keep source URLs and provenance metadata hidden from report users.
- Restrict access to the approved public-context CSV if organisational policy
  requires it.
- Use row-level security only after defining approved roles and test users.
- Record report access and refresh activity in the organisation's audit system.
