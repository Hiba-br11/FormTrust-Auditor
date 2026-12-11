from datetime import datetime, timedelta, timezone
from collections import Counter

from app.core.normalization import canonicalize_email, is_disposable_email, normalize_phone_e164, normalize_text

RULE_VERSION = "rules-v1"


def _reason_dedupe(reasons: list[str]) -> list[str]:
    out = []
    seen = set()
    for r in reasons:
        r = (r or "").strip()
        if not r or r in seen:
            continue
        seen.add(r)
        out.append(r)
    return out


def score_submission(row: dict, ctx: dict) -> tuple[int, list[str], dict]:
    """Return (score, reasons[3], normalized_fields). ctx holds seen maps and ip windows."""
    reasons: list[str] = []
    score = 0

    email_raw = row.get("email")
    phone_raw = row.get("telephone")
    ip = (row.get("ip") or "").strip() or None
    duree_raw = row.get("duree_saisie_s")
    try:
        duree = float(duree_raw) if duree_raw is not None and str(duree_raw).strip() != "" else None
    except (TypeError, ValueError):
        duree = None

    email_canon = canonicalize_email(email_raw)
    phone_e164 = normalize_phone_e164(phone_raw)
    nom_norm = normalize_text(row.get("nom"))

    # 1. Disposable email: +30
    if is_disposable_email(email_raw):
        score += 30
        reasons.append("Email jetable")

    # 2. Invalid phone: +20
    if not phone_e164:
        score += 20
        reasons.append("Téléphone invalide")

    # 3. Same email already seen: +40
    if email_canon:
        if ctx["seen_emails"].get(email_canon, 0) > 0:
            score += 40
            reasons.append("Même email déjà vu")
        ctx["seen_emails"][email_canon] = ctx["seen_emails"].get(email_canon, 0) + 1

    # 4. More than 5 submissions from same IP in 10 minutes: +30
    if ip:
        ts = row.get("_ts")
        window = ctx["ip_windows"].setdefault(ip, [])
        if ts is not None:
            cutoff = ts - timedelta(minutes=10)
            # prune
            window[:] = [t for t in window if t >= cutoff]
            # count including current (current appended after evaluation?) spec says >5 in 10 min
            # We'll count previous in window; if already 5 seen, this makes >5.
            if len(window) >= 5:
                score += 30
                reasons.append("Plus de 5 envois depuis la même IP en 10 min")
            window.append(ts)
        else:
            # no timestamp: fallback count only
            ctx["ip_counts"][ip] = ctx["ip_counts"].get(ip, 0) + 1
            if ctx["ip_counts"][ip] > 5:
                score += 30
                reasons.append("Plus de 5 envois depuis la même IP")

    # 5. Form filled in less than 3 seconds: +25
    if duree is not None and duree < 3:
        score += 25
        reasons.append("Formulaire rempli en moins de 3 secondes")

    # Clamp and ensure 3 reasons
    score = max(0, min(100, int(score)))
    reasons = _reason_dedupe(reasons)
    # Pad with neutral reasons based on context (kept short, French)
    fillers = [
        "Aucun signal critique détecté",
        "Informations cohérentes",
        "Vérification manuelle conseillée" if score >= 50 else "Risque faible détecté",
    ]
    for f in fillers:
        if len(reasons) >= 3:
            break
        if f not in reasons:
            reasons.append(f)
    reasons = reasons[:3]

    normalized = {
        "nom_norm": nom_norm,
        "email_canon": email_canon,
        "phone_e164": phone_e164,
    }
    return score, reasons, normalized


def parse_row_timestamp(value: str | None) -> datetime | None:
    if not value:
        return None
    s = str(value).strip()
    if not s:
        return None
    # try common formats
    for fmt in ("%Y-%m-%d %H:%M:%S", "%Y-%m-%dT%H:%M:%S", "%d/%m/%Y %H:%M:%S", "%Y-%m-%d %H:%M", "%d/%m/%Y %H:%M", "%Y-%m-%d"):
        try:
            dt = datetime.strptime(s, fmt)
            return dt.replace(tzinfo=timezone.utc)
        except ValueError:
            continue
    try:
        # ISO-ish fallback
        dt = datetime.fromisoformat(s.replace("Z", "+00:00"))
        if dt.tzinfo is None:
            dt = dt.replace(tzinfo=timezone.utc)
        return dt.astimezone(timezone.utc)
    except ValueError:
        return None
