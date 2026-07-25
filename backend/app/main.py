from contextlib import asynccontextmanager
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from app.config import settings
from app.api import auth, buildings, devices, readings, websocket

@asynccontextmanager
async def lifespan(app: FastAPI):
    # Import engine lazily so tests can patch app.db.session before startup
    from app.db.session import engine, Base
    Base.metadata.create_all(bind=engine)
    yield

from slowapi.errors import RateLimitExceeded
from slowapi import _rate_limit_exceeded_handler
from app.core.rate_limit import limiter

app = FastAPI(
    title=settings.PROJECT_NAME,
    version=settings.VERSION,
    docs_url="/docs",
    redoc_url="/redoc",
    lifespan=lifespan
)

app.state.limiter = limiter
app.add_exception_handler(RateLimitExceeded, _rate_limit_exceeded_handler)

# CORS Middleware setup with strict domain validation (No wildcards in production)
app.add_middleware(
  CORSMiddleware,
  allow_origins=settings.BACKEND_CORS_ORIGINS,
  allow_credentials=True,
  allow_methods=["GET", "POST", "PUT", "PATCH", "DELETE", "OPTIONS"],
  allow_headers=["*"],
)

app.include_router(auth.router, prefix=settings.API_V1_STR)
app.include_router(buildings.router, prefix=settings.API_V1_STR)
app.include_router(devices.router, prefix=settings.API_V1_STR)
app.include_router(readings.router, prefix=settings.API_V1_STR)
app.include_router(websocket.router)

@app.get("/")
def root():
  return {
    "message": "Welcome to EnerMind AI (UzEn) Backend API",
    "docs": "/docs",
    "version": settings.VERSION,
    "environment": settings.ENVIRONMENT,
    "status": "Production Ready"
  }
