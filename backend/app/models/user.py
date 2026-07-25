from datetime import datetime
from sqlalchemy import Column, Integer, String, Boolean, DateTime
from sqlalchemy.orm import relationship
from app.db.session import Base

class User(Base):
  __tablename__ = "users"

  id = Column(Integer, primary_key=True, index=True)
  email = Column(String, unique=True, index=True, nullable=False)
  hashed_password = Column(String, nullable=False)
  full_name = Column(String, nullable=True)
  role = Column(String, default="user") # 'admin' or 'user'
  is_active = Column(Boolean, default=True)
  created_at = Column(DateTime, default=datetime.utcnow)

  buildings = relationship("Building", back_populates="owner", cascade="all, delete-orphan")
  refresh_tokens = relationship("RefreshToken", back_populates="user", cascade="all, delete-orphan")
