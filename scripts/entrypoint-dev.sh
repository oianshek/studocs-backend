#!/bin/sh
set -e

# Migrations are applied manually: `make migrate`.
exec uvicorn app.main:app --host 0.0.0.0 --port 8000 --reload
