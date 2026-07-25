from typing import Optional
from datetime import datetime
from pydantic import BaseModel

class DeviceCreate(BaseModel):
  name: str
  category: str # 'HVAC', 'Lighting', 'Solar', 'Battery'
  building_id: int
  power_rating_kw: Optional[float] = 0.0
  target_temp: Optional[float] = None

class DeviceUpdate(BaseModel):
  name: Optional[str] = None
  is_active: Optional[bool] = None
  power_rating_kw: Optional[float] = None
  target_temp: Optional[float] = None

class DeviceOut(BaseModel):
  id: int
  name: str
  category: str
  building_id: int
  is_active: bool
  power_rating_kw: float
  target_temp: Optional[float]
  created_at: datetime

  class Config:
    from_attributes = True
