from __future__ import annotations

import hashlib
import logging

import requests
from django.conf import settings
from django.core.cache import cache

from .constants import FALLBACK_LOCATIONS

logger = logging.getLogger(__name__)

CACHE_TTL_SECONDS = 60 * 60 * 6  # 6 hours


class GeocodingError(Exception):
    pass


def _cache_key(query: str) -> str:
    norm = query.strip().lower()
    digest = hashlib.sha256(norm.encode("utf-8")).hexdigest()[:24]
    return f"geocode:v1:{digest}"


def _format_photon_label(props: dict) -> str:
    parts = [
        props.get("name"),
        props.get("city") if props.get("city") != props.get("name") else None,
        props.get("state"),
        props.get("country"),
    ]
    cleaned = []
    for p in parts:
        if p and p not in cleaned:
            cleaned.append(str(p))
    return ", ".join(cleaned) or "Unknown location"


def geocode_query(query: str, limit: int = 5) -> list[dict]:
    """Search for geographic locations via Nominatim, with Photon + local fallback."""
    q = query.strip()
    if len(q) < 2:
        return []

    key = _cache_key(f"{q}:{limit}")
    cached = cache.get(key)
    if cached is not None:
        return cached

    headers = {"User-Agent": settings.UPSTREAM_USER_AGENT}
    timeout = min(settings.UPSTREAM_TIMEOUT_SECONDS, 8.0)

    # Primary: Nominatim
    try:
        resp = requests.get(
            settings.NOMINATIM_BASE_URL,
            params={
                "q": q,
                "format": "jsonv2",
                "limit": limit,
                "addressdetails": 1,
            },
            headers=headers,
            timeout=timeout,
        )
        resp.raise_for_status()
        data = resp.json()
        results = [
            {
                "label": item.get("display_name", q),
                "lat": round(float(item["lat"]), 5),
                "lon": round(float(item["lon"]), 5),
            }
            for item in data
            if "lat" in item and "lon" in item
        ]
        if results:
            cache.set(key, results, CACHE_TTL_SECONDS)
            return results
    except Exception as exc:
        logger.warning("Nominatim geocoding failed for %r: %s", q, exc)

    # Secondary: Photon (Komoot)
    try:
        resp = requests.get(
            settings.PHOTON_BASE_URL,
            params={"q": q, "limit": limit},
            headers=headers,
            timeout=timeout,
        )
        resp.raise_for_status()
        features = resp.json().get("features", [])
        results = []
        for feat in features:
            coords = feat.get("geometry", {}).get("coordinates")
            props = feat.get("properties", {})
            if coords and len(coords) >= 2:
                results.append(
                    {
                        "label": _format_photon_label(props),
                        "lat": round(float(coords[1]), 5),
                        "lon": round(float(coords[0]), 5),
                    }
                )
        if results:
            cache.set(key, results, CACHE_TTL_SECONDS)
            return results
    except Exception as exc:
        logger.warning("Photon geocoding failed for %r: %s", q, exc)

    # Local fallback for common US freight hubs
    ql = q.lower()
    fallback = [loc for loc in FALLBACK_LOCATIONS if ql in loc["label"].lower()][:limit]
    return fallback


def resolve_location(raw: dict | str) -> dict:
    """Resolve either {lat, lon, label?} or a place-name string to {label, lat, lon}."""
    if isinstance(raw, dict) and raw.get("lat") is not None and raw.get("lon") is not None:
        return {
            "label": str(raw.get("label") or f"{float(raw['lat']):.4f}, {float(raw['lon']):.4f}"),
            "lat": round(float(raw["lat"]), 5),
            "lon": round(float(raw["lon"]), 5),
        }

    text = raw.get("label", "") if isinstance(raw, dict) else str(raw)
    text = text.strip()
    if not text:
        raise GeocodingError("Location cannot be empty.")

    matches = geocode_query(text, limit=1)
    if not matches:
        raise GeocodingError(f"Could not find location: '{text}'.")
    return matches[0]
