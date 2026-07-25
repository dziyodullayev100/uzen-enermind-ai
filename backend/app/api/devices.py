from typing import List
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from app.core.deps import get_db, get_current_user
from app.models.user import User
from app.models.device import Device
from app.schemas.device import DeviceCreate, DeviceUpdate, DeviceOut

router = APIRouter(prefix="/devices", tags=["Devices"])

@router.get("", response_model=List[DeviceOut])
def get_devices(building_id: int = None, db: Session = Depends(get_db), current_user: User = Depends(get_current_user)):
  query = db.query(Device)
  if building_id:
    query = query.filter(Device.building_id == building_id)
  return query.all()

@router.post("", response_model=DeviceOut)
def create_device(device_in: DeviceCreate, db: Session = Depends(get_db), current_user: User = Depends(get_current_user)):
  device = Device(
    name=device_in.name,
    category=device_in.category,
    building_id=device_in.building_id,
    power_rating_kw=device_in.power_rating_kw or 0.0,
    target_temp=device_in.target_temp
  )
  db.add(device)
  db.commit()
  db.refresh(device)
  return device

@router.patch("/{device_id}", response_model=DeviceOut)
def update_device(device_id: int, device_in: DeviceUpdate, db: Session = Depends(get_db), current_user: User = Depends(get_current_user)):
  device = db.query(Device).filter(Device.id == device_id).first()
  if not device:
    raise HTTPException(status_code=404, detail="Qurilma topilmadi")

  update_data = device_in.dict(exclude_unset=True)
  for field, value in update_data.items():
    setattr(device, field, value)

  db.commit()
  db.refresh(device)

  # Broadcast real-time device state change to all active WebSocket connections
  from datetime import datetime, timezone
  from app.api.websocket import manager
  manager.broadcast_sync({
    "event_type": "DEVICE_STATE_CHANGED",
    "device_id": device.id,
    "name": device.name,
    "category": device.category,
    "is_active": device.is_active,
    "power_rating_kw": device.power_rating_kw,
    "target_temp": device.target_temp,
    "timestamp": datetime.now(timezone.utc).isoformat()
  })

  return device
