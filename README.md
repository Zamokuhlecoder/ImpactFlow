# ImpactFlow

**ImpactFlow — Enterprise Data Engineering & Intelligence Platform**

Transforming Operational Data into Actionable Intelligence.

ImpactFlow is a staged portfolio project for demonstrating how operational data can be collected, validated, governed, modelled, and turned into programme intelligence. The scenario is a South African nonprofit organisation supporting education, healthcare, youth employment, and community development.

## Current status

**Current status:** Phases 1-8 are implemented to the extent supported by the repository. Phases 1-3 provide the React foundation, database-backed metadata, authentication and imports. Phase 4 adds Pandas ETL, local medallion files and quarantine; Phase 5 adds the analytical warehouse; and Phase 6 adds Airflow/dbt metadata integration. Phase 7 adds configurable quality rules, rule execution and issue history, lineage, catalogue/ownership metadata, RBAC, audit events, access grants and retention-policy foundations. Phase 8 adds curated PostgreSQL reporting views, Power BI source assets, BI metadata APIs and a frontend reporting workspace. Power BI Desktop, a tenant, gateway, licence, embedding and scheduled refresh are not claimed as operational.

**Security:** The API supports database-backed users, bearer sessions, role permissions and revoked-session logout. Use synthetic data and keep the service local unless a deployment-specific security review is completed. Phase 7 provides technical governance support for POPIA considerations, but does not assert legal compliance or POPIA certification.

## Start the frontend

Requirements: Node.js 20.19+ or 22.12+ and npm.

```powershell
cd frontend
npm install
npm run dev
```

Open the local URL printed by Vite (normally `http://localhost:5173`).

The demo user stays active in the browser until **Sign out of demo** is selected. Continue again without a password; the database is shared, not owned by that identity. Select **Browser CSV** for the illustrative CSV view. **Upload programme CSV** replaces it in browser storage across reloads, not in PostgreSQL or other browsers; **Use example data** removes that saved upload. Download the example CSV for the required columns. Only upload synthetic aggregate counts, never personal data. The separate World Bank national population indicator requires internet access and is not a programme result.

Other frontend commands:

```powershell
npm run build
npm run lint
npm test
```

## Frontend foundation (Phase 1)

- React, TypeScript, Vite, Tailwind CSS, React Router, TanStack Query, Axios, Lucide React, Recharts, and Framer Motion foundation.
- Responsive dark layout, collapsible grouped navigation, module previews, navigation/execution search, and activity display.
- The API view includes pipeline, quality, programme, ingestion, and beneficiary charts and a searchable pipeline execution table.
- The no-sign-in CSV view shows programme counts, targets, reach, and provincial totals without inventing pipeline or quality metrics.
- Seeded synthetic data generation covering all nine South African provinces; supply a reference date as well as a seed for repeatable timestamps.
- Starter architecture documentation and contributor instructions.

## Planned platform architecture

Backend setup, database migrations, file ingestion, connector configuration, worker operation, ETL processing, warehouse loading, orchestration, governance and synthetic database fixtures are documented in [backend/README.md](backend/README.md) and [airflow/README.md](airflow/README.md). Local PostgreSQL and Airflow can be started with Docker Compose, or the API can use a Neon connection string supplied through a private environment file. The World Bank population lookup is browser-only public-data context, not an ingestion pipeline. Managed object storage and a live Power BI Service deployment are not claimed as implemented.

See [docs/PROJECT_OVERVIEW.md](docs/PROJECT_OVERVIEW.md) and [docs/SYSTEM_ARCHITECTURE.md](docs/SYSTEM_ARCHITECTURE.md) for phase status and diagrams.
