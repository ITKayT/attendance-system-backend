#!/usr/bin/env python
"""
Database initialization script for Docker container.
Runs database setup scripts in sequence.
"""
import argparse
import os
import sys
import time
import subprocess
from pathlib import Path

def wait_for_postgres(max_retries: int = 30, delay: int = 2):
    """Wait for PostgreSQL to be ready"""
    print("Waiting for PostgreSQL to be ready...")
    for attempt in range(max_retries):
        try:
            result = subprocess.run(
                [
                    sys.executable,
                    "/app/scripts/test_db_connection.py"
                ],
                capture_output=True,
                text=True,
                timeout=10
            )
            if result.returncode == 0:
                print("✓ PostgreSQL is ready!")
                return True
        except Exception as e:
            print(f"Attempt {attempt + 1}/{max_retries}: {e}")
        
        if attempt < max_retries - 1:
            time.sleep(delay)
    
    print("✗ PostgreSQL failed to become ready")
    return False

def run_script(script_name: str, *args):
    """Run a Python script with given arguments"""
    script_path = f"/app/scripts/{script_name}"
    print(f"\n{'='*60}")
    print(f"Running: {script_name} {' '.join(args)}")
    print(f"{'='*60}")
    
    try:
        result = subprocess.run(
            [sys.executable, script_path, *args],
            cwd="/app",
            timeout=120
        )
        if result.returncode != 0:
            print(f"✗ {script_name} failed with exit code {result.returncode}")
            return False
        print(f"✓ {script_name} completed successfully")
        return True
    except subprocess.TimeoutExpired:
        print(f"✗ {script_name} timed out")
        return False
    except Exception as e:
        print(f"✗ Error running {script_name}: {e}")
        return False

def main(argv: list[str] | None = None):
    """Main initialization function"""
    parser = argparse.ArgumentParser(description="Database initialization")
    parser.add_argument(
        "--skip-init",
        action="store_true",
        help="Skip database initialization and only run the app"
    )
    args = parser.parse_args(argv)
    
    if args.skip_init:
        print("Skipping database initialization")
        return 0
    
    print("Starting database initialization...")
    
    # Wait for PostgreSQL
    if not wait_for_postgres():
        print("Failed to connect to PostgreSQL")
        return 1
    
    # Create schema
    if not run_script("create_schema.py"):
        print("Failed to create schema")
        return 1
    
    # Insert sample data
    if not run_script("insert_sample_data.py"):
        print("Failed to insert sample data")
        return 1
    
    print("\n" + "="*60)
    print("✓ Database initialization completed successfully!")
    print("="*60)
    return 0

if __name__ == "__main__":
    sys.exit(main())
