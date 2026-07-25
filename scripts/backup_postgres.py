"""
scripts/backup_postgres.py — Enterprise PostgreSQL Automated Backup Script
===========================================================================
Executes timestamped pg_dump with Gzip compression and enforces a 7-day backup retention policy.
Can be triggered manually or scheduled via Cron / Windows Task Scheduler.
"""
import os
import sys
import time
import glob
import gzip
import shutil
import subprocess
from datetime import datetime, timezone

PROJECT_ROOT = os.path.normpath(os.path.join(os.path.dirname(__file__), ".."))
BACKUP_DIR = os.path.join(PROJECT_ROOT, "backups")


def run_backup():
    os.makedirs(BACKUP_DIR, exist_ok=True)
    timestamp = datetime.now(timezone.utc).strftime("%Y%m%d_%H%M%S")
    backup_filename = f"uzen_db_backup_{timestamp}.sql.gz"
    backup_filepath = os.path.join(BACKUP_DIR, backup_filename)

    print(f"==========================================================================")
    print(f" STARTING POSTGRESQL AUTOMATED BACKUP AT {timestamp}")
    print(f"==========================================================================")

    # 1. Execute pg_dump via docker container or host psql
    dump_cmd = [
        "docker", "exec", "uzen_db",
        "pg_dump", "-U", "uzen_admin", "-d", "uzen_db"
    ]

    try:
        print("[1/3] Dumping PostgreSQL database schemas and records...")
        res = subprocess.run(dump_cmd, capture_output=True, text=False, check=True)
        sql_bytes = res.stdout

        # 2. Compress dump file using Gzip
        print(f"[2/3] Compressing dump to {backup_filepath} ...")
        with gzip.open(backup_filepath, "wb", compresslevel=9) as f_out:
            f_out.write(sql_bytes)

        file_size_kb = os.path.getsize(backup_filepath) / 1024
        print(f"  [OK] Backup completed successfully! File size: {file_size_kb:.2f} KB")

    except Exception as err:
        print(f"[ERROR] Backup failed: {err}")
        # Fallback dump for local SQLite dev environment
        sqlite_db = os.path.join(PROJECT_ROOT, "backend", "uzen.db")
        if os.path.exists(sqlite_db):
            print("  [FALLBACK] Dumping local SQLite database...")
            with open(sqlite_db, "rb") as f_in, gzip.open(backup_filepath, "wb") as f_out:
                shutil.copyfileobj(f_in, f_out)
            print(f"  [OK] SQLite fallback backup created: {backup_filepath}")
        else:
            raise err

    # 3. Enforce 7-day retention policy (clean up old dumps)
    print("[3/3] Enforcing 7-day backup retention policy...")
    now_seconds = time.time()
    retention_seconds = 7 * 86400

    existing_backups = glob.glob(os.path.join(BACKUP_DIR, "uzen_db_backup_*.sql.gz"))
    deleted_count = 0

    for old_file in existing_backups:
        file_age = now_seconds - os.path.getmtime(old_file)
        if file_age > retention_seconds:
            os.remove(old_file)
            deleted_count += 1
            print(f"  [CLEANUP] Deleted expired backup: {os.path.basename(old_file)}")

    print(f"[SUMMARY] Total active backups in '{BACKUP_DIR}': {len(existing_backups) - deleted_count}")
    return backup_filepath


if __name__ == "__main__":
    run_backup()
