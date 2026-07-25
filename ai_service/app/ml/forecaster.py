import numpy as np
import pandas as pd
from sklearn.linear_model import LinearRegression
from sklearn.ensemble import RandomForestRegressor
from typing import List
from app.schemas.prediction import HourlyReadingInput, ForecastHourOutput, PredictResponse

class EnergyForecaster:
  def __init__(self):
    self.model = RandomForestRegressor(n_estimators=50, random_state=42)
    self._fit_initial_baseline()

  def _fit_initial_baseline(self):
    # Train initial baseline on synthetic 7-day hourly energy profiles
    hours = np.tile(np.arange(24), 7)
    # Typical building load curve (peaks around 14:00 - 16:00)
    base_load = 15.0 + 20.0 * np.sin((hours - 6) * np.pi / 12) ** 2
    noise = np.random.normal(0, 1.5, len(hours))
    load = np.maximum(5.0, base_load + noise)

    X = hours.reshape(-1, 1)
    y = load
    self.model.fit(X, y)

  def predict_24h(self, building_id: int, history: List[HourlyReadingInput]) -> PredictResponse:
    if len(history) >= 12:
      # Online re-fit on provided building historical telemetry
      X_hist = np.array([r.hour for r in history]).reshape(-1, 1)
      y_hist = np.array([r.power_kw for r in history])
      self.model.fit(X_hist, y_hist)

    future_hours = np.arange(24).reshape(-1, 1)
    predictions = self.model.predict(future_hours)

    forecast_list = []
    total_kwh = 0.0

    for h, val in zip(range(24), predictions):
      pred_val = round(float(val), 2)
      total_kwh += pred_val
      forecast_list.append(
        ForecastHourOutput(
          hour=h,
          forecast_kw=pred_val,
          confidence_interval=round(pred_val * 0.05, 2)
        )
      )

    return PredictResponse(
      building_id=building_id,
      model_used="RandomForestRegressor (Scikit-Learn)",
      forecast_24h=forecast_list,
      total_predicted_kwh=round(total_kwh, 2)
    )

forecaster = EnergyForecaster()
