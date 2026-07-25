from typing import List, Optional
from pydantic import BaseModel

class HourlyReadingInput(BaseModel):
  hour: int # 0 - 23
  power_kw: float
  solar_kw: Optional[float] = 0.0
  temp_c: Optional[float] = 25.0

class PredictRequest(BaseModel):
  building_id: int
  readings_history: List[HourlyReadingInput]

class ForecastHourOutput(BaseModel):
  hour: int
  forecast_kw: float
  confidence_interval: float

class PredictResponse(BaseModel):
  building_id: int
  model_used: str
  forecast_24h: List[ForecastHourOutput]
  total_predicted_kwh: float

class AnomalyRecommendation(BaseModel):
  id: int
  title: str
  description: str
  potential_savings_uzs: str
  impact: str # 'Yuqori', 'O'rta', 'Past'
  type: str # 'hvac', 'solar', 'battery'

class RecommendationResponse(BaseModel):
  building_id: int
  anomalies_detected: int
  recommendations: List[AnomalyRecommendation]
