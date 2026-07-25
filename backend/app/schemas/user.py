from typing import Optional
from datetime import datetime
from pydantic import BaseModel, EmailStr

class UserCreate(BaseModel):
  email: EmailStr
  password: str
  full_name: Optional[str] = None
  role: Optional[str] = "user"

class UserOut(BaseModel):
  id: int
  email: EmailStr
  full_name: Optional[str]
  role: str
  is_active: bool
  created_at: datetime

  class Config:
    from_attributes = True

class Token(BaseModel):
  access_token: str
  token_type: str = "bearer"
  user: UserOut

class TokenPayload(BaseModel):
    sub: Optional[int] = None


class RefreshResponse(BaseModel):
    """POST /api/auth/refresh javobida qaytariladigan schema."""
    access_token: str
    token_type: str = "bearer"
