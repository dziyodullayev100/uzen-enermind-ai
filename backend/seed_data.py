import sys
import os
from datetime import datetime, timezone, timedelta

from app.db.session import SessionLocal, engine, Base
from app.models.user import User
from app.models.building import Building
from app.models.device import Device
from app.models.energy_reading import EnergyReading
from app.core.security import get_password_hash

def seed():
  print("[seed] Ma'lumotlar bazasi to'ldirilmoqda...")
  # Jadvallar mavjud bo'lsa ham xavfsiz — faqat yangi yozuvlar qo'shiladi
  Base.metadata.create_all(bind=engine)
  db = SessionLocal()

  try:
    # ── 1. Admin foydalanuvchi ──────────────────────────────────────────────
    demo_user = db.query(User).filter(User.email == "admin@uzen.uz").first()
    if not demo_user:
      demo_user = User(
        email="admin@uzen.uz",
        hashed_password=get_password_hash("admin123"),
        full_name="Sevinch (Admin)",
        role="admin"
      )
      db.add(demo_user)
      db.commit()
      db.refresh(demo_user)
      print(f"[seed] Foydalanuvchi yaratildi: {demo_user.email}")
    else:
      print(f"[seed] Foydalanuvchi mavjud: {demo_user.email} — o'tkazib yuborildi")

    # ── 2. Bino ────────────────────────────────────────────────────────────
    building = db.query(Building).filter(Building.owner_id == demo_user.id).first()
    if not building:
      building = Building(
        name="EnerMind Binosi A-Blok",
        address="Toshkent shahri, Amir Temur ko'chasi 10",
        total_area_sqm=3500.0,
        owner_id=demo_user.id
      )
      db.add(building)
      db.commit()
      db.refresh(building)
      print(f"[seed] Bino yaratildi: {building.name}")
    else:
      print(f"[seed] Bino mavjud: {building.name} — o'tkazib yuborildi")

    # ── 3. Qurilmalar ──────────────────────────────────────────────────────
    # category: 'HVAC' | 'Yoritish' | 'Quyosh' | 'Batareya'
    # MUHIM: readings.py /summary endpoint 'Quyosh' kategoriya bo'yicha solar ajratadi
    devices_data = [
      {"name": "Sovitish tizimi (HVAC Chiller)",    "category": "HVAC",     "power_rating_kw": 18.5, "target_temp": 23.0, "is_active": True},
      {"name": "Isitish tizimi (Kotyol A)",          "category": "HVAC",     "power_rating_kw": 0.0,  "target_temp": 18.0, "is_active": False},
      {"name": "Bino LED Yoritgichlar 1-Qavat",      "category": "Yoritish", "power_rating_kw": 4.2,  "target_temp": None, "is_active": True},
      {"name": "Quyosh Inverteri #1 (Roof 50kW)",    "category": "Quyosh",   "power_rating_kw": 18.4, "target_temp": None, "is_active": True},
      {"name": "BESS Batareya Zaxira Tizimi",        "category": "Batareya", "power_rating_kw": 15.0, "target_temp": None, "is_active": True},
    ]

    for d_info in devices_data:
      dev = db.query(Device).filter(
        Device.name == d_info["name"],
        Device.building_id == building.id
      ).first()

      if not dev:
        dev = Device(
          name=d_info["name"],
          category=d_info["category"],
          building_id=building.id,
          is_active=d_info["is_active"],
          power_rating_kw=d_info["power_rating_kw"],
          target_temp=d_info["target_temp"]
        )
        db.add(dev)
        db.commit()
        db.refresh(dev)

        # Oxirgi 24 soat uchun energiya o'qishlari seed qilinadi
        now = datetime.now(timezone.utc)
        for h in range(24):
          ts = now - timedelta(hours=(24 - h))
          solar_val = d_info["power_rating_kw"] if (dev.category == "Quyosh" and 9 <= h <= 17) else 0.0
          reading = EnergyReading(
            device_id=dev.id,
            power_kw=d_info["power_rating_kw"] if d_info["is_active"] else 0.0,
            energy_kwh=d_info["power_rating_kw"] * 1.0 if d_info["is_active"] else 0.0,
            solar_kw=solar_val,
            timestamp=ts
          )
          db.add(reading)
        db.commit()
        print(f"[seed] Qurilma yaratildi: {dev.name}")
      else:
        print(f"[seed] Qurilma mavjud: {dev.name} — o'tkazib yuborildi")

  finally:
    db.close()

  print("[seed] Ma'lumotlar bazasi to'ldirildi!")

if __name__ == "__main__":
  seed()
