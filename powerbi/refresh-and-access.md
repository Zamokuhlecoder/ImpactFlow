# Refresh, gateway, embedding and access

## Refresh sequence

The only safe sequence is:

1. Data ingestion
2. ETL processing
3. Data quality validation
4. Warehouse loading
5. dbt transformations
6. Gold dataset publication
7. Power BI refresh

Do not trigger Power BI refresh before the warehouse and Gold datasets are ready. `GET /api/v1/bi/refresh/status` reports warehouse readiness, but no Power BI Service integration is configured in this repository.

## Power BI Desktop

Desktop refresh uses the current user's Power BI credentials and is suitable for development only. It does not prove that scheduled refresh is operational.

Open `ImpactFlow.pbip` in Power BI Desktop, then select **Refresh** only after
the PostgreSQL warehouse is available. The project defaults to
`localhost/impactflow/public`; change the `Server`, `Database` and `Schema`
expressions only in the local Power BI model. Authentication is prompted by
Power BI and must not be committed.

## Power BI Service

Scheduled refresh requires an approved tenant, workspace, dataset, gateway and service credentials. Configure a dedicated PostgreSQL read-only role. Store credentials in the gateway or Service, never in frontend code or source control.

The repository has no tenant, workspace, gateway or licence information. The API's refresh trigger deliberately returns `503` until an authorised integration is configured.

## Embedding

Use Power BI Embedded or secure user embedding only when the tenant has the required licences and approved configuration. Embed tokens must be generated server-side and expire. Never place confidential tokens or credentials in React source code.

If embedding is unavailable, publish professional report links from a controlled backend configuration and display the integration status honestly.

## Access controls

- Limit report access by role and workspace.
- Restrict aggregate beneficiary reports to authorised viewers.
- Hide technical keys and beneficiary IDs.
- Use row-level security only after defining approved roles and test users.
- Record report access and refresh activity in the organisation's audit system.
