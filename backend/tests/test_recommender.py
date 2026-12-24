from routing.services.recommender import rank_and_recommend


def _make_route(rid, name, no_travel=0.0, severe=0.0, high=0.0, avg=1.0, duration=300.0):
    return {
        "id": rid,
        "name": name,
        "duration_minutes": duration,
        "summary": {
            "no_travel_miles": no_travel,
            "severe_miles": severe,
            "high_miles": high,
            "avg_risk_score": avg,
        },
    }


def test_prefers_no_travel_free_route_first():
    routes = [
        _make_route("a", "Route A", no_travel=25.0, severe=0.0, high=0.0, avg=1.3, duration=200),
        _make_route("b", "Route B", no_travel=0.0, severe=10.0, high=20.0, avg=2.0, duration=300),
    ]
    rec = rank_and_recommend(routes)
    assert rec["recommended_route_id"] == "b"
    assert not rec["has_no_travel_warning"]


def test_tiebreaker_severe_then_high_then_avg_then_duration():
    # Severe beats High
    r1 = rank_and_recommend([
        _make_route("a", "A", severe=10, high=0, avg=1.5, duration=100),
        _make_route("b", "B", severe=0, high=50, avg=2.5, duration=500),
    ])
    assert r1["recommended_route_id"] == "b"

    # High beats avg_risk
    r2 = rank_and_recommend([
        _make_route("a", "A", severe=0, high=25, avg=1.4, duration=100),
        _make_route("b", "B", severe=0, high=0, avg=1.9, duration=500),
    ])
    assert r2["recommended_route_id"] == "b"

    # Avg risk beats duration
    r3 = rank_and_recommend([
        _make_route("a", "A", severe=0, high=0, avg=1.5, duration=100),
        _make_route("b", "B", severe=0, high=0, avg=1.2, duration=500),
    ])
    assert r3["recommended_route_id"] == "b"

    # Duration breaks full tie
    r4 = rank_and_recommend([
        _make_route("a", "A", severe=0, high=0, avg=1.2, duration=350),
        _make_route("b", "B", severe=0, high=0, avg=1.2, duration=290),
    ])
    assert r4["recommended_route_id"] == "b"


def test_warns_when_all_routes_have_no_travel():
    rec = rank_and_recommend([
        _make_route("a", "A", no_travel=50),
        _make_route("b", "B", no_travel=25),
    ])
    assert rec["recommended_route_id"] == "b"
    assert rec["has_no_travel_warning"] is True
    assert rec["warning_message"] is not None
