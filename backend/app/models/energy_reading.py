from datetime import datetime
from sqlalchemy import Column, Integer, Float, ForeignKey, DateTime
from sqlalchemy.orm import relationship
from app.db.session import Base

class EnergyReading(Base):
  __tablename__ = "energy_readings"

  id = Column(Integer, primary_key=True, index=True)
  device_id = Column(Integer, ForeignKey("devices.id"), nullable=False)
  power_kw = Column(Float, nullable=False)
  energy_kwh = Column(Float, nullable=False)
  solar_kw = Column(Float, default=0.0)
  timestamp = Column(DateTime, default=datetime.utcnow, index=True)

  device = relationship("Device", back_populates="readings")
