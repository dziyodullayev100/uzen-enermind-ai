from typing import List
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from app.core.deps import get_db, get_current_user
from app.models.user import User
from app.models.building import Building
from app.schemas.building import BuildingCreate, BuildingOut

router = APIRouter(prefix="/buildings", tags=["Buildings"])

@router.get("", response_model=List[BuildingOut])
def get_buildings(db: Session = Depends(get_db), current_user: User = Depends(get_current_user)):
  return db.query(Building).filter(Building.owner_id == current_user.id).all()

@router.post("", response_model=BuildingOut)
def create_building(building_in: BuildingCreate, db: Session = Depends(get_db), current_user: User = Depends(get_current_user)):
  building = Building(
    name=building_in.name,
    address=building_in.address,
    total_area_sqm=building_in.total_area_sqm or 0.0,
    owner_id=current_user.id
  )
  db.add(building)
  db.commit()
  db.refresh(building)
  return building

@router.get("/{building_id}", response_model=BuildingOut)
def get_building(building_id: int, db: Session = Depends(get_db), current_user: User = Depends(get_current_user)):
  building = db.query(Building).filter(Building.id == building_id, Building.owner_id == current_user.id).first()
  if not building:
    raise HTTPException(status_code=404, detail="Bino topilmadi")
  return building
