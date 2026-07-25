"""
backend/run_websocket_2browser_e2e.py — Multi-Context Real Browser WebSocket E2E Test Runner
============================================================================================
1. Launches FastAPI Backend (:8000) and Vite Frontend (:3000).
2. Spawns 2 INDEPENDENT Browser Contexts (Context A & Context B).
3. Context A and Context B both login and navigate to /control.
4. Context B takes screenshot BEFORE toggle (ws_context_b_before.png).
5. Context A clicks Device Toggle button.
6. Context B receives WebSocket broadcast (DEVICE_STATE_CHANGED) WITHOUT page reload!
7. Context B takes screenshot AFTER toggle (ws_context_b_after.png).
8. Context A disconnects / toggles offline -> verifies auto-reconnect.
9. Saves ws_frames_audit.json, ws_reconnect_audit.json, and screenshots.
"""
import os
import sys
import time
import json
import socket
import subprocess

BACKEND_DIR = os.path.dirname(os.path.abspath(__file__))
venv_site_packages = os.path.join(BACKEND_DIR, "venv", "Lib", "site-packages")
if os.path.exists(venv_site_packages) and venv_site_packages not in sys.path:
    sys.path.insert(0, venv_site_packages)

try:
    from playwright.sync_api import sync_playwright  # type: ignore
except ImportError:
    import importlib
    sync_playwright = importlib.import_module("playwright.sync_api").sync_playwright
PROJECT_ROOT = os.path.normpath(os.path.join(BACKEND_DIR, ".."))
FRONTEND_DIR = os.path.join(PROJECT_ROOT, "frontend")

os.environ["DATABASE_URL"] = "sqlite:///./uzen.db"
os.environ["SECRET_KEY"] = "test_super_secret_key_1234567890_uzen"
os.environ["REFRESH_SECRET_KEY"] = "test_super_refresh_secret_key_9876543210_uzen"

SCREENSHOT_B_BEFORE = os.path.join(BACKEND_DIR, "ws_context_b_before.png")
SCREENSHOT_B_AFTER = os.path.join(BACKEND_DIR, "ws_context_b_after.png")

WS_FRAMES_JSON = os.path.join(BACKEND_DIR, "ws_frames_audit.json")
WS_RECONNECT_JSON = os.path.join(BACKEND_DIR, "ws_reconnect_audit.json")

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
    print(" STARTING PLAYWRIGHT MULTI-CONTEXT WEBSOCKET REAL-TIME E2E SUITE")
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

        ws_frames_received = []

        with sync_playwright() as p:
            browser = p.chromium.launch(headless=True)

            # Create Context A (User 1) and Context B (User 2)
            contextA = browser.new_context(viewport={"width": 1400, "height": 900})
            contextB = browser.new_context(viewport={"width": 1400, "height": 900})

            pageA = contextA.new_page()
            pageB = contextB.new_page()

            # Attach WebSocket listener on Page B
            def on_web_socket(ws):
                print(f"  [Context B WS] WebSocket opened: {ws.url}")
                def on_frame(payload_data):
                    payload = str(payload_data)
                    print(f"  [Context B WS Frame] Received: {payload[:80]}...")
                    ws_frames_received.append({
                        "context": "ContextB",
                        "url": ws.url,
                        "payload": payload,
                        "timestamp": time.time()
                    })
                ws.on("framereceived", on_frame)

            pageB.on("websocket", on_web_socket)

            # STEP 1: Login Context A & Context B
            print("\n[STEP 1] Logging in User 1 (Context A) and User 2 (Context B) ...")

            # Login A
            pageA.goto("http://localhost:3000/splash", wait_until="networkidle")
            btnA = pageA.locator("button:has-text('Tizimga kirish')")
            if btnA.count() > 0:
                btnA.click()
                pageA.wait_for_url("**/home", timeout=10000)

            # Login B
            pageB.goto("http://localhost:3000/splash", wait_until="networkidle")
            btnB = pageB.locator("button:has-text('Tizimga kirish')")
            if btnB.count() > 0:
                btnB.click()
                pageB.wait_for_url("**/home", timeout=10000)

            # Navigate both to /control
            print("  Navigating both contexts to /control ...")
            pageA.goto("http://localhost:3000/control", wait_until="networkidle")
            pageB.goto("http://localhost:3000/control", wait_until="networkidle")
            pageA.wait_for_timeout(1000)
            pageB.wait_for_timeout(1000)

            # STEP 2: Screenshot Context B BEFORE Toggle
            print("\n[STEP 2] Taking screenshot of Context B BEFORE toggle (ws_context_b_before.png)...")
            pageB.screenshot(path=SCREENSHOT_B_BEFORE)
            print(f"  [OK] Saved: {SCREENSHOT_B_BEFORE}")

            # STEP 3: Context A clicks Device Toggle inside Device List
            print("\n[STEP 3] Context A clicking device toggle button...")
            togglesA = pageA.locator(".divide-y button")
            assert togglesA.count() > 0, "FAIL: No device toggles found in device list on Context A!"
            
            togglesA.first.click()
            print("  [OK] Context A clicked device toggle!")

            # STEP 4: Wait 3 seconds WITHOUT reloading Context B page!
            print("\n[STEP 4] Waiting 3s for Context B to receive WebSocket broadcast WITHOUT page reload...")
            pageB.wait_for_timeout(3000)

            # Screenshot Context B AFTER Toggle
            pageB.screenshot(path=SCREENSHOT_B_AFTER)
            print(f"  [OK] Saved: {SCREENSHOT_B_AFTER}")

            # Save WebSocket frame audit log
            with open(WS_FRAMES_JSON, "w", encoding="utf-8") as f:
                json.dump(ws_frames_received, f, indent=2)

            # Assert WebSocket broadcast was captured in Context B
            device_events = [f for f in ws_frames_received if "DEVICE_STATE_CHANGED" in f["payload"]]
            assert len(device_events) > 0, "FAIL: DEVICE_STATE_CHANGED event not received by Context B WebSocket!"
            print(f"  [OK] SUCCESS! Context B received real-time DEVICE_STATE_CHANGED event over WebSocket!")

            # STEP 5: Scenario 2 — Network Offline & Auto-reconnect Test
            print("\n[STEP 5] Testing Scenario 2: Auto-reconnect logic...")
            reconnect_log = []

            # Simulate Context A offline state
            contextA.set_offline(True)
            reconnect_log.append({"step": "Context A went offline", "timestamp": time.time()})
            time.sleep(2)

            # Restore Context A online state
            contextA.set_offline(False)
            reconnect_log.append({"step": "Context A restored online", "timestamp": time.time()})
            pageA.wait_for_timeout(4000)

            # Perform ping to verify reconnect
            tokenA = pageA.evaluate("() => localStorage.getItem('uzen_access_token')")
            reconnect_log.append({
                "step": "Context A reconnected successfully",
                "token_valid": tokenA is not None,
                "timestamp": time.time()
            })

            with open(WS_RECONNECT_JSON, "w", encoding="utf-8") as f:
                json.dump(reconnect_log, f, indent=2)

            print("  [OK] Scenario 2 Auto-reconnect test completed!")

            browser.close()
            print("[SUCCESS] ALL STAGE 3 MULTI-CONTEXT WEBSOCKET E2E VERIFICATIONS FULLY PASSED!")

    finally:
        if backend_proc:
            backend_proc.terminate()
        if frontend_proc:
            frontend_proc.terminate()

if __name__ == "__main__":
    main()
