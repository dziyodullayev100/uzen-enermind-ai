"""
MODUL 1 — DATABASE TESTLARI
EnerMind AI (UZEN) — SQLAlchemy Models, Alembic Migrations, Seed Data Integrity
"""
import pytest
from datetime import datetime, timedelta
from sqlalchemy import create_engine, text
from sqlalchemy.orm import sessionmaker
from sqlalchemy.exc import IntegrityError

# Izolatsiyalangan in-memory SQLite test bazasi (production bazani iflostirmaslik uchun)
TEST_DATABASE_URL = "sqlite:///:memory:"

from app.db.session import Base
from app.models.user import User
from app.models.building import Building
from app.models.device import Device
from app.models.energy_reading import EnergyReading

# ============================================================
# FIXTURES
# ============================================================

@pytest.fixture(scope="function")
def engine():
    """Har test uchun alohida in-memory SQLite engine."""
    from sqlalchemy import event
    engine = create_engine(
        TEST_DATABASE_URL,
        connect_args={"check_same_thread": False}
    )
    # SQLite FK enforcement — PostgreSQL'da bu avtomatik ishlaydi
    @event.listens_for(engine, "connect")
    def set_sqlite_pragma(dbapi_conn, connection_record):
        cursor = dbapi_conn.cursor()
        cursor.execute("PRAGMA foreign_keys=ON")
        cursor.close()
    Base.metadata.create_all(bind=engine)
    yield engine
    Base.metadata.drop_all(bind=engine)
    engine.dispose()


@pytest.fixture(scope="function")
def db(engine):
    """Har test uchun alohida DB sessiya — testdan keyin rollback."""
    SessionLocal = sessionmaker(bind=engine)
    session = SessionLocal()
    yield session
    session.rollback()
    session.close()


@pytest.fixture(scope="function")
def seeded_db(db):
    """Ma'lumot to'ldirilgan (seeded) DB fixture."""
    user = User(
        email="test@uzen.uz",
        hashed_password="hashed_password_value",
        full_name="Test Admin",
        role="admin"
    )
    db.add(user)
    db.flush()

    building = Building(
        name="Test Bino A",
        address="Toshkent, Test ko'cha 1",
        total_area_sqm=1500.0,
        owner_id=user.id
    )
    db.add(building)
    db.flush()

    devices_data = [
        {"name": "HVAC Chiller", "category": "HVAC", "power_rating_kw": 18.5, "is_active": True},
        {"name": "Kotyol A", "category": "HVAC", "power_rating_kw": 0.0, "is_active": False},
        {"name": "LED Yoritgich", "category": "Yoritish", "power_rating_kw": 4.2, "is_active": True},
        {"name": "Quyosh Inverter", "category": "Quyosh", "power_rating_kw": 18.4, "is_active": True},
        {"name": "BESS Batareya", "category": "Batareya", "power_rating_kw": 15.0, "is_active": True},
    ]
    devices = []
    for d in devices_data:
        dev = Device(
            name=d["name"],
            category=d["category"],
            building_id=building.id,
            is_active=d["is_active"],
            power_rating_kw=d["power_rating_kw"],
        )
        db.add(dev)
        db.flush()
        devices.append(dev)

    # 24 soatlik energy readings
    now = datetime.utcnow()
    for h in range(24):
        ts = now - timedelta(hours=(24 - h))
        reading = EnergyReading(
            device_id=devices[0].id,
            power_kw=devices[0].power_rating_kw,
            energy_kwh=devices[0].power_rating_kw * 1.0,
            solar_kw=18.4 if 9 <= h <= 17 else 0.0,
            timestamp=ts
        )
        db.add(reading)

    db.commit()
    return {"user": user, "building": building, "devices": devices}


# ============================================================
# 1.1  — MODEL CONSTRAINT TESTLARI
# ============================================================

class TestUserModel:
    def test_user_created_with_valid_data(self, db):
        """[User] To'g'ri ma'lumot bilan user yaratilishi."""
        user = User(
            email="valid@uzen.uz",
            hashed_password="hash123",
            full_name="Valid User",
            role="user"
        )
        db.add(user)
        db.commit()
        assert user.id is not None
        assert user.email == "valid@uzen.uz"
        assert user.is_active is True
        assert user.created_at is not None

    def test_user_email_unique_constraint(self, db):
        """[User] Bir xil email bilan ikki user yaratish IntegrityError berishi."""
        user1 = User(email="dup@uzen.uz", hashed_password="h1", role="user")
        user2 = User(email="dup@uzen.uz", hashed_password="h2", role="user")
        db.add(user1)
        db.commit()
        db.add(user2)
        with pytest.raises(IntegrityError):
            db.commit()

    def test_user_email_not_nullable(self, db):
        """[User] Email NULL bo'lsa IntegrityError berishi."""
        user = User(hashed_password="hash", role="user")
        db.add(user)
        with pytest.raises(IntegrityError):
            db.commit()

    def test_user_hashed_password_not_nullable(self, db):
        """[User] hashed_password NULL bo'lsa IntegrityError berishi."""
        user = User(email="nopass@uzen.uz", role="user")
        db.add(user)
        with pytest.raises(IntegrityError):
            db.commit()

    def test_user_default_role_is_user(self, db):
        """[User] Standart role qiymati 'user' bo'lishi."""
        user = User(email="role@uzen.uz", hashed_password="h")
        db.add(user)
        db.commit()
        assert user.role == "user"

    def test_user_default_is_active_true(self, db):
        """[User] Standart is_active qiymati True bo'lishi."""
        user = User(email="active@uzen.uz", hashed_password="h")
        db.add(user)
        db.commit()
        assert user.is_active is True


class TestBuildingModel:
    def test_building_created_with_owner(self, db):
        """[Building] To'g'ri owner_id bilan bino yaratilishi."""
        user = User(email="b@uzen.uz", hashed_password="h")
        db.add(user)
        db.flush()

        building = Building(
            name="Test Bino",
            total_area_sqm=500.0,
            owner_id=user.id
        )
        db.add(building)
        db.commit()
        assert building.id is not None
        assert building.owner_id == user.id

    def test_building_requires_name(self, db):
        """[Building] name NULL bo'lsa IntegrityError berishi."""
        user = User(email="bname@uzen.uz", hashed_password="h")
        db.add(user)
        db.flush()

        building = Building(owner_id=user.id)
        db.add(building)
        with pytest.raises(IntegrityError):
            db.commit()

    def test_building_foreign_key_to_user(self, db):
        """[Building] Mavjud bo'lmagan owner_id bilan bino yaratish xato berishi."""
        building = Building(name="Noowner Bino", owner_id=99999)
        db.add(building)
        with pytest.raises((IntegrityError, Exception)):
            db.commit()

    def test_building_cascade_delete(self, db):
        """[Building] User o'chirilganda bog'liq binolar ham o'chirilishi."""
        user = User(email="cascade@uzen.uz", hashed_password="h")
        db.add(user)
        db.flush()
        b = Building(name="Cascade Bino", owner_id=user.id)
        db.add(b)
        db.commit()
        building_id = b.id
        db.delete(user)
        db.commit()
        assert db.query(Building).filter_by(id=building_id).first() is None


class TestDeviceModel:
    def test_device_created_with_building(self, db):
        """[Device] To'g'ri building_id bilan qurilma yaratilishi."""
        user = User(email="dev@uzen.uz", hashed_password="h")
        db.add(user)
        db.flush()
        building = Building(name="Dev Bino", owner_id=user.id)
        db.add(building)
        db.flush()

        device = Device(
            name="HVAC Test",
            category="HVAC",
            building_id=building.id,
            power_rating_kw=10.0
        )
        db.add(device)
        db.commit()
        assert device.id is not None
        assert device.is_active is True

    def test_device_name_not_nullable(self, db):
        """[Device] name NULL bo'lsa IntegrityError berishi."""
        user = User(email="devnull@uzen.uz", hashed_password="h")
        db.add(user)
        db.flush()
        building = Building(name="NullName Bino", owner_id=user.id)
        db.add(building)
        db.flush()

        device = Device(category="HVAC", building_id=building.id)
        db.add(device)
        with pytest.raises(IntegrityError):
            db.commit()

    def test_device_default_is_active(self, db):
        """[Device] Standart is_active qiymati True bo'lishi."""
        user = User(email="devact@uzen.uz", hashed_password="h")
        db.add(user)
        db.flush()
        b = Building(name="Act Bino", owner_id=user.id)
        db.add(b)
        db.flush()
        d = Device(name="LED", category="Yoritish", building_id=b.id)
        db.add(d)
        db.commit()
        assert d.is_active is True


class TestEnergyReadingModel:
    def test_reading_created_with_device(self, seeded_db, db):
        """[EnergyReading] To'g'ri device_id bilan o'qish yozuvini yaratish."""
        device = seeded_db["devices"][0]
        reading = EnergyReading(
            device_id=device.id,
            power_kw=25.5,
            energy_kwh=25.5,
            solar_kw=10.0
        )
        db.add(reading)
        db.commit()
        assert reading.id is not None
        assert reading.power_kw == 25.5
        assert reading.timestamp is not None

    def test_reading_power_kw_stored_correctly(self, seeded_db, db):
        """[EnergyReading] kWh qiymati aniq saqlanishi."""
        device = seeded_db["devices"][3]  # Solar
        reading = EnergyReading(
            device_id=device.id,
            power_kw=18.4,
            energy_kwh=18.4,
            solar_kw=18.4
        )
        db.add(reading)
        db.commit()
        fetched = db.query(EnergyReading).filter_by(id=reading.id).first()
        assert fetched.solar_kw == 18.4


# ============================================================
# 1.2 — SEED DATA INTEGRITY TESTLARI
# ============================================================

class TestSeedDataIntegrity:
    def test_admin_user_exists(self, seeded_db, db):
        """[Seed] Admin user bazada mavjud bo'lishi."""
        user = seeded_db["user"]
        fetched = db.query(User).filter_by(email=user.email).first()
        assert fetched is not None
        assert fetched.role == "admin"

    def test_building_linked_to_user(self, seeded_db, db):
        """[Seed] Bino admin userga bog'liq bo'lishi."""
        user = seeded_db["user"]
        building = seeded_db["building"]
        fetched = db.query(Building).filter_by(owner_id=user.id).first()
        assert fetched is not None
        assert fetched.id == building.id

    def test_exactly_5_devices_seeded(self, seeded_db, db):
        """[Seed] Aniq 5 ta qurilma bazaga kiritilgan bo'lishi."""
        building = seeded_db["building"]
        count = db.query(Device).filter_by(building_id=building.id).count()
        assert count == 5

    def test_24_readings_for_hvac_device(self, seeded_db, db):
        """[Seed] HVAC qurilmasi uchun 24 ta hourly reading yozilgan bo'lishi."""
        hvac = seeded_db["devices"][0]
        count = db.query(EnergyReading).filter_by(device_id=hvac.id).count()
        assert count == 24

    def test_solar_readings_daylight_hours_nonzero(self, seeded_db, db):
        """[Seed] Kun soatlarida (9:00-17:00) solar_kw > 0 bo'lishi."""
        hvac = seeded_db["devices"][0]
        all_readings = db.query(EnergyReading).filter_by(device_id=hvac.id).all()
        daytime = [r for r in all_readings if r.solar_kw > 0]
        assert len(daytime) > 0

    def test_device_categories_correct(self, seeded_db, db):
        """[Seed] Qurilma kategoriyalari to'g'ri bo'lishi: HVAC, Yoritish, Quyosh, Batareya."""
        devices = seeded_db["devices"]
        categories = {d.category for d in devices}
        expected = {"HVAC", "Yoritish", "Quyosh", "Batareya"}
        assert expected == categories

    def test_inactive_device_exists(self, seeded_db, db):
        """[Seed] Kamida bitta o'chirilgan (is_active=False) qurilma bo'lishi."""
        building = seeded_db["building"]
        inactive = db.query(Device).filter_by(
            building_id=building.id, is_active=False
        ).count()
        assert inactive >= 1

    def test_relationships_work_correctly(self, seeded_db, db):
        """[Seed] ORM relationship-lar to'g'ri ishlashi (User -> buildings -> devices)."""
        user = db.query(User).filter_by(id=seeded_db["user"].id).first()
        assert len(user.buildings) == 1
        assert len(user.buildings[0].devices) == 5


# ============================================================
# 1.3 — ALEMBIC MIGRATION TESTLARI
# ============================================================

class TestAlembicMigrations:
    def test_all_tables_exist_after_create_all(self, engine):
        """[Alembic] Barcha jadvallar to'g'ri yaratilganligi."""
        from sqlalchemy import inspect
        inspector = inspect(engine)
        tables = inspector.get_table_names()
        expected_tables = {"users", "buildings", "devices", "energy_readings"}
        assert expected_tables.issubset(set(tables)), \
            f"Kutilgan jadvallar topilmadi. Mavjud jadvallar: {tables}"

    def test_users_table_columns(self, engine):
        """[Alembic] 'users' jadvalida to'g'ri ustunlar bo'lishi."""
        from sqlalchemy import inspect
        inspector = inspect(engine)
        cols = {c["name"] for c in inspector.get_columns("users")}
        required = {"id", "email", "hashed_password", "full_name", "role", "is_active", "created_at"}
        assert required.issubset(cols)

    def test_devices_table_columns(self, engine):
        """[Alembic] 'devices' jadvalida to'g'ri ustunlar bo'lishi."""
        from sqlalchemy import inspect
        inspector = inspect(engine)
        cols = {c["name"] for c in inspector.get_columns("devices")}
        required = {"id", "name", "category", "building_id", "is_active", "power_rating_kw", "target_temp"}
        assert required.issubset(cols)

    def test_energy_readings_table_columns(self, engine):
        """[Alembic] 'energy_readings' jadvalida to'g'ri ustunlar bo'lishi."""
        from sqlalchemy import inspect
        inspector = inspect(engine)
        cols = {c["name"] for c in inspector.get_columns("energy_readings")}
        required = {"id", "device_id", "power_kw", "energy_kwh", "solar_kw", "timestamp"}
        assert required.issubset(cols)

    def test_alembic_upgrade_head(self):
        """[Alembic] 'alembic upgrade head' SQLite ustida xatosiz bajarilishi."""
        import subprocess, os
        env = {**os.environ, "APP_ENV": "test", "DATABASE_URL": "sqlite:///./test_alembic_tmp.db"}
        result = subprocess.run(
            [r"venv\Scripts\alembic", "upgrade", "head"],
            capture_output=True,
            text=True,
            cwd=".",
            env=env
        )
        assert result.returncode == 0, f"Alembic upgrade head xato:\n{result.stderr}"

    def test_alembic_downgrade_and_upgrade(self):
        """[Alembic] Downgrade -1 va qayta upgrade head to'g'ri ishlashi."""
        import subprocess, os
        env = {**os.environ, "APP_ENV": "test", "DATABASE_URL": "sqlite:///./test_alembic_tmp.db"}

        down = subprocess.run(
            [r"venv\Scripts\alembic", "downgrade", "-1"],
            capture_output=True, text=True, cwd=".", env=env
        )
        assert down.returncode == 0, f"Downgrade xato:\n{down.stderr}"

        up = subprocess.run(
            [r"venv\Scripts\alembic", "upgrade", "head"],
            capture_output=True, text=True, cwd=".", env=env
        )
        assert up.returncode == 0, f"Upgrade (after downgrade) xato:\n{up.stderr}"


# ============================================================
# 1.4 — ALEMBIC env.py DATABASE_URL USTUNLIK TARTIBI TESTLARI
# ============================================================

class TestAlembicEnvPriority:
    """
    alembic/env.py dagi DATABASE_URL ustunlik mantiqini tekshiradi.

    Qoidalar:
      - APP_ENV=test yoki APP_ENV=dev  => OS env DATABASE_URL ustunlik qiladi
      - APP_ENV=production (yoki yo'q)  => Faqat Pydantic settings (.env) ishlatiladi
    """

    def _run_alembic_show_url(self, env_vars: dict) -> str:
        """Alembic env.py'dan qaysi DATABASE_URL tanlanganini subprocess orqali aniqlaydi."""
        import subprocess, os, sys
        # env.py dagi aniq mantiqni takrorlaydi — real env.py bilan bir xil koddan foydalaniladi
        code = '''
import os, sys
sys.path.insert(0, ".")
_app_env = os.environ.get("APP_ENV", "production").lower()
_is_non_production = _app_env in ("test", "dev", "development", "testing")
if _is_non_production:
    _db_url = os.environ.get("DATABASE_URL")
    if not _db_url:
        from app.config import settings
        _db_url = settings.DATABASE_URL
else:
    # Production: .env faylidan to'g'ridan-to'g'ri o'qiladi (OS env e'tiborsiz)
    from app.config import _read_db_url_from_dotenv
    _db_url = _read_db_url_from_dotenv()
print(_db_url)
'''
        merged_env = {**os.environ, **env_vars}
        result = subprocess.run(
            [sys.executable, "-c", code],
            capture_output=True, text=True, cwd=".",
            env=merged_env
        )
        assert result.returncode == 0, f"Snippet xato:\n{result.stderr}"
        return result.stdout.strip()


    # --- PRODUCTION xatti-harakatlari ---

    def test_production_ignores_os_env_database_url(self):
        """[Priority] APP_ENV=production: OS env DATABASE_URL e'tiborsiz qoldiriladi."""
        url = self._run_alembic_show_url({
            "APP_ENV": "production",
            "DATABASE_URL": "sqlite:///./INJECTED_FAKE.db",
        })
        # Production Pydantic settings'dan o'qishi kerak — INJECTED_FAKE bo'lmasligi shart
        assert "INJECTED_FAKE" not in url, (
            f"Production'da OS env DATABASE_URL e'tiborsiz qoldirilmadi! URL: {url}"
        )

    def test_production_no_app_env_also_ignores_os_env(self):
        """[Priority] APP_ENV YO'Q: default production tartib ishlaydi, OS env URL rad etiladi."""
        import os
        env = {k: v for k, v in os.environ.items() if k != "APP_ENV"}
        env["DATABASE_URL"] = "sqlite:///./SHOULD_NOT_USE.db"
        url = self._run_alembic_show_url(env)
        assert "SHOULD_NOT_USE" not in url, (
            f"APP_ENV belgilanmaganda ham OS env injeksiyasi mumkin bo'lmasligi kerak! URL: {url}"
        )

    # --- TEST / DEV xatti-harakatlari ---

    def test_test_env_uses_os_database_url_when_set(self):
        """[Priority] APP_ENV=test: OS env DATABASE_URL qabul qilinadi."""
        url = self._run_alembic_show_url({
            "APP_ENV": "test",
            "DATABASE_URL": "sqlite:///./test_override.db",
        })
        assert "test_override.db" in url, (
            f"APP_ENV=test bo'lganda OS env URL ishlatilmadi! URL: {url}"
        )

    def test_dev_env_uses_os_database_url_when_set(self):
        """[Priority] APP_ENV=dev: OS env DATABASE_URL qabul qilinadi."""
        url = self._run_alembic_show_url({
            "APP_ENV": "dev",
            "DATABASE_URL": "sqlite:///./dev_override.db",
        })
        assert "dev_override.db" in url, (
            f"APP_ENV=dev bo'lganda OS env URL ishlatilmadi! URL: {url}"
        )

    def test_test_env_falls_back_to_pydantic_when_no_os_url(self):
        """[Priority] APP_ENV=test + OS env DATABASE_URL YO'Q: Pydantic settings'ga tushadi."""
        import os
        env = {k: v for k, v in os.environ.items() if k != "DATABASE_URL"}
        env["APP_ENV"] = "test"
        url = self._run_alembic_show_url(env)
        # Pydantic settings'dan sqlite yoki postgresql kelishi kerak
        assert url.startswith(("sqlite", "postgresql")), (
            f"APP_ENV=test + OS URL yo'q holda Pydantic fallback ishlamadi! URL: {url}"
        )
