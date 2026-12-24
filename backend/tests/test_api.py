from unittest.mock import patch

from django.test import Client


def test_health_endpoint():
    resp = Client().get("/api/health/")
    assert resp.status_code == 200
    body = resp.json()
    assert body["status"] == "ok"
    assert body["sample_intervals_miles"] == [10, 25, 50]


def test_corridors_endpoint():
    resp = Client().get("/api/corridors/")
    assert resp.status_code == 200
    assert len(resp.json()["corridors"]) >= 3


def test_analyze_validation_rejects_bad_interval():
    resp = Client().post(
        "/api/routes/analyze/",
        data={
            "origin": {"label": "Chicago, IL", "lat": 41.8781, "lon": -87.6298},
            "destination": {"label": "Detroit, MI", "lat": 42.3314, "lon": -83.0458},
            "departure_time": "2026-12-25T10:00:00Z",
            "load_weight_lb": 35000,
            "sample_interval_miles": 17,
        },
        content_type="application/json",
    )
    assert resp.status_code == 400


def test_analyze_endpoint_mocked_end_to_end():
    fake_routes = [
        {
            "id": "route-a",
            "name": "Route A — Fastest",
            "coords": [(-87.6298, 41.8781), (-85.0, 42.0), (-83.0458, 42.3314)],
            "distance_miles": 100.0,
            "duration_minutes": 100.0,
        },
        {
            "id": "route-b",
            "name": "Route B — North Corridor",
            "coords": [(-87.6298, 41.8781), (-85.0, 43.0), (-83.0458, 42.3314)],
            "distance_miles": 120.0,
            "duration_minutes": 130.0,
        },
        {
            "id": "route-c",
            "name": "Route C — South Corridor",
            "coords": [(-87.6298, 41.8781), (-85.0, 41.0), (-83.0458, 42.3314)],
            "distance_miles": 125.0,
            "duration_minutes": 135.0,
        },
    ]

    def fake_weather(coords, forecast_days=4, start_date=None, end_date=None):
        series_list = []
        for lat, _lon in coords:
            # Make route-a midpoint hit 46 mph wind (No Travel at >30k lb!), route-b & c stay calm
            is_fast_mid = abs(lat - 42.0) < 0.05
            series_list.append(
                {
                    "times": [
                        "2026-12-25T10:00",
                        "2026-12-25T11:00",
                        "2026-12-25T12:00",
                        "2026-12-25T13:00",
                    ],
                    "wind_mph": [46.0 if is_fast_mid else 12.0] * 4,
                    "rain_in_hr": [0.0] * 4,
                    "snow_in_hr": [0.0] * 4,
                }
            )
        return series_list

    with (
        patch("routing.services.analyzer.fetch_three_routes", return_value=fake_routes),
        patch("routing.services.analyzer.fetch_hourly_series_batch", side_effect=fake_weather),
        patch("routing.services.analyzer.fetch_corridor_heatmap", return_value=None),
    ):
        resp = Client().post(
            "/api/routes/analyze/",
            data={
                "origin": {"label": "Chicago, IL", "lat": 41.8781, "lon": -87.6298},
                "destination": {"label": "Detroit, MI", "lat": 42.3314, "lon": -83.0458},
                "departure_time": "2026-12-25T10:00:00Z",
                "load_weight_lb": 35000,
                "sample_interval_miles": 50,
                "include_heatmap": False,
            },
            content_type="application/json",
        )

    assert resp.status_code == 200
    body = resp.json()
    assert len(body["routes"]) == 3
    # Route A hits 46 mph with 35,000 lb -> No Travel, so Route B (faster calm route) wins!
    assert body["recommendation"]["recommended_route_id"] == "route-b"
    assert body["routes"][0]["is_recommended"] is True
