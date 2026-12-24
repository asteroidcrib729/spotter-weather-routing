from __future__ import annotations


def route_sort_key(route: dict) -> tuple[float, float, float, float, float]:
    """Deterministic recommendation ranking key.

    Priority:
      0. Fewest No Travel miles (safety disqualification gate documented in README)
      1. Fewest Severe miles
      2. Fewest High miles
      3. Lowest distance-weighted average risk score
      4. Shortest travel time (minutes)
    """
    summary = route["summary"]
    return (
        float(summary["no_travel_miles"]),
        float(summary["severe_miles"]),
        float(summary["high_miles"]),
        float(summary["avg_risk_score"]),
        float(route["duration_minutes"]),
    )


def _explain_win(winner: dict, runner_up: dict) -> str:
    ws = winner["summary"]
    rs = runner_up["summary"]

    if ws["no_travel_miles"] < rs["no_travel_miles"]:
        return (
            f"Avoids No Travel conditions ({ws['no_travel_miles']:.1f} mi vs "
            f"{rs['no_travel_miles']:.1f} mi on {runner_up['name']})."
        )
    if ws["severe_miles"] < rs["severe_miles"]:
        return (
            f"Fewest Severe miles ({ws['severe_miles']:.1f} mi vs "
            f"{rs['severe_miles']:.1f} mi on {runner_up['name']})."
        )
    if ws["high_miles"] < rs["high_miles"]:
        return (
            f"Fewest High-risk miles ({ws['high_miles']:.1f} mi vs "
            f"{rs['high_miles']:.1f} mi on {runner_up['name']})."
        )
    if ws["avg_risk_score"] < rs["avg_risk_score"]:
        return (
            f"Lowest average weather risk ({ws['avg_risk_score']:.2f} vs "
            f"{rs['avg_risk_score']:.2f} on {runner_up['name']})."
        )
    delta_min = round(runner_up["duration_minutes"] - winner["duration_minutes"])
    return (
        f"Matched risk profile with shortest travel time "
        f"(saves ~{max(0, delta_min)} min vs {runner_up['name']})."
    )


def rank_and_recommend(routes: list[dict]) -> dict:
    """Rank routes in-place (adding rank, is_recommended, reason) and return recommendation metadata."""
    if not routes:
        raise ValueError("No routes available to rank.")

    ordered = sorted(routes, key=route_sort_key)
    for idx, route in enumerate(ordered, start=1):
        route["rank"] = idx
        route["is_recommended"] = idx == 1

    winner = ordered[0]
    if len(ordered) > 1:
        reason = _explain_win(winner, ordered[1])
    else:
        reason = "Only one route could be generated for this origin and destination."

    has_no_travel_warning = winner["summary"]["no_travel_miles"] > 0
    winner["recommendation_reason"] = reason

    for route in ordered[1:]:
        route["recommendation_reason"] = ""

    return {
        "recommended_route_id": winner["id"],
        "recommended_route_name": winner["name"],
        "reason": reason,
        "has_no_travel_warning": has_no_travel_warning,
        "warning_message": (
            f"All evaluated routes encounter No Travel conditions "
            f"(minimum {winner['summary']['no_travel_miles']:.1f} mi). "
            "Consider delaying departure using the 0–48h forecast slider."
            if has_no_travel_warning
            else None
        ),
        "ordered_route_ids": [r["id"] for r in ordered],
    }
