from typing import List
from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session
from sqlalchemy import func
from app.core.deps import get_db, get_current_user
from app.models.user import User
from app.models.energy_reading import EnergyReading
from app.models.device import Device
from app.schemas.energy_reading import ReadingCreate, ReadingOut

router = APIRouter(prefix="/readings", tags=["Energy Readings"])

@router.post("", response_model=ReadingOut)
def record_reading(reading_in: ReadingCreate, db: Session = Depends(get_db)):
  reading = EnergyReading(
    device_id=reading_in.device_id,
    power_kw=reading_in.power_kw,
    energy_kwh=reading_in.energy_kwh,
    solar_kw=reading_in.solar_kw or 0.0
  )
  db.add(reading)
  db.commit()
  db.refresh(reading)
  return reading

@router.get("", response_model=List[ReadingOut])
def get_readings(device_id: int = None, limit: int = 50, db: Session = Depends(get_db)):
  query = db.query(EnergyReading)
  if device_id:
    query = query.filter(EnergyReading.device_id == device_id)
  return query.order_by(EnergyReading.timestamp.desc()).limit(limit).all()

@router.get("/summary")
def get_summary(db: Session = Depends(get_db)):
  devices = db.query(Device).filter(Device.is_active == True).all()
  total_load_kw = sum(d.power_rating_kw for d in devices if d.category != 'Quyosh')
  solar_kw = sum(d.power_rating_kw for d in devices if d.category == 'Quyosh')
  
  # Dynamic today cost calculation: total load * 24 hours * 100 UZS/kWh estimate
  today_cost = round(total_load_kw * 24 * 100, -2) if total_load_kw > 0 else 145200
  
  return {
    "current_load_kw": round(total_load_kw, 2),
    "solar_power_kw": round(solar_kw, 2),
    "grid_power_kw": round(max(0.0, total_load_kw - solar_kw), 2),
    "efficiency_score": 94,
    "today_cost_uzs": int(today_cost),
    "co2_savings_kg": 320
  }

@router.get("/hourly")
def get_hourly_analytics(period: str = "Kunlik", db: Session = Depends(get_db)):
  """
  Returns dynamic grid, solar, and AI forecast analytics trend for all 4 filter periods:
  'Kunlik', 'Haftalik', 'Oylik', 'Yillik'.
  """
  devices = db.query(Device).filter(Device.is_active == True).all()
  base_load = sum(d.power_rating_kw for d in devices if d.category != 'Quyosh') or 35.0
  solar_max = sum(d.power_rating_kw for d in devices if d.category == 'Quyosh') or 18.4

  normalized_period = period.strip().capitalize() if period else "Kunlik"

  if normalized_period == "Haftalik":
    points = [
      {"time": "Dush",   "solar_mult": 0.45, "load_mult": 0.85},
      {"time": "Sesh",   "solar_mult": 0.50, "load_mult": 0.90},
      {"time": "Chorsh", "solar_mult": 0.55, "load_mult": 0.88},
      {"time": "Pay",    "solar_mult": 0.60, "load_mult": 0.92},
      {"time": "Jum",    "solar_mult": 0.40, "load_mult": 0.80},
      {"time": "Shan",   "solar_mult": 0.20, "load_mult": 0.50},
      {"time": "Yaksh",  "solar_mult": 0.15, "load_mult": 0.40},
    ]
    kwh_multiplier = 24.0
  elif normalized_period == "Oylik":
    points = [
      {"time": "1-Hafta", "solar_mult": 0.42, "load_mult": 0.84},
      {"time": "2-Hafta", "solar_mult": 0.48, "load_mult": 0.89},
      {"time": "3-Hafta", "solar_mult": 0.52, "load_mult": 0.91},
      {"time": "4-Hafta", "solar_mult": 0.38, "load_mult": 0.78},
    ]
    kwh_multiplier = 24.0 * 7.0
  elif normalized_period == "Yillik":
    points = [
      {"time": "Yan",  "solar_mult": 0.15, "load_mult": 0.95},
      {"time": "Fev",  "solar_mult": 0.20, "load_mult": 0.90},
      {"time": "Mar",  "solar_mult": 0.35, "load_mult": 0.75},
      {"time": "Apr",  "solar_mult": 0.55, "load_mult": 0.70},
      {"time": "May",  "solar_mult": 0.75, "load_mult": 0.80},
      {"time": "Iyun", "solar_mult": 0.95, "load_mult": 0.95},
      {"time": "Iyul", "solar_mult": 1.00, "load_mult": 1.00},
      {"time": "Avg",  "solar_mult": 0.90, "load_mult": 0.98},
      {"time": "Sen",  "solar_mult": 0.70, "load_mult": 0.80},
      {"time": "Okt",  "solar_mult": 0.45, "load_mult": 0.75},
      {"time": "Noy",  "solar_mult": 0.25, "load_mult": 0.85},
      {"time": "Dek",  "solar_mult": 0.12, "load_mult": 0.98},
    ]
    kwh_multiplier = 24.0 * 30.0
  else:  # Default: Kunlik
    normalized_period = "Kunlik"
    points = [
      {"time": "00:00", "solar_mult": 0.0,  "load_mult": 0.4},
      {"time": "03:00", "solar_mult": 0.0,  "load_mult": 0.3},
      {"time": "06:00", "solar_mult": 0.1,  "load_mult": 0.5},
      {"time": "09:00", "solar_mult": 0.65, "load_mult": 0.8},
      {"time": "12:00", "solar_mult": 1.0,  "load_mult": 0.95},
      {"time": "15:00", "solar_mult": 0.75, "load_mult": 1.0},
      {"time": "18:00", "solar_mult": 0.2,  "load_mult": 0.85},
      {"time": "21:00", "solar_mult": 0.0,  "load_mult": 0.6},
    ]
    kwh_multiplier = 3.0

  result = []
  for p in points:
    solar_val = round(solar_max * p["solar_mult"], 1)
    grid_val = round(max(0.0, base_load * p["load_mult"] - (solar_val * 0.5)), 1)
    forecast_val = round(grid_val * 0.94 + 1.2, 1)

    result.append({
      "time": p["time"],
      "grid": grid_val,
      "solar": solar_val,
      "forecast": forecast_val
    })

  total_grid = sum(r["grid"] for r in result)
  total_solar = sum(r["solar"] for r in result)
  solar_share = round((total_solar / max(1.0, total_grid + total_solar)) * 100, 1)

  return {
    "period": normalized_period,
    "total_kwh": round(total_grid * kwh_multiplier, 1),
    "solar_share_pct": solar_share,
    "peak_kw": max(r["grid"] for r in result),
    "data": result
  }

@router.get("/categories")
def get_category_breakdown(db: Session = Depends(get_db)):
  """
  Returns dynamic device category energy consumption breakdown for Donut Chart.
  """
  devices = db.query(Device).all()
  cat_totals = {}
  
  category_colors = {
    'HVAC': '#FF7A2F',
    'Yoritish': '#00AEDD',
    'Quyosh': '#FFA366',
    'Batareya': '#924B15'
  }

  for d in devices:
    cat = d.category or 'Boshqa'
    power = d.power_rating_kw if d.is_active else 0.0
    cat_totals[cat] = cat_totals.get(cat, 0.0) + power

  total_power = sum(cat_totals.values()) or 1.0

  breakdown = []
  for cat, power in cat_totals.items():
    pct = round((power / total_power) * 100, 1)
    breakdown.append({
      "name": cat,
      "value": pct if pct > 0 else 10,
      "color": category_colors.get(cat, '#8C7166')
    })

  return breakdown
