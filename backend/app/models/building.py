from datetime import datetime
from sqlalchemy import Column, Integer, String, Float, ForeignKey, DateTime
from sqlalchemy.orm import relationship
from app.db.session import Base

class Building(Base):
  __tablename__ = "buildings"

  id = Column(Integer, primary_key=True, index=True)
  name = Column(String, index=True, nullable=False)
  address = Column(String, nullable=True)
  total_area_sqm = Column(Float, default=0.0)
  owner_id = Column(Integer, ForeignKey("users.id"), nullable=False)
  created_at = Column(DateTime, default=datetime.utcnow)

  owner = relationship("User", back_populates="buildings")
  devices = relationship("Device", back_populates="building", cascade="all, delete-orphan")
