"""
Prototype "AI-Assisted Evidence Risk Monitor".

R = w1*A + w2*S + w3*C + w4*B

  A = access anomaly score      (e.g. access outside normal hours)
  S = document sensitivity      (from sensitive_detect.sensitivity_score)
  C = case confidentiality      (category-based weighting)
  B = unusual user-behaviour    (e.g. many accesses in a short window)

These weights and thresholds are explicitly a demonstration prototype, as
called out in the project brief — tune them with real data before any
production use.
"""
import datetime

WEIGHTS = {"A": 0.2, "S": 0.3, "C": 0.3, "B": 0.2}

CATEGORY_CONFIDENTIALITY = {
    "Evidence": 0.9,
    "Forensic Report": 0.9,
    "Witness Statement": 0.8,
    "Complaint": 0.5,
    "Legal Notice": 0.4,
    "Court Record": 0.6,
    "Uncategorized": 0.5,
}


def access_anomaly_score(timestamp: datetime.datetime) -> float:
    """Flags access outside a normal 8am-8pm working window."""
    hour = timestamp.hour
    return 0.0 if 8 <= hour <= 20 else 0.8


def behaviour_anomaly_score(recent_access_count: int) -> float:
    """More than 5 accesses to the same document in the recent window looks unusual."""
    return min(1.0, recent_access_count / 10.0)


def compute_risk_score(
    sensitivity: float,
    category: str,
    access_time: datetime.datetime = None,
    recent_access_count: int = 0,
) -> float:
    access_time = access_time or datetime.datetime.utcnow()
    a = access_anomaly_score(access_time)
    s = sensitivity
    c = CATEGORY_CONFIDENTIALITY.get(category, 0.5)
    b = behaviour_anomaly_score(recent_access_count)

    r = WEIGHTS["A"] * a + WEIGHTS["S"] * s + WEIGHTS["C"] * c + WEIGHTS["B"] * b
    return round(min(1.0, r), 3)


def risk_level(r: float) -> str:
    if r < 0.4:
        return "Normal Access"
    elif r < 0.7:
        return "Additional Verification Required"
    else:
        return "Block / Supervisor Approval Required"
