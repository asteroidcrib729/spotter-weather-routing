from __future__ import annotations

import math
from dataclasses import dataclass
from datetime import datetime, timedelta
from typing import Sequence

from .constants import EARTH_RADIUS_MILES

Coord = tuple[float, float]  # (lon, lat) matching GeoJSON order


@dataclass(frozen=True)
class CheckpointBase:
    index: int
    lat: float
    lon: float
    mile_marker: float
    segment_miles: float
    eta_minutes: float
    eta_utc: datetime


def haversine_miles(lat1: float, lon1: float, lat2: float, lon2: float) -> float:
    """Great-circle distance between two WGS84 points in statute miles."""
    phi1 = math.radians(lat1)
    phi2 = math.radians(lat2)
    d_phi = math.radians(lat2 - lat1)
    d_lam = math.radians(lon2 - lon1)
    a = (
        math.sin(d_phi / 2.0) ** 2
        + math.cos(phi1) * math.cos(phi2) * math.sin(d_lam / 2.0) ** 2
    )
    c = 2.0 * math.atan2(math.sqrt(a), math.sqrt(max(0.0, 1.0 - a)))
    return EARTH_RADIUS_MILES * c


def cumulative_distances_miles(coords: Sequence[Coord]) -> list[float]:
    """Return cumulative haversine distance (miles) for each GeoJSON [lon, lat] vertex."""
    if not coords:
        return []
    cum = [0.0]
    for i in range(1, len(coords)):
        lon1, lat1 = coords[i - 1]
        lon2, lat2 = coords[i]
        cum.append(cum[-1] + haversine_miles(lat1, lon1, lat2, lon2))
    return cum


def interpolate_at_distance(
    coords: Sequence[Coord],
    cum_miles: Sequence[float],
    target_mile: float,
) -> tuple[float, float]:
    """Interpolate (lat, lon) at target_mile along a GeoJSON LineString."""
    if not coords:
        raise ValueError("Route geometry has no coordinates.")
    if target_mile <= 0.0:
        return (coords[0][1], coords[0][0])
    total = cum_miles[-1]
    if target_mile >= total:
        return (coords[-1][1], coords[-1][0])

    # Binary search for enclosing segment
    lo, hi = 0, len(cum_miles) - 1
    while lo < hi - 1:
        mid = (lo + hi) // 2
        if cum_miles[mid] <= target_mile:
            lo = mid
        else:
            hi = mid

    seg_start = cum_miles[lo]
    seg_end = cum_miles[hi]
    denom = seg_end - seg_start
    t = 0.0 if denom <= 0.0 else (target_mile - seg_start) / denom
    lon = coords[lo][0] + t * (coords[hi][0] - coords[lo][0])
    lat = coords[lo][1] + t * (coords[hi][1] - coords[lo][1])
    return (lat, lon)


def sample_checkpoints(
    coords: Sequence[Coord],
    distance_miles: float,
    duration_minutes: float,
    departure_utc: datetime,
    interval_miles: int,
    max_checkpoints: int = 160,
) -> list[CheckpointBase]:
    """Sample evenly spaced checkpoints along the route with proportional ETAs.

    Each checkpoint i owns segment_miles covering [mile_marker_i, mile_marker_{i+1}],
    so sum(segment_miles) == distance_miles (within floating-point rounding).
    """
    if len(coords) < 2:
        raise ValueError("Route geometry must contain at least 2 points.")
    if interval_miles <= 0:
        raise ValueError("interval_miles must be positive.")

    cum = cumulative_distances_miles(coords)
    geom_total = cum[-1]
    effective_total = max(distance_miles, 0.01)

    # Guardrail against ultra-long cross-continental trips creating 350+ points at 10 mi interval
    actual_step = float(interval_miles)
    if effective_total / actual_step > max_checkpoints:
        actual_step = effective_total / max_checkpoints

    markers: list[float] = []
    pos = 0.0
    while pos < effective_total - 1e-6:
        markers.append(pos)
        pos += actual_step
    markers.append(effective_total)

    checkpoints: list[CheckpointBase] = []
    for idx, mile in enumerate(markers):
        fraction = min(1.0, max(0.0, mile / effective_total))
        lat, lon = interpolate_at_distance(coords, cum, fraction * geom_total)

        if idx < len(markers) - 1:
            seg_miles = markers[idx + 1] - mile
        else:
            seg_miles = 0.0

        eta_min = fraction * duration_minutes
        eta_utc = departure_utc + timedelta(minutes=eta_min)

        checkpoints.append(
            CheckpointBase(
                index=idx,
                lat=round(lat, 5),
                lon=round(lon, 5),
                mile_marker=round(mile, 2),
                segment_miles=round(seg_miles, 2),
                eta_minutes=round(eta_min, 1),
                eta_utc=eta_utc,
            )
        )
    return checkpoints


def initial_bearing_rad(lat1: float, lon1: float, lat2: float, lon2: float) -> float:
    """Initial great-circle bearing from point 1 to point 2 in radians."""
    phi1 = math.radians(lat1)
    phi2 = math.radians(lat2)
    d_lam = math.radians(lon2 - lon1)
    y = math.sin(d_lam) * math.cos(phi2)
    x = math.cos(phi1) * math.sin(phi2) - math.sin(phi1) * math.cos(phi2) * math.cos(d_lam)
    return math.atan2(y, x)


def destination_point(
    lat: float, lon: float, bearing_rad: float, distance_miles: float
) -> tuple[float, float]:
    """Compute (lat, lon) displaced from origin along bearing by distance_miles."""
    delta = distance_miles / EARTH_RADIUS_MILES
    phi1 = math.radians(lat)
    lam1 = math.radians(lon)

    sin_phi2 = math.sin(phi1) * math.cos(delta) + math.cos(phi1) * math.sin(delta) * math.cos(
        bearing_rad
    )
    phi2 = math.asin(max(-1.0, min(1.0, sin_phi2)))
    lam2 = lam1 + math.atan2(
        math.sin(bearing_rad) * math.sin(delta) * math.cos(phi1),
        math.cos(delta) - math.sin(phi1) * math.sin(phi2),
    )
    # Normalize longitude to [-180, 180]
    lon2 = (math.degrees(lam2) + 540.0) % 360.0 - 180.0
    lat2 = max(-85.0, min(85.0, math.degrees(phi2)))
    return (round(lat2, 5), round(lon2, 5))


def simplify_coords(coords: Sequence[Coord], max_points: int = 450) -> list[list[float]]:
    """Evenly downsample a GeoJSON coordinate list for fast frontend rendering."""
    if len(coords) <= max_points:
        return [[round(c[0], 5), round(c[1], 5)] for c in coords]
    step = (len(coords) - 1) / (max_points - 1)
    result = []
    for i in range(max_points):
        idx = min(len(coords) - 1, int(round(i * step)))
        result.append([round(coords[idx][0], 5), round(coords[idx][1], 5)])
    return result


def route_signature_distance(coords_a: Sequence[Coord], coords_b: Sequence[Coord]) -> float:
    """Average separation (miles) between two routes sampled at 5 internal quantiles.

    Used to ensure our 3 returned routes are genuinely distinct corridors.
    """
    if not coords_a or not coords_b:
        return 0.0
    cum_a = cumulative_distances_miles(coords_a)
    cum_b = cumulative_distances_miles(coords_b)
    tot_a = cum_a[-1]
    tot_b = cum_b[-1]
    if tot_a == 0 or tot_b == 0:
        return 0.0

    quantiles = (0.2, 0.35, 0.5, 0.65, 0.8)
    diffs = []
    for q in quantiles:
        la, loa = interpolate_at_distance(coords_a, cum_a, q * tot_a)
        lb, lob = interpolate_at_distance(coords_b, cum_b, q * tot_b)
        diffs.append(haversine_miles(la, loa, lb, lob))
    return sum(diffs) / len(diffs)
