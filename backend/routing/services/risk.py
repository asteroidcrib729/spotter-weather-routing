from __future__ import annotations

from dataclasses import dataclass

from .constants import (
    LOAD_NO_TRAVEL_WEIGHT_GT,
    LOAD_NO_TRAVEL_WIND_MIN,
    LOAD_SEVERE_WEIGHT_GT,
    LOAD_SEVERE_WIND_MIN,
    RISK_LABELS,
    RISK_LEVELS,
    RISK_SCORES,
    WIND_UNIVERSAL_NO_TRAVEL_MIN,
)


def classify_wind(wind_mph: float) -> str:
    """Classify 10m wind speed (mph) using continuous gap-free intervals.

    Mapping against assignment table:
    - <25       -> Low
    - 25–<35    -> Moderate  (covers 25–34 incl. fractional readings like 34.6)
    - 35–<45    -> High      (covers 35–44 incl. fractional readings like 44.8)
    - 45–<55    -> Severe    (covers 45–54 incl. fractional readings like 54.4)
    - >=55      -> No Travel
    """
    w = max(0.0, float(wind_mph))
    if w >= WIND_UNIVERSAL_NO_TRAVEL_MIN:
        return "no_travel"
    if w >= 45.0:
        return "severe"
    if w >= 35.0:
        return "high"
    if w >= 25.0:
        return "moderate"
    return "low"


def classify_rain(rain_in_hr: float) -> str:
    """Classify rain rate (in/hr): <0.10 Low, 0.10–<0.25 Mod, 0.25–<0.50 High, 0.50–1.00 Sev, >1.00 No Travel."""
    r = max(0.0, float(rain_in_hr))
    if r > 1.00:
        return "no_travel"
    if r >= 0.50:
        return "severe"
    if r >= 0.25:
        return "high"
    if r >= 0.10:
        return "moderate"
    return "low"


def classify_snow(snow_in_hr: float) -> str:
    """Classify snow rate (in/hr): <0.5 Low, 0.5–<1.0 Mod, 1.0–<2.0 High, 2.0–3.0 Sev, >3.0 No Travel."""
    s = max(0.0, float(snow_in_hr))
    if s > 3.0:
        return "no_travel"
    if s >= 2.0:
        return "severe"
    if s >= 1.0:
        return "high"
    if s >= 0.5:
        return "moderate"
    return "low"


def max_risk_level(*levels: str) -> str:
    """Return the highest severity risk level among inputs."""
    return max(levels, key=lambda lvl: RISK_SCORES[lvl])


@dataclass(frozen=True)
class CheckpointRiskEvaluation:
    wind_level: str
    rain_level: str
    snow_level: str
    base_level: str
    level: str
    label: str
    score: int
    load_escalated: bool
    load_rule_applied: str | None
    primary_hazard: str


def evaluate_checkpoint_risk(
    wind_mph: float,
    rain_in_hr: float,
    snow_in_hr: float,
    load_weight_lb: float,
) -> CheckpointRiskEvaluation:
    """Apply weather threshold table and truck load-weight escalation rules."""
    wind_level = classify_wind(wind_mph)
    rain_level = classify_rain(rain_in_hr)
    snow_level = classify_snow(snow_in_hr)

    base_level = max_risk_level(wind_level, rain_level, snow_level)
    adjusted_level = base_level
    load_rule_applied: str | None = None

    # Load escalation rules (wind-based, never downgrade existing higher hazard)
    if wind_mph >= WIND_UNIVERSAL_NO_TRAVEL_MIN:
        adjusted_level = max_risk_level(adjusted_level, "no_travel")
        load_rule_applied = f"Wind ≥55 mph ({wind_mph:.1f} mph) → No Travel for any load"
    elif (
        LOAD_NO_TRAVEL_WIND_MIN <= wind_mph < WIND_UNIVERSAL_NO_TRAVEL_MIN
        and load_weight_lb > LOAD_NO_TRAVEL_WEIGHT_GT
    ):
        if RISK_SCORES["no_travel"] > RISK_SCORES[adjusted_level]:
            adjusted_level = "no_travel"
        load_rule_applied = (
            f"Wind 45–54 mph ({wind_mph:.1f} mph) + load >30,000 lb "
            f"({load_weight_lb:,.0f} lb) → No Travel"
        )
    elif (
        LOAD_SEVERE_WIND_MIN <= wind_mph < LOAD_NO_TRAVEL_WIND_MIN
        and load_weight_lb > LOAD_SEVERE_WEIGHT_GT
    ):
        if RISK_SCORES["severe"] > RISK_SCORES[adjusted_level]:
            adjusted_level = "severe"
        load_rule_applied = (
            f"Wind 35–44 mph ({wind_mph:.1f} mph) + load >40,000 lb "
            f"({load_weight_lb:,.0f} lb) → Severe"
        )

    load_escalated = RISK_SCORES[adjusted_level] > RISK_SCORES[base_level]

    # Identify primary hazard driving the final severity
    candidates = [
        ("wind", RISK_SCORES[wind_level] + (1.5 if load_escalated else 0.0)),
        ("rain", RISK_SCORES[rain_level]),
        ("snow", RISK_SCORES[snow_level]),
    ]
    primary_hazard = max(candidates, key=lambda item: item[1])[0]
    if adjusted_level == "low":
        primary_hazard = "clear"

    return CheckpointRiskEvaluation(
        wind_level=wind_level,
        rain_level=rain_level,
        snow_level=snow_level,
        base_level=base_level,
        level=adjusted_level,
        label=RISK_LABELS[adjusted_level],
        score=RISK_SCORES[adjusted_level],
        load_escalated=load_escalated,
        load_rule_applied=load_rule_applied,
        primary_hazard=primary_hazard,
    )


def summarize_route_risk(checkpoints: list[dict]) -> dict:
    """Aggregate segment miles by risk level and compute distance-weighted avg risk."""
    miles_by_level = {lvl: 0.0 for lvl in RISK_LEVELS}
    total_segment_miles = 0.0
    weighted_score_sum = 0.0
    max_wind = 0.0
    max_rain = 0.0
    max_snow = 0.0
    worst_level = "low"
    load_escalated_count = 0

    for cp in checkpoints:
        seg = float(cp["segment_miles"])
        lvl = cp["risk"]["level"]
        score = float(cp["risk"]["score"])
        miles_by_level[lvl] += seg
        total_segment_miles += seg
        weighted_score_sum += seg * score

        if RISK_SCORES[lvl] > RISK_SCORES[worst_level]:
            worst_level = lvl
        if cp["risk"]["load_escalated"]:
            load_escalated_count += 1

        max_wind = max(max_wind, float(cp["weather"]["wind_mph"]))
        max_rain = max(max_rain, float(cp["weather"]["rain_in_hr"]))
        max_snow = max(max_snow, float(cp["weather"]["snow_in_hr"]))

    if total_segment_miles > 0:
        avg_risk = weighted_score_sum / total_segment_miles
    elif checkpoints:
        avg_risk = sum(float(c["risk"]["score"]) for c in checkpoints) / len(checkpoints)
    else:
        avg_risk = 1.0

    return {
        "miles_by_level": {lvl: round(val, 1) for lvl, val in miles_by_level.items()},
        "avg_risk_score": round(avg_risk, 2),
        "worst_level": worst_level,
        "worst_label": RISK_LABELS[worst_level],
        "max_wind_mph": round(max_wind, 1),
        "max_rain_in_hr": round(max_rain, 2),
        "max_snow_in_hr": round(max_snow, 2),
        "load_escalated_checkpoints": load_escalated_count,
        "no_travel_miles": round(miles_by_level["no_travel"], 1),
        "severe_miles": round(miles_by_level["severe"], 1),
        "high_miles": round(miles_by_level["high"], 1),
    }
