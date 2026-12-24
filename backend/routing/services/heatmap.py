from __future__ import annotations

import logging
from datetime import datetime, timedelta, timezone

from .constants import HEATMAP_HOURS
from .geometry import (
    Coord,
    cumulative_distances_miles,
    destination_point,
    haversine_miles,
    initial_bearing_rad,
    interpolate_at_distance,
)
from .weather import WeatherError, fetch_hourly_series_batch

logger = logging.getLogger(__name__)


def build_corridor_sample_points(
    routes_coords: list[list[Coord]],
    max_points: int = 38,
) -> list[tuple[float, float]]:
    """Build well-spaced corridor points along and flanking all 3 routes for a smooth 0–48h heatmap."""
    candidates: list[tuple[float, float]] = []

    for coords in routes_coords:
        if len(coords) < 2:
            continue
        cum = cumulative_distances_miles(coords)
        total = cum[-1]
        if total < 1.0:
            continue

        # Lateral width scales gently with trip distance (20–85 mi band around route)
        lateral_miles = max(20.0, min(85.0, total * 0.11))
        steps = 8
        for s in range(steps):
            frac = s / (steps - 1)
            lat, lon = interpolate_at_distance(coords, cum, frac * total)
            candidates.append((round(lat, 3), round(lon, 3)))

            # Add flanking points for corridor width on interior samples
            if 0 < s < steps - 1:
                nxt_frac = min(1.0, frac + 0.05)
                nlat, nlon = interpolate_at_distance(coords, cum, nxt_frac * total)
                brg = initial_bearing_rad(lat, lon, nlat, nlon)
                left_lat, left_lon = destination_point(lat, lon, brg - 1.5707963, lateral_miles)
                right_lat, right_lon = destination_point(lat, lon, brg + 1.5707963, lateral_miles)
                candidates.append((round(left_lat, 3), round(left_lon, 3)))
                candidates.append((round(right_lat, 3), round(right_lon, 3)))

    if not candidates:
        return []

    # Compute trip span to pick deduplication spacing (~30–38 well-distributed corridor points)
    lats = [p[0] for p in candidates]
    lons = [p[1] for p in candidates]
    span_miles = max(10.0, haversine_miles(min(lats), min(lons), max(lats), max(lons)))
    min_spacing = max(8.0, span_miles / 22.0)

    deduped: list[tuple[float, float]] = []
    for pt in candidates:
        if all(haversine_miles(pt[0], pt[1], ex[0], ex[1]) >= min_spacing for ex in deduped):
            deduped.append(pt)
        if len(deduped) >= max_points:
            break

    return deduped


def fetch_corridor_heatmap(
    routes_coords: list[list[Coord]],
    departure_utc: datetime,
) -> dict:
    """Return compact 0..48h weather matrix (wind/rain/snow) along the trip corridor.

    The frontend computes combined risk dynamically from (wind, rain, snow, load_weight_lb),
    so changing the forecast slider (0..48h) or load weight updates the WebGL heatmap instantly
    with zero extra network calls.
    """
    points = build_corridor_sample_points(routes_coords)
    if not points:
        return {
            "origin_time_utc": departure_utc.strftime("%Y-%m-%dT%H:00:00Z"),
            "hours": list(range(HEATMAP_HOURS)),
            "points": [],
            "wind": [],
            "rain": [],
            "snow": [],
        }

    # Align slider hour 0 to the floored departure hour (UTC)
    origin_hour = departure_utc.astimezone(timezone.utc).replace(minute=0, second=0, microsecond=0)
    end_hour = origin_hour + timedelta(hours=HEATMAP_HOURS - 1)
    start_date = origin_hour.strftime("%Y-%m-%d")
    end_date = (end_hour + timedelta(days=1)).strftime("%Y-%m-%d")

    try:
        series_list = fetch_hourly_series_batch(
            points,
            start_date=start_date,
            end_date=end_date,
        )
    except WeatherError as exc:
        logger.warning("Heatmap fetch failed gracefully: %s", exc)
        return {
            "origin_time_utc": origin_hour.strftime("%Y-%m-%dT%H:%M:%SZ"),
            "hours": list(range(HEATMAP_HOURS)),
            "points": [],
            "wind": [],
            "rain": [],
            "snow": [],
            "error": str(exc),
        }

    wind_matrix: list[list[float]] = []
    rain_matrix: list[list[float]] = []
    snow_matrix: list[list[float]] = []
    valid_points: list[list[float]] = []

    origin_prefix = origin_hour.strftime("%Y-%m-%dT%H:00")

    for (lat, lon), series in zip(points, series_list):
        times = series.get("times", [])
        if not times:
            continue

        start_idx = 0
        for i, t in enumerate(times):
            if t.startswith(origin_prefix):
                start_idx = i
                break

        w_row: list[float] = []
        r_row: list[float] = []
        s_row: list[float] = []
        for h in range(HEATMAP_HOURS):
            idx = min(len(times) - 1, start_idx + h)
            w_row.append(round(series["wind_mph"][idx], 1))
            r_row.append(round(series["rain_in_hr"][idx], 2))
            s_row.append(round(series["snow_in_hr"][idx], 2))

        valid_points.append([round(lat, 3), round(lon, 3)])
        wind_matrix.append(w_row)
        rain_matrix.append(r_row)
        snow_matrix.append(s_row)

    return {
        "origin_time_utc": origin_hour.strftime("%Y-%m-%dT%H:%M:%SZ"),
        "hours": list(range(HEATMAP_HOURS)),
        "points": valid_points,
        "wind": wind_matrix,
        "rain": rain_matrix,
        "snow": snow_matrix,
    }
