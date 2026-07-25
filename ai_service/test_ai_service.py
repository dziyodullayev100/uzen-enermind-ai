from fastapi.testclient import TestClient
from app.main import app

client = TestClient(app)

def test_ai_microservice():
  print("Testing AI Microservice Endpoints...")

  # 1. Health
  r = client.get("/health")
  assert r.status_code == 200
  print("[OK] Health check:", r.json())

  # 2. Predict 24h forecast
  payload = {
    "building_id": 1,
    "readings_history": [
      {"hour": h, "power_kw": 20.0 + (h % 5), "solar_kw": 10.0 if 10 <= h <= 16 else 0.0}
      for h in range(24)
    ]
  }

  r = client.post("/api/ai/predict", json=payload)
  assert r.status_code == 200, f"Prediction failed: {r.text}"
  res = r.json()
  print("[OK] 24h Energy Forecast Model:", res["model_used"])
  print("[OK] Total Predicted 24h kWh:", res["total_predicted_kwh"])
  assert len(res["forecast_24h"]) == 24

  # 3. Anomaly & Recommendations
  r = client.post("/api/ai/recommendations", json=payload)
  assert r.status_code == 200, f"Recommendation failed: {r.text}"
  rec_res = r.json()
  print("[OK] Anomalies Detected:", rec_res["anomalies_detected"])
  print("[OK] Generated Recommendations Count:", len(rec_res["recommendations"]))

  for rec in rec_res["recommendations"]:
    print(f"   -> [{rec['impact']}] {rec['title']} (Tejash: {rec['potential_savings_uzs']})")

  print("\nSUCCESS: ALL AI MICROSERVICE ENDPOINTS PASSED VERIFICATION!")

if __name__ == "__main__":
  test_ai_microservice()
