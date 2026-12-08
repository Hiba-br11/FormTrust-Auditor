from fastapi import APIRouter, Depends, UploadFile, File, HTTPException
from sqlalchemy.orm import Session
from sqlalchemy import select

from app.db.session import get_db
from app.api.deps import require_roles
from app.models.entities import Submission, Review, AuditLog
from app.schemas.common import ImportResponse, SubmissionOut, ReviewRequest, ReviewResponse, StatsResponse
from app.services.import_service import import_submissions, get_top20, get_stats

router = APIRouter(tags=["submissions"])


@router.post("/import", response_model=ImportResponse)
async def import_file(
    fichier: UploadFile = File(...),
    db: Session = Depends(get_db),
    user=Depends(require_roles("Admin", "Analyste")),
):
    content = await fichier.read()
    if not content:
        raise HTTPException(status_code=400, detail="Fichier vide")
    result = import_submissions(db, fichier, content, actor_email=user.email, actor_role=user.role)
    return result


@router.get("/top20", response_model=list[SubmissionOut])
def top20(db: Session = Depends(get_db), user=Depends(require_roles("Admin", "Analyste", "Lecteur"))):
    items = get_top20(db)
    # Return contract fields; include nom/email/telephone masked for UI convenience
    out = []
    for s in items:
        out.append(SubmissionOut(
            id=s.id,
            score=max(0, min(100, int(s.score))),
            raisons=(s.raisons or ["", "", ""])[:3],
            nom=s.nom,
            email=s.email_masked,
            telephone=s.telephone_masked,
            statut=s.statut,
        ))
    return out


@router.post("/revue/{submission_id}", response_model=ReviewResponse)
def revue(
    submission_id: int,
    payload: ReviewRequest,
    db: Session = Depends(get_db),
    user=Depends(require_roles("Admin", "Analyste")),
):
    sub = db.get(Submission, submission_id)
    if not sub:
        raise HTTPException(status_code=404, detail="Saisie introuvable")
    prev = sub.statut
    sub.statut = payload.statut
    db.add(Review(
        submission_id=sub.id,
        reviewer_email=user.email,
        reviewer_role=user.role,
        previous_statut=prev,
        new_statut=payload.statut,
        rule_version=sub.rule_version,
        model_version=sub.model_version,
    ))
    db.add(AuditLog(
        actor_email=user.email, actor_role=user.role, action="review",
        entity_type="submission", entity_id=str(sub.id),
        details={"previous": prev, "new": payload.statut, "rule_version": sub.rule_version, "model_version": sub.model_version}
    ))
    db.commit()
    return ReviewResponse(ok=True, id=sub.id, statut=sub.statut)


@router.get("/stats", response_model=StatsResponse)
def stats(db: Session = Depends(get_db), user=Depends(require_roles("Admin", "Analyste", "Lecteur"))):
    return get_stats(db)


@router.get("/submissions/{submission_id}", response_model=SubmissionOut)
def get_submission(submission_id: int, db: Session = Depends(get_db), user=Depends(require_roles("Admin", "Analyste", "Lecteur"))):
    s = db.get(Submission, submission_id)
    if not s:
        raise HTTPException(status_code=404, detail="Saisie introuvable")
    return SubmissionOut(id=s.id, score=s.score, raisons=(s.raisons or [])[:3], nom=s.nom, email=s.email_masked, telephone=s.telephone_masked, statut=s.statut)


@router.get("/export")
def export_reviews(db: Session = Depends(get_db), user=Depends(require_roles("Admin", "Analyste"))):
    rows = list(db.execute(select(Submission).order_by(Submission.score.desc(), Submission.id.asc())).scalars().all())
    return [
        {"id": s.id, "score": max(0, min(100, int(s.score))), "raisons": (s.raisons or [])[:3], "statut": s.statut, "rule_version": s.rule_version}
        for s in rows
    ]
