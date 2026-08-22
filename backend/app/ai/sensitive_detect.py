"""
Lightweight sensitive-entity detector.

Uses regex patterns for structured PII (emails, phone numbers, IDs) and a
simple capitalisation heuristic for likely person/organisation names. This
avoids pulling in a large NLP model, which keeps setup fast for a hackathon.

Swap-in point for later: spaCy's en_core_web_sm NER pipeline would replace
the `_guess_names()` heuristic with proper PERSON/ORG/GPE entity extraction
without changing the calling code below.
"""
import re

EMAIL_RE = re.compile(r"[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}")
PHONE_RE = re.compile(r"\b(?:\+?\d{1,3}[-.\s]?)?(?:\(?\d{3,4}\)?[-.\s]?)?\d{3}[-.\s]?\d{4}\b")
# Very rough national-ID-like pattern: groups of digits, e.g. 123-45-6789 or 12345678901
ID_RE = re.compile(r"\b\d{3}-\d{2}-\d{4}\b|\b\d{9,12}\b")
CASE_ID_RE = re.compile(r"\b(?:CASE|FIR|REF)[-#]?\s?\d{2,10}\b", re.IGNORECASE)
# Two or more consecutive capitalised words -> likely a person/org name
NAME_RE = re.compile(r"\b([A-Z][a-z]+(?:\s+[A-Z][a-z]+){1,2})\b")

COMMON_FALSE_POSITIVES = {"The Court", "The State", "United States", "Legal Notice"}


def detect_sensitive_entities(text: str) -> dict:
    if not text:
        return {"emails": [], "phone_numbers": [], "ids": [], "case_ids": [], "possible_names": []}

    emails = sorted(set(EMAIL_RE.findall(text)))
    phones = sorted(set(PHONE_RE.findall(text)))
    ids_ = sorted(set(ID_RE.findall(text)))
    case_ids = sorted(set(CASE_ID_RE.findall(text)))
    names = sorted({n for n in NAME_RE.findall(text) if n not in COMMON_FALSE_POSITIVES})

    return {
        "emails": emails,
        "phone_numbers": phones,
        "ids": ids_,
        "case_ids": case_ids,
        "possible_names": names,
    }


def sensitivity_score(entities: dict) -> float:
    """
    Simple 0-1 sensitivity score based on how much PII was found.
    Used as one input (S) into the overall risk-score formula.
    """
    total = sum(len(v) for v in entities.values())
    if total == 0:
        return 0.0
    return min(1.0, total / 10.0)
