#!/bin/sh
set -eu

alembic upgrade head
python -m scripts.bootstrap
exec uvicorn src.api.app:app --host 0.0.0.0 --port 8000
