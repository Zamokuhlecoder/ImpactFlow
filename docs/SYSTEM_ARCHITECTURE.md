# System architecture

## Implemented now

The browser app is a client-side React dashboard. Overview defaults to the API snapshot. An optional illustrative programme CSV can be replaced by an uploaded aggregate CSV that persists only in the browser's local storage. A separate browser request fetches national population context from the World Bank; this is not programme data and may be unavailable offline. The demo identity is stored in the browser and is not authentication; sources and files are shared through the unprotected API. Other modules remain previews.

The backend includes FastAPI, SQLAlchemy and Alembic-managed models. Database-backed authentication and RBAC protect governance operations and restricted datasets. Synchronous CSV, XLSX, XLS and JSON imports preserve original bytes on local disk and record dataset metadata and success or failure in PostgreSQL. REST imports retain the response bytes; PostgreSQL imports retain an extracted JSON snapshot. External destinations come from server-managed configuration and PostgreSQL reads run in a read-only transaction. Participation rows remain in Bronze, not beneficiary tables. Aggregate imports update programmes by name. The Phase 4 Pandas pipeline reads Bronze files, writes validated Silver rows and quarantined rejects, produces local Gold summaries, and records quality and run metadata in PostgreSQL. Phase 7 extends this with configured quality rules, issue workflows, lineage edges, catalogue metadata, ownership, access grants, audit events and retention-policy records. Distributed execution and managed object storage are not implemented.

```mermaid
flowchart LR
    U[Workspace user] --> FE[React + TypeScript dashboard]
    FE --> UI[Responsive layout and Recharts visualisations]
    FE --> SD[Synthetic CSV and module previews]
    FE --> LS[Browser-only CSV storage]
    FE --> WB[World Bank public population API]
    FE --> AC[Axios + TanStack Query]
    AC --> API[FastAPI unprotected APIs]
    API --> DB[SQLAlchemy models]
    DB --> PG[(PostgreSQL or Neon)]
    UP[File upload] --> API
    EXT[Configured REST and PostgreSQL sources] --> API
    API --> BR[Local Bronze files]
    API --> DB
    API --> Q[Durable ingestion job]
    Q --> W[CSV worker]
    W --> DB
```

## Intended evolution

The architecture below distinguishes implemented repository components from external services that require separate configuration. Phase 8 adds PostgreSQL reporting views and Power BI source assets, but Power BI Desktop, Service, gateway and embedding remain external dependencies.

```mermaid
flowchart LR
    S[Files, APIs, databases, mobile forms] --> I[Ingestion services - planned]
    I --> B[Bronze data lake - planned]
    B --> T[Validation and transformation - planned]
    T --> SI[Silver curated data - planned]
    SI --> D[dbt warehouse models - planned]
    D --> G[Gold reporting datasets - planned]
    G --> BI[Power BI source assets - external deployment]
    API[FastAPI - implemented API] <--> PG[(PostgreSQL / Neon)]
    FE[React Overview] --> API
    O[Airflow orchestration - planned] --> I
    O --> T
```

## Frontend organization

- `frontend/src/components/`: reusable dashboard, navigation, KPI, charts, operational workspaces, and module preview components.
- `frontend/src/data/`: seeded synthetic dashboard generator, navigation definitions, and focused tests.
- `frontend/src/services/`: Axios client and dashboard API mapping.
- `frontend/src/types/`: dashboard data contracts.

Future services should be introduced in their approved phases and documented only after implementation and testing.
