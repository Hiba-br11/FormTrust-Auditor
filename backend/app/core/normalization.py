import hashlib
import re
import unicodedata
from email.utils import parseaddr


DISPOSABLE_DOMAINS = {
    "mailinator.com", "yopmail.com", "tempmail.com", "guerrillamail.com",
    "10minutemail.com", "trashmail.com", "fakeinbox.com", "dispostable.com",
    "getnada.com", "maildrop.cc",
}


def normalize_text(value: str | None) -> str:
    if value is None:
        return ""
    if not isinstance(value, str):
        try:
            if value != value:
                return ""
        except Exception:
            pass
        value = str(value)
    value = value.strip().lower()
    if value in {"nan", "none", "null"}:
        return ""
    value = unicodedata.normalize("NFKD", value)
    value = "".join(ch for ch in value if not unicodedata.combining(ch))
    value = re.sub(r"\s+", " ", value)
    return value.strip()


def canonicalize_email(email: str | None) -> str | None:
    if email is None:
        return None
    if not isinstance(email, str):
        # handle pandas/numeric types (e.g. NaN)
        try:
            if email != email:  # NaN
                return None
        except Exception:
            pass
        email = str(email)
    email = email.strip()
    if not email or email.lower() in {"nan", "none", "null"}:
        return None
    addr = parseaddr(email)[1].lower().strip()
    if not addr or "@" not in addr:
        return None
    local, domain = addr.rsplit("@", 1)
    if not local or not domain:
        return None
    if domain in {"gmail.com", "googlemail.com"}:
        local = local.split("+", 1)[0].replace(".", "")
        domain = "gmail.com"
    else:
        local = local.split("+", 1)[0]
    canon = f"{local}@{domain}"
    if not re.match(r"^[^@\s]+@[^@\s]+\.[^@\s]+$", canon):
        return None
    return canon


def is_disposable_email(email: str | None) -> bool:
    canon = canonicalize_email(email)
    if not canon:
        return False
    return canon.rsplit("@", 1)[1] in DISPOSABLE_DOMAINS


def normalize_phone_e164(phone: str | None, default_region: str = "TN") -> str | None:
    if phone is None:
        return None
    if not isinstance(phone, str):
        try:
            if phone != phone:  # NaN
                return None
        except Exception:
            pass
        # ints/floats from CSV (e.g. 21655356787.0)
        if isinstance(phone, float) and phone.is_integer():
            phone = str(int(phone))
        else:
            phone = str(phone)
    raw = phone.strip()
    if not raw or raw.lower() in {"nan", "none", "null"}:
        return None
    # keep leading + then digits
    has_plus = raw.startswith("+")
    digits = re.sub(r"\D", "", raw)
    if not digits:
        return None
    if has_plus:
        candidate = "+" + digits
    else:
        # Tunisia-friendly default: local 8 digits => +216
        if default_region == "TN" and len(digits) == 8:
            candidate = "+216" + digits
        elif digits.startswith("216") and len(digits) == 11:
            candidate = "+" + digits
        elif digits.startswith("00") and len(digits) > 4:
            candidate = "+" + digits[2:]
        else:
            # fallback: treat as international without country code is unsafe
            return None
    # E.164 basic validation: + and 8..15 digits, not starting with 0
    if not re.match(r"^\+[1-9]\d{7,14}$", candidate):
        return None
    return candidate


def salted_hash(value: str | None, salt: str) -> str | None:
    if value is None:
        return None
    norm = value.strip().lower()
    if not norm:
        return None
    return hashlib.sha256((salt + "|" + norm).encode("utf-8")).hexdigest()
