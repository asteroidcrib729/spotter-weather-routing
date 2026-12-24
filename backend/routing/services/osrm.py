from __future__ import annotations

import hashlib
import logging
import math
from dataclasses import dataclass

import requests
from django.conf import settings
from django.core.cache import cache

from .constants import METERS_PER_MILE
from .geometry import (
    Coord,
    destination_point,
    haversine_miles,
    initial_bearing_rad,
    route_signature_distance,
)

logger = logging.getLogger(__name__)

ROUTE_CACHE_TTL_SECONDS = 60 * 60 * 2  # 2 hours


class RoutingError(Exception):
    pass


@dataclass(frozen=True)
class RawRoute:
    coords: list[Coord]
    distance_miles: float
    duration_minutes: float
    via_label: str | None = None
    source: str = "osrm"


def _osrm_request(waypoints: list[tuple[float, float]], alternatives: int = 0) -> list[RawRoute]:
    """Query OSRM driving route API with waypoints as [(lat, lon), ...]."""
    coord_str = ";".join(f"{lon:.5f},{lat:.5f}" for lat, lon in waypoints)
    url = f"{settings.OSRM_BASE_URL.rstrip('/')}/route/v1/driving/{coord_str}"
    params = {
        "overview": "full",
        "geometries": "geojson",
        "steps": "false",
    }
    if alternatives > 0 and len(waypoints) == 2:
        params["alternatives"] = str(alternatives)

    headers = {"User-Agent": settings.UPSTREAM_USER_AGENT}
    resp = requests.get(url, params=params, headers=headers, timeout=settings.UPSTREAM_TIMEOUT_SECONDS)
    resp.raise_for_status()
    payload = resp.json()
    if payload.get("code") != "Ok":
        raise RoutingError(payload.get("message") or f"OSRM error: {payload.get('code')}")

    routes: list[RawRoute] = []
    for item in payload.get("routes", []):
        raw_coords = item.get("geometry", {}).get("coordinates", [])
        if len(raw_coords) < 2:
            continue
        coords: list[Coord] = [(float(c[0]), float(c[1])) for c in raw_coords]
        dist_miles = float(item["distance"]) / METERS_PER_MILE
        dur_min = float(item["duration"]) / 60.0
        routes.append(
            RawRoute(
                coords=coords,
                distance_miles=round(dist_miles, 2),
                duration_minutes=round(dur_min, 1),
            )
        )
    return routes


def _is_distinct(candidate: RawRoute, existing: list[RawRoute], trip_miles: float) -> bool:
    """Reject near-duplicate routes using average quantile separation."""
    min_sep = max(6.0, min(40.0, trip_miles * 0.06))
    for other in existing:
        sep = route_signature_distance(candidate.coords, other.coords)
        if sep < min_sep:
            return False
    return True


def _route_name(idx: int, route: RawRoute, is_detour_label: str | None) -> str:
    if idx == 0:
        return "Route A — Fastest"
    letter = chr(ord("A") + idx)
    if is_detour_label:
        return f"Route {letter} — {is_detour_label}"
    return f"Route {letter} — Alternate"


def _compass_side(bearing_rad: float) -> str:
    deg = (math.degrees(bearing_rad) + 360.0) % 360.0
    dirs = ["North", "Northeast", "East", "Southeast", "South", "Southwest", "West", "Northwest"]
    return dirs[int((deg + 22.5) // 45) % 8]


def fetch_three_routes(
    origin_lat: float,
    origin_lon: float,
    dest_lat: float,
    dest_lon: float,
) -> list[dict]:
    """Fetch 3 genuinely distinct real drivable routes via OSRM + detour-waypoint fallback."""
    key_raw = f"{origin_lat:.3f},{origin_lon:.3f}->{dest_lat:.3f},{dest_lon:.3f}"
    cache_key = "osrm:v1:" + hashlib.sha256(key_raw.encode()).hexdigest()[:24]
    cached = cache.get(cache_key)
    if cached is not None:
        return cached

    direct_miles = haversine_miles(origin_lat, origin_lon, dest_lat, dest_lon)
    if direct_miles < 2.0:
        raise RoutingError("Origin and destination must be at least 2 miles apart.")

    try:
        primary_routes = _osrm_request(
            [(origin_lat, origin_lon), (dest_lat, dest_lon)],
            alternatives=3,
        )
    except Exception as exc:
        logger.error("Primary OSRM route request failed: %s", exc)
        raise RoutingError(
            "Unable to compute driving routes from the routing service right now. Please try again."
        ) from exc

    if not primary_routes:
        raise RoutingError("No drivable route found between the selected locations.")

    primary_routes.sort(key=lambda r: r.duration_minutes)
    selected: list[tuple[RawRoute, str | None]] = [(primary_routes[0], None)]
    shortest_dist = primary_routes[0].distance_miles

    for alt in primary_routes[1:]:
        if len(selected) >= 3:
            break
        if _is_distinct(alt, [s[0] for s in selected], direct_miles):
            selected.append((alt, "Alternate Corridor"))

    # Fallback: perpendicular detour via-points to guarantee 3 distinct route options
    if len(selected) < 3:
        bearing = initial_bearing_rad(origin_lat, origin_lon, dest_lat, dest_lon)
        mid_lat, mid_lon = destination_point(origin_lat, origin_lon, bearing, direct_miles * 0.48)

        # Two offset magnitudes on both sides so we find clean highway alternates
        offsets = [
            (bearing - math.pi / 2.0, min(140.0, max(12.0, direct_miles * 0.16))),
            (bearing + math.pi / 2.0, min(140.0, max(12.0, direct_miles * 0.16))),
            (bearing - math.pi / 2.0, min(210.0, max(20.0, direct_miles * 0.28))),
            (bearing + math.pi / 2.0, min(210.0, max(20.0, direct_miles * 0.28))),
        ]

        detour_candidates: list[tuple[RawRoute, str]] = []
        for side_bearing, offset_miles in offsets:
            if len(selected) >= 3:
                break
            via_lat, via_lon = destination_point(mid_lat, mid_lon, side_bearing, offset_miles)
            try:
                found = _osrm_request(
                    [(origin_lat, origin_lon), (via_lat, via_lon), (dest_lat, dest_lon)],
                    alternatives=0,
                )
            except Exception as exc:
                logger.warning("OSRM detour via (%s, %s) failed: %s", via_lat, via_lon, exc)
                continue

            if not found:
                continue
            cand = found[0]
            label = f"{_compass_side(side_bearing)} Corridor"
            # Prefer realistic freight detours (<= 1.65x shortest)
            if cand.distance_miles <= shortest_dist * 1.65 and _is_distinct(
                cand, [s[0] for s in selected], direct_miles
            ):
                selected.append((cand, label))
            else:
                detour_candidates.append((cand, label))

        # Relax distinctness threshold slightly if still under 3 (e.g. narrow island/mountain pass)
        for cand, label in detour_candidates:
            if len(selected) >= 3:
                break
            if all(route_signature_distance(cand.coords, s[0].coords) >= 1.5 for s in selected):
                selected.append((cand, label))

    results = []
    for idx, (raw, label) in enumerate(selected[:3]):
        results.append(
            {
                "id": f"route-{chr(ord('a') + idx)}",
                "name": _route_name(idx, raw, label),
                "coords": raw.coords,
                "distance_miles": raw.distance_miles,
                "duration_minutes": raw.duration_minutes,
            }
        )

    cache.set(cache_key, results, ROUTE_CACHE_TTL_SECONDS)
    return results
