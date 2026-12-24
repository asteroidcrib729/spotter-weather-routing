from __future__ import annotations

from datetime import datetime, timezone

from rest_framework import serializers

from .services.constants import VALID_SAMPLE_INTERVALS


class LocationField(serializers.Field):
    """Accept either a string query or an object {label?, lat, lon}."""

    def to_internal_value(self, data):
        if isinstance(data, str):
            val = data.strip()
            if not val:
                raise serializers.ValidationError("Location cannot be empty.")
            return val
        if isinstance(data, dict):
            lat = data.get("lat")
            lon = data.get("lon")
            label = str(data.get("label", "")).strip()
            if lat is not None and lon is not None:
                try:
                    lat_f = float(lat)
                    lon_f = float(lon)
                except (TypeError, ValueError) as exc:
                    raise serializers.ValidationError("Invalid lat/lon coordinates.") from exc
                if not (-90.0 <= lat_f <= 90.0 and -180.0 <= lon_f <= 180.0):
                    raise serializers.ValidationError("Coordinates out of range.")
                return {"label": label or f"{lat_f:.4f}, {lon_f:.4f}", "lat": lat_f, "lon": lon_f}
            if label:
                return label
        raise serializers.ValidationError("Provide a place name or {lat, lon} coordinates.")

    def to_representation(self, value):
        return value


class AnalyzeRouteRequestSerializer(serializers.Serializer):
    origin = LocationField(required=True)
    destination = LocationField(required=True)
    departure_time = serializers.CharField(required=True)
    load_weight_lb = serializers.FloatField(min_value=0.0, max_value=120_000.0, default=35_000.0)
    sample_interval_miles = serializers.ChoiceField(
        choices=VALID_SAMPLE_INTERVALS,
        default=25,
    )
    include_heatmap = serializers.BooleanField(default=True)

    def validate_departure_time(self, value: str) -> datetime:
        cleaned = value.strip()
        if cleaned.endswith("Z"):
            cleaned = cleaned[:-1] + "+00:00"
        try:
            dt = datetime.fromisoformat(cleaned)
        except ValueError as exc:
            raise serializers.ValidationError(
                "Invalid ISO-8601 departure_time (e.g. 2026-12-25T08:00:00Z)."
            ) from exc
        if dt.tzinfo is None:
            dt = dt.replace(tzinfo=timezone.utc)
        return dt.astimezone(timezone.utc)
