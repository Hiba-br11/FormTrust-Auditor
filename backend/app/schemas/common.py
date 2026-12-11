from pydantic import BaseModel, EmailStr, Field
from typing import Literal


Role = Literal["Admin", "Analyste", "Lecteur"]
Statut = Literal["a_revoir", "doublon", "suspect", "legitime"]


class TokenResponse(BaseModel):
    access_token: str
    token_type: str = "bearer"
    role: str
    email: EmailStr


class LoginRequest(BaseModel):
    email: EmailStr
    mot_de_passe: str = Field(min_length=4)


class UserCreate(BaseModel):
    email: EmailStr
    mot_de_passe: str = Field(min_length=6)
    role: Role = "Lecteur"


class UserOut(BaseModel):
    id: int
    email: EmailStr
    role: Role
    is_active: bool

    class Config:
        from_attributes = True


class SubmissionOut(BaseModel):
    id: int
    score: int = Field(ge=0, le=100)
    raisons: list[str]
    nom: str | None = None
    email: str | None = None
    telephone: str | None = None
    statut: Statut = "a_revoir"


class ImportResponse(BaseModel):
    importees: int
    erreurs: int
    batch_id: str


class ReviewRequest(BaseModel):
    statut: Statut


class ReviewResponse(BaseModel):
    ok: bool
    id: int
    statut: Statut


class StatsWeek(BaseModel):
    semaine: str
    doublons: int
    suspects: int


class StatsResponse(BaseModel):
    total: int
    taux_doublons: float
    taux_suspects: float
    precision20_regles: float | None = None
    precision20_modele: float | None = None
    par_semaine: list[StatsWeek]
