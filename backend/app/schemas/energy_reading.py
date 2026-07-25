from datetime import datetime
from pydantic import BaseModel

class ReadingCreate(BaseModel):
  device_id: int
  power_kw: float
  energy_kwh: float
  solar_kw: float = 0.0

class ReadingOut(BaseModel):
  id: int
  device_id: int
  power_kw: float
  energy_kwh: float
  solar_kw: float
  timestamp: datetime

  class Config:
    from_attributes = True
