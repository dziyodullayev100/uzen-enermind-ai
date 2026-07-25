"""
conftest.py — Backend test konfiguratsiyasi
===========================================
Barcha testlar uchun umumiy fixture'lar va DB setup.

Strategiya:
  1. app.db.session moduli IMPORT QILINISHIDAN OLDIN patchlanadi
  2. FILE-LEVEL SQLite bazasi ishlatiladi (in-memory emas) — module-scope
     fixture'lar orqali birga ishlaganda ma'lumot yo'qolmasligi uchun
  3. conftest jadvallarni yaratadi va har test faylidan oldin tozalaydi
"""
import os
import pytest
from sqlalchemy import create_engine, event
from sqlalchemy.orm import sessionmaker

# ─── 1. File-based SQLite: module-scope fixture'lar uchun ─────────────────────
#    in-memory SQLite scope=module bo'lganda muammo beradi (har connection yangi DB)
TEST_DB_PATH = os.path.join(os.path.dirname(__file__), "test_backend.db")
TEST_DB_URL = f"sqlite:///{TEST_DB_PATH}"

_test_engine = create_engine(
    TEST_DB_URL,
    connect_args={"check_same_thread": False, "timeout": 30}
)

@event.listens_for(_test_engine, "connect")
def _set_fk_pragma(dbapi_conn, _):
    cur = dbapi_conn.cursor()
    cur.execute("PRAGMA foreign_keys=ON")
    cur.close()

_TestingSessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=_test_engine)

# ─── 2. app.db.session ni patch qilamiz (import time'dan oldin) ───────────────
import app.db.session as _session_module
_session_module.engine = _test_engine
_session_module.SessionLocal = _TestingSessionLocal

# ─── 3. Modellarni import qilib jadvallarni yaratamiz ─────────────────────────
from app.db.session import Base
from app.models.user import User          # noqa: F401
from app.models.building import Building  # noqa: F401
from app.models.device import Device      # noqa: F401
from app.models.energy_reading import EnergyReading  # noqa: F401
from app.models.refresh_token import RefreshToken  # noqa: F401

Base.metadata.drop_all(bind=_test_engine)   # eskisini tozalab
Base.metadata.create_all(bind=_test_engine)  # yangi yaratamiz
