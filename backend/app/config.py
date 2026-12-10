import os

APP_NAME = "BUDDY API"
APP_ENV = os.getenv("APP_ENV", "development")
DATABASE_URL = os.getenv("DATABASE_URL", "sqlite:///./internship_aggregator.db")
JWT_SECRET = os.getenv("JWT_SECRET", "CHANGE_THIS_SECRET_BEFORE_DEPLOYMENT")
JWT_ALGORITHM = "HS256"
ACCESS_TOKEN_MINUTES = int(os.getenv("ACCESS_TOKEN_MINUTES", "10080"))
INGESTION_API_KEY = os.getenv("INGESTION_API_KEY", "")
CORS_ORIGINS = [x.strip() for x in os.getenv("CORS_ORIGINS", "http://localhost:5173").split(",") if x.strip()]


if APP_ENV == "production" and (JWT_SECRET == "CHANGE_THIS_SECRET_BEFORE_DEPLOYMENT" or len(JWT_SECRET) < 32):
    raise RuntimeError("Production requires a unique JWT_SECRET of at least 32 characters")

GREENHOUSE_BOARDS = [x.strip() for x in os.getenv("BUDDY_GREENHOUSE_BOARDS", "").split(",") if x.strip()]
LEVER_SITES = [x.strip() for x in os.getenv("BUDDY_LEVER_SITES", "").split(",") if x.strip()]
INGESTION_INTERVAL_HOURS = int(os.getenv("INGESTION_INTERVAL_HOURS", "6"))
if INGESTION_INTERVAL_HOURS < 1:
    raise RuntimeError("INGESTION_INTERVAL_HOURS must be at least 1")
