from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from app.schemas.prediction import PredictRequest, PredictResponse, RecommendationResponse
from app.ml.forecaster import forecaster
from app.ml.anomaly_detector import anomaly_detector

app = FastAPI(
  title="EnerMind AI Service Microservice",
  version="1.0.0",
  docs_url="/docs",
  redoc_url="/redoc"
)

app.add_middleware(
  CORSMiddleware,
  allow_origins=["*"],
  allow_credentials=True,
  allow_methods=["*"],
  allow_headers=["*"],
)

@app.get("/")
def root():
  return {
    "service": "EnerMind AI Microservice",
    "status": "Online",
    "model": "RandomForestRegressor + Peak Anomaly Engine"
  }

@app.get("/health")
def health():
  return {"status": "healthy"}

@app.post("/api/ai/predict", response_model=PredictResponse)
def predict_energy(request: PredictRequest):
  return forecaster.predict_24h(request.building_id, request.readings_history)

@app.post("/api/ai/recommendations", response_model=RecommendationResponse)
def get_recommendations(request: PredictRequest):
  return anomaly_detector.analyze(request.building_id, request.readings_history)
