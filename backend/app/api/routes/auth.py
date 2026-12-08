from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session
from sqlalchemy import select

from app.db.session import get_db
from app.core.security import verify_password, create_access_token, get_password_hash
from app.models.entities import User, AuditLog
from app.schemas.common import LoginRequest, TokenResponse, UserCreate, UserOut
from app.api.deps import require_roles

router = APIRouter(prefix="/auth", tags=["auth"])


@router.post("/login", response_model=TokenResponse)
def login(payload: LoginRequest, db: Session = Depends(get_db)):
    user = db.execute(select(User).where(User.email == payload.email)).scalar_one_or_none()
    if not user or not verify_password(payload.mot_de_passe, user.hashed_password):
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Identifiants incorrects")
    token = create_access_token({"sub": user.email, "role": user.role})
    db.add(AuditLog(actor_email=user.email, actor_role=user.role, action="login", entity_type="user", entity_id=str(user.id), details={}))
    db.commit()
    return TokenResponse(access_token=token, role=user.role, email=user.email)


@router.post("/users", response_model=UserOut)
def create_user(payload: UserCreate, db: Session = Depends(get_db), admin=Depends(require_roles("Admin"))):
    existing = db.execute(select(User).where(User.email == payload.email)).scalar_one_or_none()
    if existing:
        raise HTTPException(status_code=400, detail="Utilisateur déjà existant")
    user = User(email=payload.email, hashed_password=get_password_hash(payload.mot_de_passe), role=payload.role)
    db.add(user)
    db.add(AuditLog(actor_email=admin.email, actor_role=admin.role, action="create_user", entity_type="user", entity_id=payload.email, details={"role": payload.role}))
    db.commit()
    db.refresh(user)
    return user
