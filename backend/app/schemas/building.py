from typing import Optional
from datetime import datetime
from pydantic import BaseModel

class BuildingCreate(BaseModel):
  name: str
  address: Optional[str] = None
  total_area_sqm: Optional[float] = 0.0

class BuildingOut(BaseModel):
  id: int
  name: str
  address: Optional[str]
  total_area_sqm: float
  owner_id: int
  created_at: datetime

  class Config:
    from_attributes = True
