from datetime import datetime
from sqlalchemy import Column, Integer, String, Float, Boolean, ForeignKey, DateTime
from sqlalchemy.orm import relationship
from app.db.session import Base

class Device(Base):
  __tablename__ = "devices"

  id = Column(Integer, primary_key=True, index=True)
  name = Column(String, index=True, nullable=False)
  category = Column(String, nullable=False) # 'HVAC', 'Lighting', 'Solar', 'Battery'
  building_id = Column(Integer, ForeignKey("buildings.id"), nullable=False)
  is_active = Column(Boolean, default=True)
  power_rating_kw = Column(Float, default=0.0)
  target_temp = Column(Float, nullable=True) # HVAC for thermostats
  created_at = Column(DateTime, default=datetime.utcnow)

  building = relationship("Building", back_populates="devices")
  readings = relationship("EnergyReading", back_populates="device", cascade="all, delete-orphan")
