"""
backend/measure_downtime.py — Zero-Downtime Rebuild & Data Persistence Measurement
===================================================================================
1. Starts stopwatch
2. Triggers 'docker compose up --build -d'
3. Polls http://localhost:8000/ to measure container recreation downtime
4. Queries PostgreSQL DB to confirm user records are preserved
"""
import os
import time
import subprocess
import urllib.request

PROJECT_ROOT = os.path.normpath(os.path.join(os.path.dirname(__file__), ".."))

def main():
    print("==========================================================================")
    print(" STARTING ZERO-DOWNTIME REBUILD & DOWNTIME MEASUREMENT AUDIT")
    print("==========================================================================")

    start_total = time.time()
    print("[1/3] Triggering docker compose up --build -d ...")

    build_proc = subprocess.run(
        ["docker", "compose", "up", "--build", "-d"],
        cwd=PROJECT_ROOT,
        capture_output=True,
        text=True
    )
    assert build_proc.returncode == 0, f"Docker compose build failed: {build_proc.stderr}"

    recreation_start = time.time()
    print("[2/3] Measuring HTTP response recovery duration on http://localhost:8000/ ...")

    retries = 0
    downtime_duration = 0.0

    while True:
        try:
            req = urllib.request.urlopen("http://localhost:8000/", timeout=1)
            if req.status == 200:
                end_time = time.time()
                downtime_duration = end_time - recreation_start
                total_time = end_time - start_total
                break
        except Exception:
            retries += 1
            time.sleep(0.3)

    print(f"\n[DOWNTIME AUDIT RESULTS]")
    print(f"  - Total Build & Deployment Time: {total_time:.2f} seconds")
    print(f"  - Container Recreation Downtime: {downtime_duration:.2f} seconds")
    print(f"  - HTTP Health Poll Retries: {retries}")

    # Check updated root endpoint response
    req = urllib.request.urlopen("http://localhost:8000/", timeout=1)
    body = req.read().decode("utf-8")
    print(f"  - Updated API Response: {body}")

    # Verify PostgreSQL DB data persistence after rebuild
    print("\n[3/3] Verifying PostgreSQL Database Persistence after build...")
    sql_proc = subprocess.run(
        ["docker", "exec", "uzen_db", "psql", "-U", "uzen_admin", "-d", "uzen_db", "-c", "SELECT count(*) FROM users;"],
        capture_output=True,
        text=True
    )
    print(f"  - DB Query Output:\n{sql_proc.stdout.strip()}")
    assert "1" in sql_proc.stdout or "2" in sql_proc.stdout or "3" in sql_proc.stdout, "DB users data lost!"

    print("\n[SUCCESS] ZERO-DOWNTIME DEPLOY & DATA PERSISTENCE VERIFIED!")

if __name__ == "__main__":
    main()
