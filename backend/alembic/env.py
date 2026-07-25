import os
from logging.config import fileConfig
from sqlalchemy import engine_from_config
from sqlalchemy import pool
from alembic import context

from app.db.base import Base

# ---------------------------------------------------------------------------
# DATABASE_URL ustunlik tartibi (Priority Order)
#
# PRODUCTION  (APP_ENV=production  yoki belgilanmagan):
#   -> FAQAT Pydantic settings (.env fayli) ishlatiladi.
#   -> OS environment DATABASE_URL e'tiborsiz qoldiriladi.
#   -> Sababi: produksiyada tasodifiy env o'zgaruvchisi migratsiyani
#      noto'g'ri DB ga yo'naltirmasligini kafolatlash.
#
# TEST / DEV  (APP_ENV=test  yoki  APP_ENV=dev):
#   -> OS environment'dagi DATABASE_URL USTUNLIK qiladi.
#   -> Agar OS env bo'sh bo'lsa, Pydantic settings'ga tushadi.
#   -> Sababi: test frameworki (pytest) SQLite URL inject qila olsin,
#      Docker "db" hostiga ulanmasdan local testlar ishlayversin.
# ---------------------------------------------------------------------------

_app_env = os.environ.get("APP_ENV", "production").lower()
_is_non_production = _app_env in ("test", "dev", "development", "testing")

if _is_non_production:
  # Test/dev: OS env DATABASE_URL birinchi tekshiriladi (pytest inject qilishi uchun)
  _db_url = os.environ.get("DATABASE_URL")
  if not _db_url:
    from app.config import settings
    _db_url = settings.DATABASE_URL
else:
  # Production: .env faylidan to'g'ridan-to'g'ri o'qiladi
  # Pydantic settings ishlatilmaydi chunki u ham OS env'ni o'qiydi
  from app.config import _read_db_url_from_dotenv
  _db_url = _read_db_url_from_dotenv()

# this is the Alembic Config object
config = context.config

if config.config_file_name is not None:
  fileConfig(config.config_file_name)

config.set_main_option("sqlalchemy.url", _db_url)

target_metadata = Base.metadata

def run_migrations_offline() -> None:
  url = config.get_main_option("sqlalchemy.url")
  context.configure(
    url=url,
    target_metadata=target_metadata,
    literal_binds=True,
    dialect_opts={"paramstyle": "named"},
  )

  with context.begin_transaction():
    context.run_migrations()

def run_migrations_online() -> None:
  connectable = engine_from_config(
    config.get_section(config.config_ini_section, {}),
    prefix="sqlalchemy.",
    poolclass=pool.NullPool,
  )

  with connectable.connect() as connection:
    context.configure(
      connection=connection, target_metadata=target_metadata
    )

    with context.begin_transaction():
      context.run_migrations()

if context.is_offline_mode():
  run_migrations_offline()
else:
  run_migrations_online()
