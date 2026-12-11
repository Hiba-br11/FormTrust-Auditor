from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from sqlalchemy import select, text
from sqlalchemy.orm import Session

from app.core.config import settings
from app.core.security import get_password_hash
from app.db.session import Base, engine, SessionLocal
from app.models.entities import User
from app.api.routes.auth import router as auth_router
from app.api.routes.submissions import router as submissions_router
from app.services.model_service import model_service

app = FastAPI(
    title=settings.app_name,
    version="1.0.0",
    description="API de détection de doublons et soumissions suspectes (règles + revue humaine).",
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=False,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(auth_router)
app.include_router(submissions_router)


@app.on_event("startup")
def on_startup():
    # ensure extension (may fail if not superuser; init.sql handles in docker)
    try:
        with engine.connect() as conn:
            conn.execute(text("CREATE EXTENSION IF NOT EXISTS pg_trgm"))
            conn.commit()
    except Exception:
        pass
    Base.metadata.create_all(bind=engine)
    db: Session = SessionLocal()
    try:
        admin = db.execute(select(User).where(User.email == settings.admin_email)).scalar_one_or_none()
        if not admin:
            db.add(User(email=settings.admin_email, hashed_password=get_password_hash(settings.admin_password), role="Admin"))
            db.commit()
    finally:
        db.close()


@app.get("/health")
def health():
    # DB check
    try:
        with engine.connect() as conn:
            conn.execute(text("SELECT 1"))
        db_ok = True
    except Exception:
        db_ok = False
    return {"status": "ok" if db_ok and model_service.available else "degraded", "db": db_ok, "model": model_service.available, "model_version": model_service.version}


# Backward-compatible alias for front mock contract
from app.schemas.common import LoginRequest, TokenResponse  # noqa: E402
from app.api.routes.auth import login as _login  # noqa: E402
from fastapi import Depends  # noqa: E402
from app.db.session import get_db as _get_db  # noqa: E402


@app.post("/login")
def login_alias(payload: LoginRequest, db: Session = Depends(_get_db)):
    res = _login(payload, db)
    # front expects {token: ...}
    return {"token": res.access_token, "access_token": res.access_token, "token_type": "bearer", "role": res.role, "email": res.email}
