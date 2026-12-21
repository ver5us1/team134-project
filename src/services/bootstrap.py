import csv
import gzip
import json
from pathlib import Path

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from src.core.config import Settings
from src.core.security import hash_password
from src.db.models import AfirrPrice, ModelVersion, User
from src.db.session import SessionFactory, create_db_engine, create_session_factory


def seed_users(session: Session, settings: Settings) -> int:
    created = 0
    for username, password, role in (
        (settings.admin_username, settings.admin_password, "admin"),
        (settings.viewer_username, settings.viewer_password, "viewer"),
    ):
        if not password:
            continue
        exists = session.scalar(select(User).where(User.username == username))
        if exists is None:
            session.add(
                User(
                    username=username,
                    password_hash=hash_password(password),
                    role=role,
                )
            )
            created += 1
    session.commit()
    return created


def seed_model(session: Session, settings: Settings) -> bool:
    metadata_path = Path(settings.model_metadata_path)
    metadata = json.loads(metadata_path.read_text(encoding="utf-8"))
    version = str(metadata["version"])
    exists = session.scalar(select(ModelVersion).where(ModelVersion.version == version))
    if exists is not None:
        return False
    session.add(
        ModelVersion(
            version=version,
            name=str(metadata["name"]),
            metrics=metadata["metrics"],
            features=metadata["features"],
            is_active=True,
        )
    )
    session.commit()
    return True


def seed_source_prices(session: Session, settings: Settings) -> int:
    existing = session.scalar(select(func.count()).select_from(AfirrPrice)) or 0
    if existing:
        return 0

    path = Path(settings.seed_path)
    inserted = 0
    with gzip.open(path, "rt", encoding="utf-8") as handle:
        reader = csv.DictReader(handle)
        for row in reader:
            session.add(
                AfirrPrice(
                    datetime=row["datetime"],
                    consumption=float(row["consumption"]),
                    wind=float(row["wind"]),
                    solar=float(row["solar"]),
                    nuclear=float(row["nuclear"]),
                    temperature=float(row["temperature"]),
                    exchange_net_export=float(row["exchange_net_export"]),
                    target_vwap_up=float(row["target_vwap_up"]),
                )
            )
            inserted += 1
            if inserted % 1000 == 0:
                session.commit()
    session.commit()
    return inserted


def bootstrap(settings: Settings) -> SessionFactory:
    engine = create_db_engine(settings.database_url)
    session_factory = create_session_factory(engine)

    with session_factory() as session:
        users = seed_users(session, settings)
        model_seeded = seed_model(session, settings)
        prices = seed_source_prices(session, settings) if settings.seed_source_on_start else 0

    print(
        f"bootstrap: users+={users}, model_seeded={model_seeded}, prices+={prices}",
        flush=True,
    )
    return session_factory
