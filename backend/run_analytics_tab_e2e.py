"""
backend/run_analytics_tab_e2e.py — Playwright Real Browser E2E Automation for Analytics Tabs
=============================================================================================
Runs Chromium headless automation on http://localhost:3000/analytics:
  1. Opens /analytics (Kunlik period by default) -> Intercepts GET /api/readings/hourly?period=Kunlik -> Takes screenshot tab_kunlik.png
  2. Clicks 'Haftalik' tab -> Intercepts GET /api/readings/hourly?period=Haftalik -> Takes screenshot tab_haftalik.png
  3. Clicks 'Oylik' tab -> Intercepts GET /api/readings/hourly?period=Oylik -> Takes screenshot tab_oylik.png
  4. Clicks 'Yillik' tab -> Intercepts GET /api/readings/hourly?period=Yillik -> Takes screenshot tab_yillik.png
Saves network events to analytics_network_audit.json and analytics_network_audit.txt
"""
import os
import sys
import time
import json
import socket
import subprocess
from playwright.sync_api import sync_playwright

BACKEND_DIR = os.path.dirname(os.path.abspath(__file__))
PROJECT_ROOT = os.path.normpath(os.path.join(BACKEND_DIR, ".."))
FRONTEND_DIR = os.path.join(PROJECT_ROOT, "frontend")

os.environ["DATABASE_URL"] = "sqlite:///./uzen.db"
os.environ["SECRET_KEY"] = "test_super_secret_key_1234567890_uzen"
os.environ["REFRESH_SECRET_KEY"] = "test_super_refresh_secret_key_9876543210_uzen"

SCREENSHOT_KUNLIK = os.path.join(BACKEND_DIR, "tab_kunlik.png")
SCREENSHOT_HAFTALIK = os.path.join(BACKEND_DIR, "tab_haftalik.png")
SCREENSHOT_OYLIK = os.path.join(BACKEND_DIR, "tab_oylik.png")
SCREENSHOT_YILLIK = os.path.join(BACKEND_DIR, "tab_yillik.png")

NETWORK_LOG_JSON = os.path.join(BACKEND_DIR, "analytics_network_audit.json")
NETWORK_LOG_TXT = os.path.join(BACKEND_DIR, "analytics_network_audit.txt")

def is_port_open(port, host="127.0.0.1"):
    for h in [host, "localhost"]:
        try:
            with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as s:
                s.settimeout(1)
                if s.connect_ex((h, port)) == 0:
                    return True
        except Exception:
            pass
    return False

def wait_for_port(port, timeout=20):
    start = time.time()
    while time.time() - start < timeout:
        if is_port_open(port):
            return True
        time.sleep(0.5)
    return False

def main():
    print("==========================================================================")
    print(" STARTING PLAYWRIGHT REAL BROWSER ANALYTICS TABS E2E TEST")
    print("==========================================================================")

    py_executable = sys.executable
    backend_proc = None
    frontend_proc = None

    try:
        # Start servers if needed
        if not is_port_open(8000):
            print("[SERVER] Starting FastAPI Backend on port 8000...")
            backend_proc = subprocess.Popen(
                [py_executable, "-m", "uvicorn", "app.main:app", "--port", "8000", "--host", "127.0.0.1"],
                cwd=BACKEND_DIR,
                stdout=subprocess.DEVNULL,
                stderr=subprocess.DEVNULL
            )
            wait_for_port(8000)

        if not is_port_open(3000):
            print("[SERVER] Starting Vite Frontend on port 3000...")
            npx_cmd = "npx.cmd" if sys.platform == "win32" else "npx"
            frontend_proc = subprocess.Popen(
                [npx_cmd, "vite", "--host", "127.0.0.1", "--port", "3000"],
                cwd=FRONTEND_DIR,
                stdout=subprocess.DEVNULL,
                stderr=subprocess.DEVNULL
            )
            wait_for_port(3000, timeout=30)

        from seed_data import seed
        seed()

        network_events = []

        with sync_playwright() as p:
            browser = p.chromium.launch(headless=True)
            context = browser.new_context(viewport={"width": 1400, "height": 900})
            page = context.new_page()

            def on_request(req):
                if "hourly" in req.url or "readings" in req.url:
                    network_events.append({
                        "type": "REQUEST",
                        "method": req.method,
                        "url": req.url,
                        "timestamp": time.time()
                    })

            def on_response(res):
                if "hourly" in res.url or "readings" in res.url:
                    network_events.append({
                        "type": "RESPONSE",
                        "status": res.status,
                        "url": res.url,
                        "timestamp": time.time()
                    })

            page.on("request", on_request)
            page.on("response", on_response)

            # STEP 1: Login & Navigate to Analytics (/analytics)
            print("\n[STEP 1] Logging in and navigating to /analytics ...")
            page.goto("http://localhost:3000/splash", wait_until="networkidle")
            btn = page.locator("button:has-text('Tizimga kirish')")
            if btn.count() > 0:
                btn.click()
                page.wait_for_url("**/home", timeout=10000)

            page.goto("http://localhost:3000/analytics", wait_until="networkidle")
            page.wait_for_timeout(1000)
            page.screenshot(path=SCREENSHOT_KUNLIK)
            print(f"  [OK] Default 'Kunlik' analytics page loaded. Screenshot: {SCREENSHOT_KUNLIK}")

            # STEP 2: Click 'Haftalik' Tab
            print("\n[STEP 2] Clicking 'Haftalik' filter tab ...")
            haftalik_btn = page.locator("button:has-text('Haftalik')")
            assert haftalik_btn.count() > 0, "Haftalik tab button not found!"
            haftalik_btn.click()
            page.wait_for_timeout(1500)
            page.screenshot(path=SCREENSHOT_HAFTALIK)
            print(f"  [OK] 'Haftalik' tab active. Screenshot: {SCREENSHOT_HAFTALIK}")

            # STEP 3: Click 'Oylik' Tab
            print("\n[STEP 3] Clicking 'Oylik' filter tab ...")
            oylik_btn = page.locator("button:has-text('Oylik')")
            assert oylik_btn.count() > 0, "Oylik tab button not found!"
            oylik_btn.click()
            page.wait_for_timeout(1500)
            page.screenshot(path=SCREENSHOT_OYLIK)
            print(f"  [OK] 'Oylik' tab active. Screenshot: {SCREENSHOT_OYLIK}")

            # STEP 4: Click 'Yillik' Tab
            print("\n[STEP 4] Clicking 'Yillik' filter tab ...")
            yillik_btn = page.locator("button:has-text('Yillik')")
            assert yillik_btn.count() > 0, "Yillik tab button not found!"
            yillik_btn.click()
            page.wait_for_timeout(1500)
            page.screenshot(path=SCREENSHOT_YILLIK)
            print(f"  [OK] 'Yillik' tab active. Screenshot: {SCREENSHOT_YILLIK}")

            # Save Network Logs
            with open(NETWORK_LOG_JSON, "w", encoding="utf-8") as f:
                json.dump(network_events, f, indent=2)

            with open(NETWORK_LOG_TXT, "w", encoding="utf-8") as f:
                for ev in network_events:
                    prefix = "--> " if ev["type"] == "REQUEST" else "<-- "
                    status_str = f"[{ev['status']}]" if "status" in ev else f"[{ev['method']}]"
                    f.write(f"{prefix}{status_str:<6} {ev['url']}\n")

            print("\n========================================================")
            print(" NETWORK LOG (ANALYTICS PERIOD TAB REQUESTS & RESPONSES):")
            print("========================================================")
            for ev in network_events:
                prefix = "--> " if ev["type"] == "REQUEST" else "<-- "
                status_str = f"[{ev['status']}]" if "status" in ev else f"[{ev['method']}]"
                print(f"  {prefix}{status_str:<6} {ev['url']}")
            print("========================================================\n")

            # Assert all 4 periods were requested and returned 200 OK
            period_requests = [ev["url"] for ev in network_events if ev["type"] == "REQUEST" and "hourly" in ev["url"]]
            period_responses = [ev for ev in network_events if ev["type"] == "RESPONSE" and "hourly" in ev["url"]]

            print(f"  Total hourly period requests captured: {len(period_requests)}")
            for period_name in ["Kunlik", "Haftalik", "Oylik", "Yillik"]:
                matched_req = any(period_name in u for u in period_requests)
                assert matched_req, f"FAIL: Network request for period '{period_name}' was not sent by browser!"
                print(f"  [OK] Real Browser Network Request sent for period '{period_name}' (ketdi format).")

            for res in period_responses:
                assert res["status"] == 200, f"FAIL: Response status for {res['url']} was {res['status']}"

            browser.close()
            print("[SUCCESS] ALL 4 ANALYTICS PERIOD TABS (Kunlik, Haftalik, Oylik, Yillik) VERIFIED WITH REAL NETWORK EVIDENCE!")

    finally:
        if backend_proc:
            backend_proc.terminate()
        if frontend_proc:
            frontend_proc.terminate()

if __name__ == "__main__":
    main()
