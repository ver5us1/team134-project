from collections.abc import Generator
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from src.api.app import create_app
from src.core.config import Settings
from src.db.base import Base
from src.db.models import AfirrPrice
from src.services.bootstrap import seed_model, seed_users

ROOT = Path(__file__).resolve().parents[1]
MODEL_PATH = ROOT / "artifacts" / "huber_v1.joblib"
METADATA_PATH = ROOT / "artifacts" / "huber_v1.json"

ADMIN_PASSWORD = "admin-password"
VIEWER_PASSWORD = "viewer-password"


@pytest.fixture()
def client(tmp_path: Path) -> Generator[TestClient]:
    database_url = f"sqlite:///{tmp_path / 'test.db'}"
    settings = Settings(
        _env_file=None,
        environment="test",
        database_url=database_url,
        source_database_url=database_url,
        jwt_secret="test-secret-key-at-least-32-bytes-long",
        admin_username="admin",
        admin_password=ADMIN_PASSWORD,
        viewer_username="viewer",
        viewer_password=VIEWER_PASSWORD,
        model_path=str(MODEL_PATH),
        model_metadata_path=str(METADATA_PATH),
        seed_source_on_start=False,
    )
    app = create_app(settings)
    Base.metadata.create_all(app.state.engine)

    with app.state.session_factory() as session:
        seed_users(session, settings)
        seed_model(session, settings)
        session.add_all(
            [
                AfirrPrice(
                    datetime=key,
                    consumption=4800.0,
                    wind=80.0,
                    solar=250.0,
                    nuclear=1900.0,
                    temperature=3.2,
                    exchange_net_export=-1100.0,
                    target_vwap_up=price,
                )
                for key, price in (
                    ("2025-01-15 12:00:00+00:00", 10.0),
                    ("2025-01-14 12:00:00+00:00", 12.0),
                    ("2025-01-08 12:00:00+00:00", 8.0),
                )
            ]
        )
        session.commit()

    with TestClient(app) as test_client:
        yield test_client


@pytest.fixture()
def admin_password() -> str:
    return ADMIN_PASSWORD


@pytest.fixture()
def viewer_password() -> str:
    return VIEWER_PASSWORD


@pytest.fixture()
def forward_payload() -> dict[str, object]:
    return {
        "timestamp": "2025-01-15T12:00:00Z",
        "consumption": 4800.0,
        "wind": 80.0,
        "solar": 250.0,
        "nuclear": 1900.0,
        "temperature": 3.2,
        "exchange_net_export": -1100.0,
    }
