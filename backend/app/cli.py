import argparse
import getpass
from datetime import UTC, datetime, timedelta

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.core.config import Settings
from app.database.session import create_database_engine
from app.models import (
    DataQualitySnapshot,
    Dataset,
    DatasetImport,
    DataSource,
    IngestionJob,
    IngestionRecord,
    Location,
    Organisation,
    PipelineRun,
    Programme,
    User,
)


def _seed_demo(session: Session) -> None:
    tables = (
        Organisation, Location, Programme, DataSource, Dataset, DatasetImport, PipelineRun,
        DataQualitySnapshot, IngestionRecord, IngestionJob, User,
    )
    if any(session.scalar(select(func.count()).select_from(table)) for table in tables):
        raise SystemExit("Demo seeding requires empty business tables; no changes were made.")

    now = datetime.now(UTC)
    sources = [
        DataSource(name="School Attendance Demo", source_type="CSV", records_count=18400),
        DataSource(name="Youth Placement Demo", source_type="API", records_count=9200),
        DataSource(name="Community Health Demo", source_type="CSV", records_count=12750),
    ]
    session.add_all(sources)
    session.flush()

    programmes = [
        Programme(
            name="Learning Support Demo",
            category="Education",
            province="Gauteng",
            target_beneficiaries=5000,
            reached_beneficiaries=3780,
        ),
        Programme(
            name="Youth Employment Demo",
            category="Employment",
            province="KwaZulu-Natal",
            target_beneficiaries=3200,
            reached_beneficiaries=2410,
        ),
        Programme(
            name="Community Health Demo",
            category="Healthcare",
            province="Eastern Cape",
            target_beneficiaries=4100,
            reached_beneficiaries=2990,
        ),
        Programme(
            name="Skills for Work Demo",
            category="Community Development",
            province="Western Cape",
            target_beneficiaries=2600,
            reached_beneficiaries=2015,
        ),
    ]
    session.add_all(programmes)

    for day in range(6):
        event_time = now - timedelta(days=day)
        source = sources[day % len(sources)]
        session.add(
            PipelineRun(
                pipeline_name=f"Demo metadata run {day + 1}",
                source_id=source.id,
                status=("succeeded", "succeeded", "running", "failed", "warning", "succeeded")[
                    day
                ],
                records_processed=700 + day * 113,
                started_at=event_time,
                completed_at=event_time + timedelta(minutes=4)
                if day != 2
                else None,
            )
        )
        session.add(
            IngestionRecord(
                source_id=source.id,
                records_ingested=500 + day * 79,
                ingested_at=event_time,
            )
        )
    for week in range(4):
        session.add(
            DataQualitySnapshot(
                score=92.5 + week * 1.1,
                checked_at=now - timedelta(weeks=3 - week),
            )
        )

    session.commit()
    print("Synthetic demo records created. No individual beneficiary records were added.")


def _create_user(session: Session, email: str, role: str) -> None:
    normalized_email = email.strip().casefold()
    if session.scalar(select(User.id).where(User.email == normalized_email)):
        raise SystemExit("A user with that email already exists.")
    password = getpass.getpass("Password (minimum 12 characters): ")
    confirmation = getpass.getpass("Confirm password: ")
    if len(password) < 12:
        raise SystemExit("Password must contain at least 12 characters.")
    if password != confirmation:
        raise SystemExit("Passwords do not match.")
    from app.auth import hash_password

    session.add(
        User(
            email=normalized_email,
            password_hash=hash_password(password),
            role=role,
            is_active=True,
        )
    )
    session.commit()
    print(f"Created {role} account {normalized_email}.")


def main() -> None:
    parser = argparse.ArgumentParser(description="ImpactFlow backend utilities")
    subparsers = parser.add_subparsers(dest="command", required=True)
    subparsers.add_parser("seed-demo")
    create_user = subparsers.add_parser("create-user")
    create_user.add_argument("--email", required=True)
    create_user.add_argument(
        "--role",
        required=True,
        choices=["admin", "data_owner", "data_steward", "data_engineer", "viewer"],
    )
    arguments = parser.parse_args()
    settings = Settings()
    if not settings.database_url:
        raise SystemExit("Set IMPACTFLOW_DATABASE_URL before running this command.")

    engine = create_database_engine(settings.database_url)
    try:
        with Session(engine) as session:
            if arguments.command == "seed-demo":
                _seed_demo(session)
            elif arguments.command == "create-user":
                _create_user(session, arguments.email, arguments.role)
    finally:
        engine.dispose()


if __name__ == "__main__":
    main()
