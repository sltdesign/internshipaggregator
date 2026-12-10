from contextlib import asynccontextmanager
from datetime import datetime, timedelta, timezone
from typing import Optional

from apscheduler.schedulers.asyncio import AsyncIOScheduler
from fastapi import Depends, FastAPI, Header, HTTPException, Query
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles
from pathlib import Path
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from sqlalchemy import or_, select, text
from sqlalchemy.orm import Session

from app.config import APP_NAME, ASHBY_BOARDS, CORS_ORIGINS, GREENHOUSE_BOARDS, INGESTION_API_KEY, INGESTION_INTERVAL_HOURS, LEVER_SITES
from app.database import Base, SessionLocal, engine, get_db
from app.ingestion import fetch_ashby, fetch_greenhouse, fetch_lever
from app.models import Internship, SavedInternship, SourceFetchLog, User
from app.schemas import InternshipCreate, InternshipResponse, LoginRequest, RegisterRequest, TokenResponse, UserProfileUpdate, UserResponse
from app.security import create_access_token, decode_access_token, hash_password, verify_password

Base.metadata.create_all(bind=engine)

scheduler = AsyncIOScheduler(timezone="UTC")


@asynccontextmanager
async def lifespan(_app: FastAPI):
    if GREENHOUSE_BOARDS or LEVER_SITES or ASHBY_BOARDS:
        scheduler.add_job(
            scheduled_ingestion,
            "interval",
            hours=INGESTION_INTERVAL_HOURS,
            id="buddy-source-sync",
            replace_existing=True,
            coalesce=True,
            max_instances=1,
            next_run_time=datetime.now(timezone.utc) + timedelta(seconds=60),
        )
        scheduler.start()
    yield
    if scheduler.running:
        scheduler.shutdown(wait=False)


app = FastAPI(
    title=APP_NAME,
    description="India-first internship discovery and aggregation platform.",
    version="0.3.0",
    lifespan=lifespan,
)
app.add_middleware(
    CORSMiddleware,
    allow_origins=CORS_ORIGINS,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)
bearer = HTTPBearer(auto_error=False)


def serialize_user(user: User) -> dict:
    return {
        "id": user.id, "email": user.email, "full_name": user.full_name,
        "college_name": user.college_name, "degree": user.degree,
        "graduation_year": user.graduation_year, "location": user.location,
        "skills": [s for s in (user.skills or "").split(",") if s],
    }


def current_user(credentials: Optional[HTTPAuthorizationCredentials] = Depends(bearer), db: Session = Depends(get_db)) -> User:
    if not credentials:
        raise HTTPException(status_code=401, detail="Authentication required")
    user_id = decode_access_token(credentials.credentials)
    user = db.get(User, user_id) if user_id else None
    if not user or not user.is_active:
        raise HTTPException(status_code=401, detail="Invalid or expired token")
    return user


def check_ingestion_key(key: str | None):
    if not INGESTION_API_KEY:
        raise HTTPException(status_code=503, detail="Configure INGESTION_API_KEY to enable ingestion")
    if key != INGESTION_API_KEY:
        raise HTTPException(status_code=401, detail="Invalid ingestion key")


STATIC_DIR = Path(__file__).resolve().parent / "static"


@app.get("/", tags=["system"])
def root():
    index_file = STATIC_DIR / "index.html"
    if index_file.is_file():
        return FileResponse(index_file)
    return {"name": APP_NAME, "status": "running", "docs": "/docs"}


@app.get("/health", tags=["system"])
def health(db: Session = Depends(get_db)):
    db.execute(text("SELECT 1"))
    return {"status": "ok", "database": "connected"}


@app.post("/auth/register", response_model=TokenResponse, status_code=201, tags=["auth"])
def register(payload: RegisterRequest, db: Session = Depends(get_db)):
    email = payload.email.lower()
    if db.scalar(select(User).where(User.email == email)):
        raise HTTPException(status_code=409, detail="An account with this email already exists")
    user = User(email=email, password_hash=hash_password(payload.password), full_name=payload.full_name)
    db.add(user)
    db.commit()
    db.refresh(user)
    return {"access_token": create_access_token(user.id), "user": serialize_user(user)}


@app.post("/auth/login", response_model=TokenResponse, tags=["auth"])
def login(payload: LoginRequest, db: Session = Depends(get_db)):
    user = db.scalar(select(User).where(User.email == payload.email.lower()))
    if not user or not verify_password(payload.password, user.password_hash):
        raise HTTPException(status_code=401, detail="Incorrect email or password")
    if not user.is_active:
        raise HTTPException(status_code=403, detail="Account is disabled")
    return {"access_token": create_access_token(user.id), "user": serialize_user(user)}


@app.get("/users/me", response_model=UserResponse, tags=["users"])
def get_profile(user: User = Depends(current_user)):
    return serialize_user(user)


@app.patch("/users/me", response_model=UserResponse, tags=["users"])
def update_profile(payload: UserProfileUpdate, user: User = Depends(current_user), db: Session = Depends(get_db)):
    data = payload.model_dump(exclude_unset=True)
    if "skills" in data and data["skills"] is not None:
        data["skills"] = ",".join(sorted({s.strip() for s in (data["skills"] or []) if s.strip()}))
    for key, value in data.items():
        setattr(user, key, value)
    db.commit()
    db.refresh(user)
    return serialize_user(user)


@app.get("/internships", response_model=list[InternshipResponse], tags=["internships"])
def list_internships(
    q: str | None = Query(default=None, max_length=120),
    location: str | None = None,
    work_mode: str | None = None,
    company: str | None = None,
    min_stipend: float | None = Query(default=None, ge=0),
    page: int = Query(default=1, ge=1),
    page_size: int = Query(default=20, ge=1, le=100),
    db: Session = Depends(get_db),
):
    query = select(Internship).where(Internship.is_active.is_(True))
    if q:
        term = f"%{q.strip()}%"
        query = query.where(or_(Internship.title.ilike(term), Internship.company_name.ilike(term), Internship.description.ilike(term)))
    if location:
        query = query.where(Internship.location.ilike(f"%{location}%"))
    if work_mode:
        query = query.where(Internship.work_mode == work_mode.lower())
    if company:
        query = query.where(Internship.company_name.ilike(f"%{company}%"))
    if min_stipend is not None:
        query = query.where(or_(Internship.stipend_max >= min_stipend, Internship.stipend_min >= min_stipend))
    query = query.order_by(Internship.created_at.desc()).offset((page - 1) * page_size).limit(page_size)
    return list(db.scalars(query).all())


@app.get("/internships/{internship_id}", response_model=InternshipResponse, tags=["internships"])
def get_internship(internship_id: str, db: Session = Depends(get_db)):
    item = db.get(Internship, internship_id)
    if not item or not item.is_active:
        raise HTTPException(status_code=404, detail="Internship not found")
    return item


@app.post("/internships", response_model=InternshipResponse, status_code=201, tags=["internships"])
def create_internship(payload: InternshipCreate, key: str | None = Header(default=None, alias="X-Ingestion-Key"), db: Session = Depends(get_db)):
    check_ingestion_key(key)
    if payload.stipend_min is not None and payload.stipend_max is not None and payload.stipend_min > payload.stipend_max:
        raise HTTPException(status_code=422, detail="Minimum stipend cannot exceed maximum stipend")
    item = Internship(**payload.model_dump(mode="json"))
    db.add(item)
    db.commit()
    db.refresh(item)
    return item


@app.post("/internships/{internship_id}/save", tags=["saved internships"])
def toggle_saved(internship_id: str, user: User = Depends(current_user), db: Session = Depends(get_db)):
    item = db.get(Internship, internship_id)
    if not item or not item.is_active:
        raise HTTPException(status_code=404, detail="Internship not found")
    existing = db.scalar(select(SavedInternship).where(SavedInternship.user_id == user.id, SavedInternship.internship_id == internship_id))
    if existing:
        db.delete(existing)
        db.commit()
        return {"saved": False}
    db.add(SavedInternship(user_id=user.id, internship_id=internship_id))
    db.commit()
    return {"saved": True}


@app.get("/users/me/saved", response_model=list[InternshipResponse], tags=["saved internships"])
def get_saved(user: User = Depends(current_user), db: Session = Depends(get_db)):
    query = select(Internship).join(SavedInternship, SavedInternship.internship_id == Internship.id).where(
        SavedInternship.user_id == user.id, Internship.is_active.is_(True)
    ).order_by(SavedInternship.created_at.desc())
    return list(db.scalars(query).all())


async def run_ingestion(source_name: str, records: list[dict], db: Session):
    log = SourceFetchLog(source_name=source_name, status="running")
    db.add(log)
    db.commit()
    created = 0
    expired = 0
    try:
        seen_ids = {str(record["external_id"]) for record in records if record.get("external_id") is not None}
        for record in records:
            external_id = str(record.get("external_id")) if record.get("external_id") is not None else None
            existing = db.scalar(select(Internship).where(
                Internship.source_name == source_name,
                Internship.external_id == external_id,
            )) if external_id else None
            if existing:
                for field in ("company_name", "title", "description", "location", "work_mode", "application_url", "source_url", "posted_at"):
                    if field in record:
                        setattr(existing, field, record[field])
                existing.is_active = True
                existing.updated_at = datetime.now(timezone.utc)
            else:
                db.add(Internship(**record))
                created += 1

        # ATS responses are treated as full snapshots. Listings absent from a
        # successful snapshot are deactivated instead of being shown forever.
        source_items = db.scalars(select(Internship).where(Internship.source_name == source_name)).all()
        for item in source_items:
            if item.external_id and str(item.external_id) not in seen_ids and item.is_active:
                item.is_active = False
                item.updated_at = datetime.now(timezone.utc)
                expired += 1

        log.status = "success"
        log.records_found = len(records)
        log.records_created = created
        log.finished_at = datetime.now(timezone.utc)
        db.commit()
        return {"source": source_name, "found": len(records), "created": created, "deactivated": expired}
    except Exception as exc:
        db.rollback()
        log.status = "failed"
        log.error_message = str(exc)[:1000]
        log.finished_at = datetime.now(timezone.utc)
        db.add(log)
        db.commit()
        raise HTTPException(status_code=502, detail="Could not save imported listings") from exc



async def scheduled_ingestion():
    """Poll only explicitly configured ATS boards/sites."""
    with SessionLocal() as db:
        for board in GREENHOUSE_BOARDS:
            source_name = f"Greenhouse:{board}"
            try:
                records = await fetch_greenhouse(board)
            except Exception as exc:
                db.add(SourceFetchLog(
                    source_name=source_name,
                    status="failed",
                    error_message=str(exc)[:1000],
                    finished_at=datetime.now(timezone.utc),
                ))
                db.commit()
                continue
            try:
                await run_ingestion(source_name, records, db)
            except HTTPException:
                continue

        for site in LEVER_SITES:
            source_name = f"Lever:{site}"
            try:
                records = await fetch_lever(site)
            except Exception as exc:
                db.add(SourceFetchLog(
                    source_name=source_name,
                    status="failed",
                    error_message=str(exc)[:1000],
                    finished_at=datetime.now(timezone.utc),
                ))
                db.commit()
                continue
            try:
                await run_ingestion(source_name, records, db)
            except HTTPException:
                continue



        for board in ASHBY_BOARDS:
            source_name = f"Ashby:{board}"
            try:
                records = await fetch_ashby(board)
            except Exception as exc:
                db.add(SourceFetchLog(
                    source_name=source_name,
                    status="failed",
                    error_message=str(exc)[:1000],
                    finished_at=datetime.now(timezone.utc),
                ))
                db.commit()
                continue
            try:
                await run_ingestion(source_name, records, db)
            except HTTPException:
                continue

@app.post("/admin/ingest/greenhouse/{board_token}", tags=["ingestion"])
async def ingest_greenhouse(board_token: str, key: str | None = Header(default=None, alias="X-Ingestion-Key"), db: Session = Depends(get_db)):
    check_ingestion_key(key)
    try:
        records = await fetch_greenhouse(board_token)
    except Exception as exc:
        raise HTTPException(status_code=502, detail="Greenhouse source request failed") from exc
    return await run_ingestion(f"Greenhouse:{board_token}", records, db)


@app.post("/admin/ingest/lever/{site}", tags=["ingestion"])
async def ingest_lever(site: str, key: str | None = Header(default=None, alias="X-Ingestion-Key"), db: Session = Depends(get_db)):
    check_ingestion_key(key)
    try:
        records = await fetch_lever(site)
    except Exception as exc:
        raise HTTPException(status_code=502, detail="Lever source request failed") from exc
    return await run_ingestion(f"Lever:{site}", records, db)



@app.post("/admin/ingest/ashby/{board_name}", tags=["ingestion"])
async def ingest_ashby(board_name: str, key: str | None = Header(default=None, alias="X-Ingestion-Key"), db: Session = Depends(get_db)):
    check_ingestion_key(key)
    try:
        records = await fetch_ashby(board_name)
    except Exception as exc:
        raise HTTPException(status_code=502, detail="Ashby source request failed") from exc
    return await run_ingestion(f"Ashby:{board_name}", records, db)


@app.get("/admin/ingestion-logs", tags=["ingestion"])
def ingestion_logs(key: str | None = Header(default=None, alias="X-Ingestion-Key"), db: Session = Depends(get_db)):
    check_ingestion_key(key)
    logs = db.scalars(select(SourceFetchLog).order_by(SourceFetchLog.started_at.desc()).limit(100)).all()
    return [{
        "source_name": x.source_name, "status": x.status, "records_found": x.records_found,
        "records_created": x.records_created, "error_message": x.error_message,
        "started_at": x.started_at, "finished_at": x.finished_at,
    } for x in logs]


# In the production image, serve React from the same origin as the API.
# API routes registered above take precedence over this mount.
if STATIC_DIR.is_dir():
    app.mount("/", StaticFiles(directory=STATIC_DIR, html=True), name="buddy-web")
