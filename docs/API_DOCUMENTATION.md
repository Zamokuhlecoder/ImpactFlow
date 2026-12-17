# API documentation

## Current scope

The API provides metadata, dashboard aggregates, CSV, XLSX, XLS and JSON file imports, configured REST/PostgreSQL connectors, and one synchronous Pandas transformation pipeline. The processing API reads original Bronze files, writes Silver/Gold/quarantine JSON files locally, and records quality reports and transformation history in PostgreSQL. Overview defaults to API data; browser-only CSV and public World Bank context are also available. The older CSV job worker remains separate.

The programme model stores aggregate reach counts, not individual beneficiaries. Use synthetic data only.

With the API running, interactive OpenAPI documentation is available at `/docs`, ReDoc at `/redoc`, and the OpenAPI JSON document at `/openapi.json`. These documentation routes can be disabled with `IMPACTFLOW_DOCS_ENABLED=false`.

## Health checks

### `GET /api/v1/health/live`

Checks that the API process responds. It does not depend on PostgreSQL.

Successful response (`200`):

```json
{"status": "ok"}
```

### `GET /api/v1/health/ready`

Executes `SELECT 1` using the configured SQLAlchemy engine.

Successful response (`200`):

```json
{"status": "ready", "database": "connected"}
```

Not-ready and unavailable database states return `503`. Connection details are not included in the response.

## Access

Set `IMPACTFLOW_AUTH_SECRET_KEY` and use `POST /api/v1/auth/login` to obtain a bearer token. `GET /api/v1/auth/me` returns the principal role and permissions, and `POST /api/v1/auth/logout` revokes the bearer token. Governance routes enforce permissions for dataset access, quality rule management/runs, metadata changes, issue updates, policies, access grants, audit logs and user administration. Restricted/confidential datasets require an approved grant or `sensitive.view`. Use synthetic data and keep the service within an appropriate trusted boundary.

## Phase 7 governance routes

- `GET /api/v1/governance/quality/overview`, `/quality/scores`, `/quality/datasets`, `/quality/issues`, `/quality/rules`, `/quality/runs`
- `POST /api/v1/governance/quality/rules`
- `PUT /api/v1/governance/quality/rules/{rule_id}`
- `GET /api/v1/governance/quality/rules/{rule_id}/history`
- `POST /api/v1/governance/quality/run`
- `PATCH /api/v1/governance/quality/issues/{issue_id}`
- `GET /api/v1/governance/quality/issues/{issue_id}/history`
- `GET /api/v1/governance/lineage/datasets/{dataset_id}` and `/lineage/graph/{dataset_id}`
- `GET /api/v1/governance/catalogue`, `GET /api/v1/governance/catalogue/{dataset_id}`, and `PUT /api/v1/governance/catalogue/{dataset_id}`
- `GET /api/v1/governance/audit-logs`
- `GET/POST/PUT /api/v1/governance/policies` and `/policies/{policy_id}`
- `GET/POST/PATCH /api/v1/governance/access`, `/access-requests`, and `/access-requests/{request_id}`
- `GET/PATCH /api/v1/governance/users` and `/users/{user_id}`

Quality scores distinguish record failure rates from rule pass rates and return `Insufficient data` when no applicable checks exist. Retention policies report review and deletion eligibility but do not automatically delete datasets. Lineage responses contain only edges recorded from actual ETL, warehouse or manually persisted metadata. These foundations support governance operations and POPIA-aligned controls; they are not legal-compliance or POPIA-certification claims.

## Phase 8 Business Intelligence routes

- `GET /api/v1/bi/reports` and `/reports/{report_id}` return report metadata.
- `GET /api/v1/bi/datasets` returns curated reporting-source metadata.
- `GET /api/v1/bi/refresh/status` reports warehouse readiness and whether a Power BI Service integration is configured.
- `GET /api/v1/bi/refresh/history` returns warehouse-load history and any configured Power BI refresh history.
- `POST /api/v1/bi/refresh/trigger` returns `503` until a Power BI Service integration is configured.
- `GET /api/v1/bi/metrics/summary` returns database-derived programme, financial and quality metrics.

The report catalog is metadata, not a claim that a report has been published.
Power BI refresh history remains empty until the actual Service confirms a
refresh. Use the source assets in `powerbi/` to build and validate reports in
Power BI Desktop.

## Business and dashboard routes

| Method | Route | Purpose |
|---|---|---|
| `GET` | `/api/v1/dashboard/summary` | Aggregate KPI counts |
| `GET` | `/api/v1/dashboard/snapshot?days=30` | Overview metrics, trends, reach, and recent operational metadata |
| `GET` | `/api/v1/dashboard/programme-performance` | Active programme reach versus target |
| `GET` | `/api/v1/dashboard/provincial-reach` | Aggregate active-programme reach by province |
| `GET`, `POST` | `/api/v1/organisations`, `/api/v1/locations`, `/api/v1/datasets` | List/create metadata |
| `PATCH`, `DELETE` | `/api/v1/organisations/{id}`, `/api/v1/locations/{id}`, `/api/v1/datasets/{id}` | Update/delete metadata |
| `GET`, `POST` | `/api/v1/programmes` | List/create aggregate programme records |
| `PATCH`, `DELETE` | `/api/v1/programmes/{id}` | Update/delete a programme |
| `GET`, `POST` | `/api/v1/data-sources` | List/create source metadata |
| `PATCH`, `DELETE` | `/api/v1/data-sources/{id}` | Update/delete source metadata |
| `GET`, `POST` | `/api/v1/pipeline-runs` | List/record run metadata; does not execute pipelines |
| `GET`, `POST` | `/api/v1/data-quality/snapshots` | List/record quality scores |
| `GET`, `POST` | `/api/v1/ingestion-records` | List/record ingestion metadata; does not ingest data |
| `POST` | `/api/v1/ingestions/csv` | Validate and enqueue an aggregate programme CSV |
| `GET` | `/api/v1/ingestions/jobs` | List ingestion job statuses |
| `GET` | `/api/v1/ingestions/jobs/{job_id}` | Read one ingestion job status |
| `POST` | `/api/v1/imports/files` | Synchronously validate and import a CSV, XLSX, XLS or JSON file |
| `GET` | `/api/v1/imports` | List import history; filter by `source_type`, `import_status`, `from_date`, `to_date` |
| `GET` | `/api/v1/imports/connections` | List configured reference names and types, never URLs or credentials |
| `POST` | `/api/v1/imports/connections` | Import from a registered configured REST or PostgreSQL source |
| `GET` | `/api/v1/processing/pipelines` | List built-in transformation pipelines |
| `GET` | `/api/v1/processing/datasets` | List imports with preserved Bronze files and latest transformation |
| `POST` | `/api/v1/processing/runs` | Run a transformation for an import and record its outcome |
| `GET` | `/api/v1/processing/runs` | Read transformation history and quality reports |
| `GET` | `/api/v1/processing/datasets/{import_id}/layers/{layer}` | Read Bronze, Silver, Gold or quarantined records |

Collection endpoints support `limit` (1–100, default 50) and `offset` (default 0). Invalid payloads return `422` and duplicate resource names return `409`.

Organisations have a unique `name`. Locations have a South African `province` and optional `district` and `area`. Datasets have a unique `name` and optional `description` and `source_id`; the referenced data source must exist. Deleting a source unlinks its datasets.

### CSV aggregate job

Upload as `multipart/form-data` with a `source_id` field and a `.csv` file. The source must be active and have type `CSV`. Required columns are `name`, `category`, `province`, `target_beneficiaries`, and `reached_beneficiaries`; optional column: `status`. Files are limited to 2 MB and 2,000 rows. Other columns are rejected. The `202 Accepted` response includes a job ID; poll the job routes until `succeeded` or `failed`. Run the worker separately with `python -m app.worker` and the same database configuration as the API. Successful jobs create/update aggregate programme rows and record pipeline/ingestion metadata. This worker does not call arbitrary external systems.

### Shared file imports

Submit `source_id`, `dataset_name`, `schema_type` (`aggregate`, `participation` or `generic`) and `file` as multipart form data. Source type must match the file extension: `CSV`/`.csv`, `Excel`/`.xlsx` or `.xls`, or `JSON`/`.json`. JSON must be an array of objects. Participation columns are `beneficiary_id` (synthetic IDs such as `B001`), `programme`, `province`, and `participation_date`. Aggregate columns match the CSV job above. The generic schema accepts named columns for later ETL rules. Column names may use spaces and capitalization, for example `Beneficiary ID`. Files are limited to 2 MB and 2,000 rows. XLSX formulas are rejected; legacy XLS is read as cached values without executing formulas. Originals are stored locally under `IMPACTFLOW_BRONZE_DIR`; participation records are not inserted into beneficiary tables. Validation failures return `422` and appear in history, but preserved Bronze files remain available to ETL. Do not upload personal data.

### ETL processing

The built-in pipeline name is `standardize_validate`. Start it with JSON containing `dataset_import_id` and `pipeline_name`. It runs synchronously and returns a persisted run record, including counts, status, quality report and any error details. `GET /processing/datasets` lists imports with their Bronze originals, including imports whose Phase 3 schema validation failed after preserving the file. Layer reads use `bronze`, `silver`, `gold` or `quarantine`; Silver and Gold are available after a successful or warning run. Duplicate rows and rows with validation errors are written to quarantine with record numbers and reasons rather than discarded.

The pipeline standardises category/province casing, converts date and numeric fields, validates the schema-specific required fields, South African provinces, age/count ranges and (for participation) programme names against existing programme records. Data quality percentage is the number of Silver rows divided by received rows. Gold currently contains programme performance, provincial performance and an aggregate beneficiary summary when applicable. It does not include scheduled execution, external enrichment, distributed processing or a warehouse. Layer files default to `.impactflow/silver`, `.impactflow/gold` and `.impactflow/quarantine`, configurable with `IMPACTFLOW_SILVER_DIR`, `IMPACTFLOW_GOLD_DIR` and `IMPACTFLOW_QUARANTINE_DIR`.

### Configured connections

Configure named connection references using `IMPACTFLOW_SOURCE_CONNECTIONS` in the server environment as described in the backend README. Register a data source with a matching `source_type` and `connection_ref`, then POST JSON containing `source_id`, `dataset_name`, and `schema_type` to `/api/v1/imports/connections`. REST sources must return an uncompressed JSON array; redirects are not followed. PostgreSQL sources read a configured table or view in a read-only transaction. A successful REST import preserves the exact response bytes; a PostgreSQL import preserves a JSON snapshot, not an original file. Both use the same schema and size limits as file imports. Connection failures return `502` and are recorded in history without credentials.

## Database configuration and migrations

Settings use the `IMPACTFLOW_` environment prefix. Set `IMPACTFLOW_DATABASE_URL` in an uncommitted `.env` file. Standard Neon `postgresql://` URLs (including `sslmode=require`) are normalized to Psycopg 3.

Apply the schema with `python -m alembic upgrade head`. Revisions `0001` through `0011` cover the domain, ingestion, imports, transformations, warehouse, orchestration, Phase 7 governance/access/session tables and Phase 8 curated reporting views. Never run `alembic downgrade` on a shared database without an explicit backup and approval.

`python -m app.cli seed-demo` inserts synthetic fixtures only when all business tables are empty; it will not overwrite existing data.

`IMPACTFLOW_CORS_ORIGINS` accepts a JSON string array and defaults to the local Vite development origins. CORS is not an access-control mechanism. Unfinished modules remain labeled previews.
