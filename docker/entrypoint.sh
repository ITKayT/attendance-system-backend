#!/bin/sh
set -e

echo "Waiting for PostgreSQL to be ready..."
while ! pg_isready -h postgres -p 5432 -U postgres > /dev/null 2>&1; do
    sleep 1
done
echo "PostgreSQL is ready!"

echo "Creating database schema..."
cd /app
python scripts/create_schema.py --echo-sql

echo "Inserting sample data..."
python scripts/insert_sample_data.py

echo "Starting FastAPI server..."
exec uvicorn app:app --host 0.0.0.0 --port 7000
