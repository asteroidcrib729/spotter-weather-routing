from __future__ import annotations

from datetime import datetime, timedelta, timezone

from .geocoding import resolve_location
from .geometry import sample_checkpoints, simplify_coords
from .heatmap import fetch_corridor_heatmap
from .osrm import fetch_three_routes
from .recommender import rank_and_recommend
from .risk import evaluate_checkpoint_risk, summarize_route_risk
from .weather import fetch_hourly_series_batch, sample_weather_at_eta


def analyze_trip(
    origin_input: dict | str,
    destination_input: dict | str,
    departure_utc: datetime,
    load_weight_lb: float,
    sample_interval_miles: int,
    include_heatmap: bool = True,
) -> dict:
    """Full end-to-end weather-aware route analysis pipeline."""
    dep_utc = departure_utc.astimezone(timezone.utc)
    origin = resolve_location(origin_input)
    destination = resolve_location(destination_input)

    raw_routes = fetch_three_routes(
        origin["lat"],
        origin["lon"],
        destination["lat"],
        destination["lon"],
    )

    # Sample checkpoints across all routes so we can batch ONE weather query pass
    route_checkpoints = []
    all_cp_coords: list[tuple[float, float]] = []
    max_eta_utc = dep_utc

    for raw in raw_routes:
        cps = sample_checkpoints(
            coords=raw["coords"],
            distance_miles=raw["distance_miles"],
            duration_minutes=raw["duration_minutes"],
            departure_utc=dep_utc,
            interval_miles=sample_interval_miles,
        )
        route_checkpoints.append(cps)
        for cp in cps:
            all_cp_coords.append((cp.lat, cp.lon))
            if cp.eta_utc > max_eta_utc:
                max_eta_utc = cp.eta_utc

    start_date = (dep_utc - timedelta(days=0)).strftime("%Y-%m-%d")
    end_date = (max_eta_utc + timedelta(days=1)).strftime("%Y-%m-%d")

    all_series = fetch_hourly_series_batch(
        all_cp_coords,
        start_date=start_date,
        end_date=end_date,
    )

    analyzed_routes: list[dict] = []
    cursor = 0
    for raw, cps in zip(raw_routes, route_checkpoints):
        enriched_cps: list[dict] = []
        for cp in cps:
            series = all_series[cursor]
            cursor += 1
            weather = sample_weather_at_eta(series, cp.eta_utc)
            risk_eval = evaluate_checkpoint_risk(
                wind_mph=weather["wind_mph"],
                rain_in_hr=weather["rain_in_hr"],
                snow_in_hr=weather["snow_in_hr"],
                load_weight_lb=load_weight_lb,
            )
            enriched_cps.append(
                {
                    "index": cp.index,
                    "lat": cp.lat,
                    "lon": cp.lon,
                    "mile_marker": cp.mile_marker,
                    "segment_miles": cp.segment_miles,
                    "eta_minutes": cp.eta_minutes,
                    "eta_utc": cp.eta_utc.strftime("%Y-%m-%dT%H:%M:%SZ"),
                    "weather": weather,
                    "risk": {
                        "level": risk_eval.level,
                        "label": risk_eval.label,
                        "score": risk_eval.score,
                        "base_level": risk_eval.base_level,
                        "wind_level": risk_eval.wind_level,
                        "rain_level": risk_eval.rain_level,
                        "snow_level": risk_eval.snow_level,
                        "load_escalated": risk_eval.load_escalated,
                        "load_rule_applied": risk_eval.load_rule_applied,
                        "primary_hazard": risk_eval.primary_hazard,
                    },
                }
            )

        summary = summarize_route_risk(enriched_cps)
        arrival_utc = dep_utc + timedelta(minutes=raw["duration_minutes"])
        analyzed_routes.append(
            {
                "id": raw["id"],
                "name": raw["name"],
                "distance_miles": raw["distance_miles"],
                "duration_minutes": raw["duration_minutes"],
                "arrival_utc": arrival_utc.strftime("%Y-%m-%dT%H:%M:%SZ"),
                "geometry": {
                    "type": "LineString",
                    "coordinates": simplify_coords(raw["coords"]),
                },
                "checkpoints": enriched_cps,
                "summary": summary,
            }
        )

    recommendation = rank_and_recommend(analyzed_routes)

    # Sort returned routes in recommendation rank order for intuitive UI display
    analyzed_routes.sort(key=lambda r: r["rank"])

    heatmap = (
        fetch_corridor_heatmap([r["coords"] for r in raw_routes], dep_utc)
        if include_heatmap
        else None
    )

    return {
        "trip": {
            "origin": origin,
            "destination": destination,
            "departure_utc": dep_utc.strftime("%Y-%m-%dT%H:%M:%SZ"),
            "load_weight_lb": round(float(load_weight_lb), 0),
            "sample_interval_miles": int(sample_interval_miles),
        },
        "recommendation": recommendation,
        "routes": analyzed_routes,
        "heatmap": heatmap,
        "meta": {
            "route_count": len(analyzed_routes),
            "routing_provider": "OSRM (OpenStreetMap)",
            "weather_provider": "Open-Meteo Hourly Forecast",
            "geocoding_provider": "Nominatim / Photon",
        },
    }
