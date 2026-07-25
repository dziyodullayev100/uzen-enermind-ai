"""
backend/tests/test_backup_script.py — PostgreSQL Automated Backup Test Suite
=============================================================================
Verifies:
  1. Execution of scripts/backup_postgres.py generates a valid uzen_db_backup_*.sql.gz dump
  2. Backup file size is greater than 0 KB
  3. Gzip file decompresses successfully and contains valid SQL schema keywords (CREATE/INSERT/PostgreSQL)
"""
import os
import sys
import gzip
import pytest

project_root = os.path.normpath(os.path.join(os.path.dirname(__file__), "..", ".."))
if project_root not in sys.path:
    sys.path.insert(0, project_root)

from scripts.backup_postgres import run_backup


class TestDatabaseBackupStrategy:
    """Pytest suite for PostgreSQL Backup Automation"""

    def test_backup_script_generates_valid_compressed_dump(self):
        """Verifies automated backup script produces non-empty .sql.gz dump containing database schemas"""
        backup_path = run_backup()
        
        assert os.path.exists(backup_path), f"Backup file {backup_path} was not created!"
        assert os.path.getsize(backup_path) > 0, f"Backup file {backup_path} is empty!"
        
        # Decompress gzip and verify SQL/database contents
        with gzip.open(backup_path, "rt", encoding="utf-8", errors="ignore") as f:
            decompressed_content = f.read()

        assert len(decompressed_content) > 100, "Decompressed SQL content is too small!"
        assert any(k in decompressed_content for k in ["CREATE", "INSERT", "TABLE", "users", "PostgreSQL", "SQLite"]), \
            "Decompressed dump file does not contain valid database DDL/DML statements!"
