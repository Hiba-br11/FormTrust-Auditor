"""Production feature extraction shared with the LightGBM training contract."""
from collections import Counter
import math
import re
from typing import Any

from app.core.normalization import canonicalize_email, normalize_phone_e164, normalize_text

FEATURE_NAMES = [
    "email_domain_count", "postcode_match_ratio", "duplicate_count_email",
    "duplicate_count_total", "email_valid_format", "email_junk",
    "phone_valid_format", "postcode_valid", "entropy_nom", "entropy_email",
    "entropy_message", "repeated_chars_nom", "repeated_chars_email",
    "repeated_chars_message", "fill_time_fast", "fill_time_very_fast",
    "first_name_length",
]


def _entropy(value: Any) -> float:
    text = normalize_text(value)
    if not text:
        return 0.0
    counts = Counter(text)
    total = len(text)
    return -sum((n / total) * math.log2(n / total) for n in counts.values())


def _repeated_ratio(value: Any) -> float:
    text = normalize_text(value)
    if not text:
        return 0.0
    return sum(text.count(char) > 1 for char in text) / len(text)


def _postcode(address: Any) -> int | None:
    match = re.search(r"\b\d{5}\b", str(address or ""))
    return int(match.group()) if match else None


def _email_valid(email: Any) -> bool:
    return bool(re.match(r"^[^@\s]+@[^@\s]+\.[^@\s]{2,}$", str(email or "").strip()))


def extract_features(row: dict[str, Any], context: dict[str, Any] | None = None) -> dict[str, float]:
    """Extract exactly the feature vector used by ``models/feature_list.json``.

    ``context`` may contain the complete imported batch and existing database
    counts. Missing context is handled conservatively for single-row scoring.
    """
    context = context or {}
    email = canonicalize_email(row.get("email")) or ""
    phone = normalize_phone_e164(row.get("telephone")) or ""
    name = normalize_text(row.get("nom"))
    message = normalize_text(row.get("message"))
    address = normalize_text(row.get("adresse"))
    postcode = _postcode(address)
    duration = _number(row.get("duree_saisie_s"))
    email_domain = email.rsplit("@", 1)[1] if "@" in email else ""

    email_counts = context.get("email_counts", {})
    postcode_counts = context.get("postcode_counts", {})
    email_domain_counts = context.get("email_domain_counts", {})
    email_count = int(email_counts.get(email, 1 if email else 0))
    postcode_count = int(postcode_counts.get(postcode, 1 if postcode else 0))
    domain_count = int(email_domain_counts.get(email_domain, 1 if email_domain else 0))
    duplicate_count = max(0, email_count - 1) + max(0, postcode_count - 1)

    return {
        "email_domain_count": float(domain_count),
        "postcode_match_ratio": float(postcode_count / max(1, context.get("total_rows", 1))) if postcode else 0.0,
        "duplicate_count_email": float(max(0, email_count - 1)),
        "duplicate_count_total": float(duplicate_count),
        "email_valid_format": float(_email_valid(email)),
        "email_junk": float(bool(email and email.rsplit("@", 1)[-1] in {
            "mailinator.com", "yopmail.com", "tempmail.com", "guerrillamail.com",
            "10minutemail.com", "trashmail.com", "fakeinbox.com", "dispostable.com",
            "getnada.com", "maildrop.cc",
        })),
        "phone_valid_format": float(bool(phone)),
        "postcode_valid": float(bool(postcode and postcode >= 10000)),
        "entropy_nom": _entropy(name), "entropy_email": _entropy(email),
        "entropy_message": _entropy(message),
        "repeated_chars_nom": _repeated_ratio(name),
        "repeated_chars_email": _repeated_ratio(email),
        "repeated_chars_message": _repeated_ratio(message),
        "fill_time_fast": float(duration is not None and duration < 3),
        "fill_time_very_fast": float(duration is not None and duration < 5),
        "first_name_length": float(len(name.split()[0]) if name.split() else 0),
    }


def _number(value: Any) -> float | None:
    try:
        return float(value) if value is not None and str(value).strip() else None
    except (TypeError, ValueError):
        return None
