import hashlib
import hmac
from contextlib import asynccontextmanager
from datetime import UTC, datetime
from typing import cast
from uuid import UUID

from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from sqlalchemy import Engine, select
from sqlalchemy.orm import sessionmaker

from app.api.routes.bi import router as bi_router
from app.api.routes.business import router as business_router
from app.api.routes.governance import router as governance_router
from app.api.routes.health import router as health_router
from app.api.routes.imports import router as imports_router
from app.api.routes.ingestion import router as ingestion_router
from app.api.routes.metadata import router as metadata_router
from app.api.routes.orchestration import router as orchestration_router
from app.api.routes.processing import router as processing_router
from app.api.routes.warehouse import analytics_router
from app.api.routes.warehouse import router as warehouse_router
from app.audit import record_audit
from app.auth import PERMISSIONS, Principal, read_token
from app.core.config import Settings
from app.database.session import create_database_engine
from app.governance_models import CatalogueEntry, DatasetAccessGrant, RevokedToken
from app.models import DatasetImport, User


def _required_permission(path: str, method: str, api_prefix: str) -> str:
    relative = path.removeprefix(api_prefix).strip("/")
    if relative.startswith(("governance/", "auth/")):
        return ""
    if relative.startswith("orchestration/"):
        return "pipeline.execute" if method == "POST" else "dataset.view"
    if relative.startswith("bi/refresh/trigger"):
        return "pipeline.execute"
    if "beneficiary-participation" in relative:
        return "sensitive.view"
    if relative.startswith("processing/"):
        return (
            "pipeline.execute"
            if method == "POST" and relative == "processing/runs"
            else "dataset.view"
        )
    if relative in {"imports", "ingestions"} or relative.startswith(("imports/", "ingestions/")):
        return "dataset.view" if method == "GET" else "dataset.upload"
    if relative.startswith("data-quality/"):
        return "quality.run" if method != "GET" else "dataset.view"
    if relative == "pipeline-runs" or relative.startswith("pipeline-runs/"):
        return "pipeline.execute" if method == "POST" else "dataset.view"
    if method in {"GET", "HEAD"}:
        return "dataset.view"
    return "metadata.modify"


def _restricted_dataset_key(path: str, api_prefix: str) -> str | None:
    parts = path.removeprefix(api_prefix).strip("/").split("/")
    if (
        len(parts) == 5
        and parts[0] == "processing"
        and parts[1] == "datasets"
        and parts[3] == "layers"
    ):
        try:
            return str(UUID(parts[2]))
        except ValueError:
            return None
    return None


def create_app(settings: Settings | None = None) -> FastAPI:
    """Create an API application using the provided or environment settings."""
    app_settings = settings or Settings()
    engine = (
        create_database_engine(app_settings.database_url)
        if app_settings.database_url
        else None
    )

    @asynccontextmanager
    async def lifespan(app: FastAPI):
        yield
        database_engine = cast(Engine | None, app.state.database_engine)
        if database_engine is not None:
            database_engine.dispose()

    app = FastAPI(
        title=app_settings.app_name,
        version=app_settings.app_version,
        docs_url="/docs" if app_settings.docs_enabled else None,
        redoc_url="/redoc" if app_settings.docs_enabled else None,
        openapi_url="/openapi.json" if app_settings.docs_enabled else None,
        lifespan=lifespan,
    )
    app.state.settings = app_settings
    app.state.database_engine = engine
    app.state.session_factory = (
        sessionmaker(bind=engine, autoflush=False, expire_on_commit=False)
        if engine is not None
        else None
    )

    @app.middleware("http")
    async def enforce_api_permissions(request: Request, call_next):
        path = request.url.path
        prefix = app_settings.api_prefix.rstrip("/")
        if (
            request.method == "OPTIONS"
            or not path.startswith(prefix + "/")
            or path.startswith(
                (
                    f"{prefix}/health/",
                    f"{prefix}/auth/login",
                    f"{prefix}/docs",
                    f"{prefix}/redoc",
                    f"{prefix}/openapi.json",
                )
            )
        ):
            return await call_next(request)

        permission = _required_permission(path, request.method, prefix)
        if not permission:
            return await call_next(request)
        if path.startswith(f"{prefix}/orchestration/") and app_settings.orchestration_token:
            orchestration_token = request.headers.get("X-Orchestration-Token", "")
            if orchestration_token and hmac.compare_digest(
                orchestration_token,
                app_settings.orchestration_token.get_secret_value(),
            ):
                return await call_next(request)
            if orchestration_token:
                return JSONResponse(
                    status_code=403,
                    content={"detail": "Invalid orchestration token."},
                )
        session_factory = app.state.session_factory
        if session_factory is None:
            return JSONResponse(
                status_code=503,
                content={"detail": "Database is not configured."},
            )
        with session_factory() as session:
            principal: Principal | None = None
            service_token = request.headers.get("X-Governance-Service-Token")
            expected_service_token = app_settings.governance_service_token
            if service_token is not None:
                if (
                    expected_service_token is not None
                    and hmac.compare_digest(
                        service_token, expected_service_token.get_secret_value()
                    )
                ):
                    principal = Principal(
                        None,
                        "service:internal",
                        "service",
                        frozenset({"dataset.view", "quality.run", "pipeline.execute"}),
                    )
                else:
                    return JSONResponse(
                        status_code=401,
                        content={"detail": "Invalid service credentials."},
                    )
            else:
                authorization = request.headers.get("Authorization", "")
                token = (
                    authorization[7:].strip()
                    if authorization.lower().startswith("bearer ")
                    else ""
                )
                user_id = read_token(token, app_settings)
                if user_id and session.scalar(
                    select(RevokedToken.token_hash).where(
                        RevokedToken.token_hash
                        == hashlib.sha256(token.encode()).hexdigest()
                    )
                ):
                    user_id = None
                user = session.get(User, user_id) if user_id else None
                if user is not None and user.is_active and user.role in PERMISSIONS:
                    principal = Principal(
                        user.id,
                        user.email,
                        user.role,
                        PERMISSIONS[user.role],
                    )
            if (
                principal is None
                and request.method in {"GET", "HEAD"}
                and permission == "dataset.view"
            ):
                principal = Principal(
                    None,
                    "demo:local",
                    "viewer",
                    PERMISSIONS["viewer"],
                )
            if principal is None:
                return JSONResponse(
                    status_code=401,
                    content={"detail": "Authentication required."},
                    headers={"WWW-Authenticate": "Bearer"},
                )
            if not principal.has(permission):
                record_audit(
                    session,
                    actor=principal.label,
                    action="authorization.denied",
                    resource_type="permission",
                    resource_id=permission,
                    outcome="denied",
                    user_id=principal.id,
                    details={"path": path, "method": request.method},
                )
                session.commit()
                return JSONResponse(
                    status_code=403,
                    content={"detail": "You do not have permission."},
                )
            import_id = _restricted_dataset_key(path, prefix)
            if import_id:
                imported = session.get(DatasetImport, UUID(import_id))
                if imported is not None:
                    metadata = session.scalar(
                        select(CatalogueEntry).where(
                            CatalogueEntry.dataset_key == imported.dataset_name
                        )
                    )
                    restricted = bool(
                        metadata
                        and metadata.classification in {"confidential", "restricted"}
                    )
                    has_grant = False
                    if restricted and principal.id is not None:
                        grants = session.scalars(
                            select(DatasetAccessGrant).where(
                                DatasetAccessGrant.dataset_key == imported.dataset_name,
                                DatasetAccessGrant.user_id == principal.id,
                            )
                        )
                        has_grant = any(
                            grant.expires_at is None
                            or (
                                grant.expires_at.replace(tzinfo=UTC)
                                if grant.expires_at.tzinfo is None
                                else grant.expires_at.astimezone(UTC)
                            )
                            > datetime.now(UTC)
                            for grant in grants
                        )
                    if restricted and not principal.has("sensitive.view") and not has_grant:
                        record_audit(
                            session,
                            actor=principal.label,
                            action="dataset.access_denied",
                            resource_type="dataset",
                            resource_id=imported.dataset_name,
                            outcome="denied",
                            user_id=principal.id,
                            details={"classification": metadata.classification},
                        )
                        session.commit()
                        return JSONResponse(
                            status_code=403,
                            content={"detail": "Sensitive dataset access is not approved."},
                        )
        return await call_next(request)

    app.add_middleware(
        CORSMiddleware,
        allow_origins=app_settings.cors_origins,
        allow_credentials=True,
        allow_methods=["DELETE", "GET", "OPTIONS", "PATCH", "POST", "PUT"],
        allow_headers=[
            "Authorization",
            "Content-Type",
            "X-Governance-Service-Token",
            "X-Orchestration-Token",
        ],
    )
    app.include_router(health_router, prefix=app_settings.api_prefix)
    app.include_router(business_router, prefix=app_settings.api_prefix)
    app.include_router(ingestion_router, prefix=app_settings.api_prefix)
    app.include_router(imports_router, prefix=app_settings.api_prefix)
    app.include_router(processing_router, prefix=app_settings.api_prefix)
    app.include_router(warehouse_router, prefix=app_settings.api_prefix)
    app.include_router(analytics_router, prefix=app_settings.api_prefix)
    app.include_router(metadata_router, prefix=app_settings.api_prefix)
    app.include_router(orchestration_router, prefix=app_settings.api_prefix)
    app.include_router(governance_router, prefix=app_settings.api_prefix)
    app.include_router(bi_router, prefix=app_settings.api_prefix)
    return app


app = create_app()
