import csv
import io
import json
import uuid
from datetime import datetime, timezone
from typing import Any

import pandas as pd
from fastapi import UploadFile
from sqlalchemy import select, func, desc
from sqlalchemy.orm import Session

from app.core.config import settings
from app.core.normalization import canonicalize_email, normalize_phone_e164, normalize_text, salted_hash
from app.models.entities import Submission, AuditLog
from app.services.rules import RULE_VERSION, parse_row_timestamp
from app.services.scoring_service import score_row

REQUIRED_COLUMNS = {"id", "nom", "email", "telephone", "adresse", "date", "ip", "user_agent", "duree_saisie_s", "message"}
# allow common aliases
ALIASES = {
    "mail": "email", "e-mail": "email", "courriel": "email",
    "phone": "telephone", "tel": "telephone", "téléphone": "telephone",
    "name": "nom",
    "address": "adresse",
    "timestamp": "date", "created_at": "date",
    "duration": "duree_saisie_s", "duree": "duree_saisie_s", "duree_saisie": "duree_saisie_s",
    "ua": "user_agent", "useragent": "user_agent",
}


def _mask_email(email: str | None) -> str | None:
    canon = canonicalize_email(email)
    if not canon:
        return None
    local, domain = canon.split("@", 1)
    if len(local) <= 2:
        masked_local = local[0] + "*" if local else "*"
    else:
        masked_local = local[0] + "***" + local[-1]
    return f"{masked_local}@{domain}"


def _mask_phone(phone: str | None) -> str | None:
    e164 = normalize_phone_e164(phone)
    if not e164:
        return None
    return e164[:4] + "****" + e164[-2:] if len(e164) > 8 else "****"


def _normalize_columns(cols: list[str]) -> dict[str, str]:
    mapping = {}
    for c in cols:
        c_clean = str(c).strip().lower()
        mapped = ALIASES.get(c_clean, c_clean)
        mapping[c] = mapped
    return mapping


def _read_upload(file: UploadFile, content: bytes) -> tuple[list[dict[str, Any]], list[str]]:
    name = (file.filename or "").lower()
    errors: list[str] = []
    rows: list[dict[str, Any]] = []
    try:
        if name.endswith(".xlsx") or name.endswith(".xls"):
            df = pd.read_excel(io.BytesIO(content))
        elif name.endswith(".json"):
            payload = json.loads(content.decode("utf-8"))
            if isinstance(payload, dict) and "items" in payload:
                payload = payload["items"]
            df = pd.DataFrame(payload)
        else:
            # CSV default (also handles webhook payloads saved as csv)
            try:
                df = pd.read_csv(io.BytesIO(content))
            except Exception:
                df = pd.read_csv(io.BytesIO(content), sep=";")
        df = df.fillna("")
        # normalize columns
        mapping = _normalize_columns(list(df.columns))
        df = df.rename(columns=mapping)
        # ensure required columns exist
        missing = REQUIRED_COLUMNS - set(df.columns)
        if missing:
            # don't fail hard: create missing columns as empty to be permissive; but report
            for m in missing:
                df[m] = ""
            errors.append(f"Colonnes manquantes complétées: {sorted(missing)}")
        # keep extra columns ignored
        rows = df.to_dict(orient="records")
    except Exception as e:
        errors.append(f"Lecture fichier impossible: {type(e).__name__}")
    return rows, errors


def import_submissions(db: Session, file: UploadFile, content: bytes, actor_email: str | None, actor_role: str | None) -> dict:
    rows, errors = _read_upload(file, content)
    batch_id = datetime.now(timezone.utc).strftime("%Y%m%d%H%M%S") + "-" + uuid.uuid4().hex[:8]
    imported = 0

    # load seen emails from DB for duplicate detection across batches (same email already seen)
    existing_emails = set(
        e for (e,) in db.execute(select(Submission.email_canon).where(Submission.email_canon.is_not(None))).all()
    )
    ctx = {"seen_emails": {e: 1 for e in existing_emails}, "ip_windows": {}, "ip_counts": {}}
    feature_context = {"total_rows": len(rows), "email_counts": {}, "postcode_counts": {}, "email_domain_counts": {}}
    for candidate in rows:
        email = canonicalize_email(candidate.get("email")) or ""
        postcode = str(candidate.get("adresse") or "")
        domain = email.rsplit("@", 1)[-1] if "@" in email else ""
        feature_context["email_counts"][email] = feature_context["email_counts"].get(email, 0) + 1 if email else 0
        feature_context["email_domain_counts"][domain] = feature_context["email_domain_counts"].get(domain, 0) + 1 if domain else 0
        feature_context["postcode_counts"][postcode] = feature_context["postcode_counts"].get(postcode, 0) + 1 if postcode else 0

    # sort by date then id for deterministic IP windowing
    def sort_key(r):
        ts = parse_row_timestamp(r.get("date"))
        rid = r.get("id")
        try:
            ridn = int(rid)
        except Exception:
            ridn = 10**12
        return (ts or datetime.max.replace(tzinfo=timezone.utc), ridn)
    rows_sorted = sorted(rows, key=sort_key)

    for row in rows_sorted:
        try:
            raw_id = row.get("id")
            try:
                sub_id = int(raw_id)
            except Exception:
                # skip row without valid id
                errors.append("Ligne ignorée: id invalide")
                continue

            # upsert by id
            existing = db.get(Submission, sub_id)
            ts = parse_row_timestamp(row.get("date"))
            row["_ts"] = ts
            scored = score_row(row, ctx, feature_context)
            score, reasons, norm = scored["score"], scored["reasons"], scored["normalized"]

            email_raw = _clean_str(row.get("email"))
            phone_raw = _clean_str(row.get("telephone"))
            email_canon = norm["email_canon"]
            phone_e164 = norm["phone_e164"]

            payload = dict(
                id=sub_id,
                batch_id=batch_id,
                nom=_clean_str(row.get("nom")),
                email_hash=salted_hash(email_canon, settings.pii_hash_salt) if email_canon else salted_hash(email_raw, settings.pii_hash_salt),
                telephone_hash=salted_hash(phone_e164, settings.pii_hash_salt) if phone_e164 else salted_hash(phone_raw, settings.pii_hash_salt),
                email_masked=_mask_email(email_raw),
                telephone_masked=_mask_phone(phone_raw),
                adresse=_clean_str(row.get("adresse")),
                date=_clean_str(row.get("date")),
                ip=_clean_str(row.get("ip")),
                user_agent=_clean_str(row.get("user_agent")),
                duree_saisie_s=_safe_float(row.get("duree_saisie_s")),
                message=_clean_str(row.get("message")),
                nom_norm=norm["nom_norm"],
                email_canon=email_canon,
                phone_e164=phone_e164,
                score=score,
                rule_score=scored["rule_score"],
                model_score=scored["model_score"],
                score_source=scored["score_source"],
                raisons=reasons,
                statut=existing.statut if existing else "a_revoir",
                rule_version=RULE_VERSION,
                model_version=scored["model_version"],
            )

            if existing:
                for k, v in payload.items():
                    setattr(existing, k, v)
            else:
                db.add(Submission(**payload))
            imported += 1
        except Exception:
            errors.append("Ligne ignorée: erreur interne")
            continue

    db.add(AuditLog(
        actor_email=actor_email, actor_role=actor_role, action="import",
        entity_type="batch", entity_id=batch_id,
        details={"importees": imported, "erreurs": len(errors), "filename": file.filename}
    ))
    db.commit()
    return {"importees": imported, "erreurs": len(errors), "batch_id": batch_id}



def _clean_str(v):
    if v is None:
        return None
    try:
        if isinstance(v, float) and v != v:
            return None
    except Exception:
        pass
    if isinstance(v, float) and v.is_integer():
        v = str(int(v))
    s = str(v).strip()
    if not s or s.lower() in {"nan", "none", "null"}:
        return None
    return s
def _safe_float(v):
    try:
        if v is None or str(v).strip() == "":
            return None
        return float(v)
    except Exception:
        return None


def get_top20(db: Session) -> list[Submission]:
    return list(db.execute(select(Submission).order_by(desc(Submission.score), Submission.id.asc()).limit(20)).scalars().all())


def get_stats(db: Session) -> dict:
    total = db.execute(select(func.count()).select_from(Submission)).scalar_one()
    doublons = db.execute(select(func.count()).select_from(Submission).where(Submission.statut == "doublon")).scalar_one()
    suspects = db.execute(select(func.count()).select_from(Submission).where(Submission.statut == "suspect")).scalar_one()
    taux_doublons = round((doublons / total) * 100, 2) if total else 0.0
    taux_suspects = round((suspects / total) * 100, 2) if total else 0.0

    # simple weekly buckets by created_at ISO week label
    rows = list(db.execute(select(Submission.created_at, Submission.statut)).all())
    buckets: dict[str, dict[str, int]] = {}
    for created_at, statut in rows:
        if created_at is None:
            continue
        iso = created_at.isocalendar()
        label = f"{iso.year}-W{iso.week:02d}"
        b = buckets.setdefault(label, {"semaine": label, "doublons": 0, "suspects": 0})
        if statut == "doublon":
            b["doublons"] += 1
        if statut == "suspect":
            b["suspects"] += 1
    par_semaine = sorted(buckets.values(), key=lambda x: x["semaine"])[-8:]

    return {
        "total": total,
        "taux_doublons": taux_doublons,
        "taux_suspects": taux_suspects,
        "precision20_regles": None,
        "precision20_modele": None,
        "par_semaine": par_semaine,
    }
