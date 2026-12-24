from __future__ import annotations

import logging
from datetime import datetime, timezone

import requests
from django.conf import settings
from django.core.cache import cache

logger = logging.getLogger(__name__)

WEATHER_CACHE_TTL_SECONDS = 60 * 15  # 15 minutes
OPEN_METEO_BATCH_SIZE = 40


class WeatherError(Exception):
    pass


def _grid_cache_key(lat: float, lon: float, start_date: str, forecast_days: int) -> str:
    # ~3.4 mile grid bucket so 10/25/50mi toggles and load-weight changes reuse cached forecasts
    return f"om:v1:{round(lat * 20) / 20:.2f}:{round(lon * 20) / 20:.2f}:{start_date}:d{forecast_days}"


def _parse_om_times(raw_times: list[str]) -> list[datetime]:
    parsed = []
    for t in raw_times:
        dt = datetime.fromisoformat(t)
        if dt.tzinfo is None:
            dt = dt.replace(tzinfo=timezone.utc)
        parsed.append(dt.astimezone(timezone.utc))
    return parsed


def fetch_hourly_series_batch(
    coords: list[tuple[float, float]],
    forecast_days: int = 4,
    start_date: str | None = None,
    end_date: str | None = None,
) -> list[dict]:
    """Fetch Open-Meteo hourly wind (mph), rain (in/hr), snow (in/hr) for [(lat, lon), ...].

    Uses per-grid-cell caching and chunks uncached points into batch requests <= 40 coords.
    """
    if not coords:
        return []

    date_tag = f"{start_date or 'auto'}_{end_date or 'auto'}"
    results: list[dict | None] = [None] * len(coords)
    missing_indices: list[int] = []
    missing_keys: dict[str, list[int]] = {}

    for idx, (lat, lon) in enumerate(coords):
        key = _grid_cache_key(lat, lon, date_tag, forecast_days)
        cached = cache.get(key)
        if cached is not None:
            results[idx] = cached
        else:
            if key not in missing_keys:
                missing_keys[key] = [idx]
                missing_indices.append(idx)
            else:
                missing_keys[key].append(idx)

    headers = {"User-Agent": settings.UPSTREAM_USER_AGENT}

    for start in range(0, len(missing_indices), OPEN_METEO_BATCH_SIZE):
        chunk_indices = missing_indices[start : start + OPEN_METEO_BATCH_SIZE]
        lats = ",".join(f"{coords[i][0]:.4f}" for i in chunk_indices)
        lons = ",".join(f"{coords[i][1]:.4f}" for i in chunk_indices)

        params = {
            "latitude": lats,
            "longitude": lons,
            "hourly": "wind_speed_10m,rain,snowfall",
            "wind_speed_unit": "mph",
            "precipitation_unit": "inch",
            "timezone": "UTC",
        }
        if start_date and end_date:
            params["start_date"] = start_date
            params["end_date"] = end_date
        else:
            params["forecast_days"] = str(forecast_days)

        try:
            resp = requests.get(
                settings.OPEN_METEO_BASE_URL,
                params=params,
                headers=headers,
                timeout=settings.UPSTREAM_TIMEOUT_SECONDS,
            )
            resp.raise_for_status()
            raw = resp.json()
        except Exception as exc:
            logger.error("Open-Meteo batch weather fetch failed: %s", exc)
            raise WeatherError(
                "Unable to fetch live weather forecasts from Open-Meteo right now. Please try again."
            ) from exc

        items = raw if isinstance(raw, list) else [raw]
        if len(items) != len(chunk_indices):
            raise WeatherError("Unexpected weather API response length.")

        for idx, item in zip(chunk_indices, items):
            hourly = item.get("hourly", {})
            series = {
                "times": hourly.get("time", []),
                "wind_mph": [float(v) if v is not None else 0.0 for v in hourly.get("wind_speed_10m", [])],
                "rain_in_hr": [float(v) if v is not None else 0.0 for v in hourly.get("rain", [])],
                "snow_in_hr": [float(v) if v is not None else 0.0 for v in hourly.get("snowfall", [])],
            }
            lat, lon = coords[idx]
            key = _grid_cache_key(lat, lon, date_tag, forecast_days)
            cache.set(key, series, WEATHER_CACHE_TTL_SECONDS)
            for target_idx in missing_keys[key]:
                results[target_idx] = series

    return [r for r in results if r is not None]


def sample_weather_at_eta(series: dict, eta_utc: datetime) -> dict:
    """Select the nearest hourly forecast reading to eta_utc."""
    raw_times = series.get("times", [])
    if not raw_times:
        return {
            "wind_mph": 0.0,
            "rain_in_hr": 0.0,
            "snow_in_hr": 0.0,
            "forecast_time_utc": eta_utc.isoformat(),
            "out_of_range": True,
        }

    parsed = _parse_om_times(raw_times)
    target = eta_utc.astimezone(timezone.utc)

    best_idx = 0
    best_diff = abs((parsed[0] - target).total_seconds())
    for i in range(1, len(parsed)):
        diff = abs((parsed[i] - target).total_seconds())
        if diff < best_diff:
            best_diff = diff
            best_idx = i

    out_of_range = best_diff > 3600 * 3  # >3 hours away from nearest forecast slot
    return {
        "wind_mph": round(series["wind_mph"][best_idx], 1),
        "rain_in_hr": round(series["rain_in_hr"][best_idx], 2),
        "snow_in_hr": round(series["snow_in_hr"][best_idx], 2),
        "forecast_time_utc": parsed[best_idx].strftime("%Y-%m-%dT%H:%M:%SZ"),
        "out_of_range": out_of_range,
    }
