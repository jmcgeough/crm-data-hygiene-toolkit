"""Standardize the fields that cause the most CRM reporting problems."""

import re
from urllib.parse import urlparse

US_STATES = {
    "alabama": "AL", "alaska": "AK", "arizona": "AZ", "arkansas": "AR", "california": "CA",
    "colorado": "CO", "connecticut": "CT", "delaware": "DE", "florida": "FL", "georgia": "GA",
    "hawaii": "HI", "idaho": "ID", "illinois": "IL", "indiana": "IN", "iowa": "IA",
    "kansas": "KS", "kentucky": "KY", "louisiana": "LA", "maine": "ME", "maryland": "MD",
    "massachusetts": "MA", "michigan": "MI", "minnesota": "MN", "mississippi": "MS", "missouri": "MO",
    "montana": "MT", "nebraska": "NE", "nevada": "NV", "new hampshire": "NH", "new jersey": "NJ",
    "new mexico": "NM", "new york": "NY", "north carolina": "NC", "north dakota": "ND", "ohio": "OH",
    "oklahoma": "OK", "oregon": "OR", "pennsylvania": "PA", "rhode island": "RI", "south carolina": "SC",
    "south dakota": "SD", "tennessee": "TN", "texas": "TX", "utah": "UT", "vermont": "VT",
    "virginia": "VA", "washington": "WA", "west virginia": "WV", "wisconsin": "WI", "wyoming": "WY",
    "district of columbia": "DC",
}
STATE_ABBREVIATIONS = {
    "calif": "CA", "cal": "CA", "conn": "CT", "mass": "MA", "tex": "TX", "fla": "FL",
    "ill": "IL", "colo": "CO", "wash": "WA", "penn": "PA", "penna": "PA", "ariz": "AZ",
}
VALID_CODES = set(US_STATES.values())

COMPANY_SUFFIXES = r"\b(incorporated|inc|llc|l\.l\.c|ltd|limited|corp|corporation|co|company|plc|lp|llp)\b\.?"

EMAIL_PATTERN = re.compile(r"^[a-z0-9._%+\-]+@[a-z0-9\-]+(\.[a-z0-9\-]+)*\.[a-z]{2,}$")

EMPTY_VALUES = {"", "n/a", "na", "none", "null", "-", "unknown", "nan"}


def is_blank(value) -> bool:
    return value is None or str(value).strip().lower() in EMPTY_VALUES


def clean_text(value) -> str:
    """Trim and collapse internal whitespace. Blank placeholders become an empty string."""
    if is_blank(value):
        return ""
    return re.sub(r"\s+", " ", str(value)).strip()


def normalize_name(value) -> str:
    text = clean_text(value)
    if not text:
        return ""
    # Only fix casing when it is all upper or all lower, so names like "McDonald" stay intact.
    if text.isupper() or text.islower():
        return text.title()
    return text


def normalize_email(value) -> str:
    return clean_text(value).lower().replace(" ", "")


def is_valid_email(value: str) -> bool:
    return bool(value) and bool(EMAIL_PATTERN.match(value))


def normalize_state(value) -> str:
    """Return a two letter code, or the cleaned original if it cannot be mapped."""
    text = clean_text(value)
    if not text:
        return ""
    key = text.lower().replace(".", "").strip()
    if key.upper() in VALID_CODES:
        return key.upper()
    if key in US_STATES:
        return US_STATES[key]
    if key in STATE_ABBREVIATIONS:
        return STATE_ABBREVIATIONS[key]
    return text


def is_valid_state(value: str) -> bool:
    return value in VALID_CODES


def normalize_phone(value) -> str:
    """Format US numbers as (555) 555-5555. Anything else is left cleaned but unchanged."""
    text = clean_text(value)
    digits = re.sub(r"\D", "", text)
    if len(digits) == 11 and digits.startswith("1"):
        digits = digits[1:]
    if len(digits) == 10:
        return f"({digits[:3]}) {digits[3:6]}-{digits[6:]}"
    return text


def is_valid_phone(value: str) -> bool:
    return bool(re.fullmatch(r"\(\d{3}\) \d{3}-\d{4}", value or ""))


def website_domain(value) -> str:
    """Reduce any website value to a bare lowercase domain, e.g. northwindbio.example."""
    text = clean_text(value).lower()
    if not text:
        return ""
    if "://" not in text:
        text = "http://" + text
    host = urlparse(text).netloc or ""
    host = host.split(":")[0]
    return host[4:] if host.startswith("www.") else host


def normalize_website(value) -> str:
    """Standard form: https, lowercase host, no path or trailing slash."""
    text = clean_text(value).lower()
    if not text:
        return ""
    if "://" not in text:
        text = "https://" + text
    host = urlparse(text).netloc.split(":")[0]
    return f"https://{host}" if host else ""


def normalize_company(value) -> str:
    """Clean display name: fix casing and spacing, keep the legal suffix out."""
    text = clean_text(value)
    if not text:
        return ""
    text = re.sub(COMPANY_SUFFIXES, "", text, flags=re.IGNORECASE)
    text = re.sub(r"[,\s]+$", "", text).strip()
    text = re.sub(r"\s+", " ", text)
    if text.isupper() or text.islower():
        text = text.title()
    return text


def company_match_key(value) -> str:
    """Aggressive key used only for matching: lowercase letters and digits."""
    return re.sub(r"[^a-z0-9]", "", normalize_company(value).lower())


def normalize_lifecycle_stage(value, valid_stages: list[str]) -> str:
    text = clean_text(value)
    lookup = {s.lower(): s for s in valid_stages}
    return lookup.get(text.lower(), text)
