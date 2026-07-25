from fastapi.testclient import TestClient
from app.main import app

client = TestClient(app)

def test_endpoints():
  print("Testing FastAPI Endpoints...")

  # 1. Root
  r = client.get("/")
  assert r.status_code == 200
  print("[OK] Root Endpoint:", r.json())

  # 2. Login
  r = client.post("/api/auth/login", data={"username": "admin@uzen.uz", "password": "admin123"})
  assert r.status_code == 200, f"Login failed: {r.text}"
  token_data = r.json()
  token = token_data["access_token"]
  print("[OK] JWT Auth Login. Token generated successfully.")

  headers = {"Authorization": f"Bearer {token}"}

  # 3. Get Me
  r = client.get("/api/auth/me", headers=headers)
  assert r.status_code == 200
  print("[OK] Profile Fetch (/api/auth/me):", r.json()["email"])

  # 4. Buildings
  r = client.get("/api/buildings", headers=headers)
  assert r.status_code == 200
  print("[OK] Buildings List:", len(r.json()), "buildings found.")

  # 5. Devices
  r = client.get("/api/devices", headers=headers)
  assert r.status_code == 200
  print("[OK] Devices List:", len(r.json()), "devices found.")

  # 6. Readings Summary
  r = client.get("/api/readings/summary", headers=headers)
  assert r.status_code == 200
  print("[OK] Energy Readings Summary:", r.json())

  print("\nSUCCESS: ALL BACKEND ENDPOINTS PASSED VERIFICATION!")

if __name__ == "__main__":
  test_endpoints()
