from __future__ import annotations

RISK_LEVELS = ("low", "moderate", "high", "severe", "no_travel")

RISK_LABELS = {
    "low": "Low",
    "moderate": "Moderate",
    "high": "High",
    "severe": "Severe",
    "no_travel": "No Travel",
}

RISK_SCORES = {
    "low": 1,
    "moderate": 2,
    "high": 3,
    "severe": 4,
    "no_travel": 5,
}

VALID_SAMPLE_INTERVALS = (10, 25, 50)

# Load-weight rule thresholds (lb)
LOAD_NO_TRAVEL_WIND_MIN = 45.0
LOAD_NO_TRAVEL_WEIGHT_GT = 30_000.0
LOAD_SEVERE_WIND_MIN = 35.0
LOAD_SEVERE_WEIGHT_GT = 40_000.0
WIND_UNIVERSAL_NO_TRAVEL_MIN = 55.0

EARTH_RADIUS_MILES = 3958.7613
METERS_PER_MILE = 1609.344

HEATMAP_HOURS = 49  # inclusive 0..48 hours

# Curated US freight corridors for instant demos and offline autocomplete fallback
DEMO_CORRIDORS = [
    {
        "id": "chicago-denver",
        "label": "Chicago, IL → Denver, CO",
        "description": "High-plains wind corridor (~1,000 mi)",
        "origin": {"label": "Chicago, IL", "lat": 41.8781, "lon": -87.6298},
        "destination": {"label": "Denver, CO", "lat": 39.7392, "lon": -104.9903},
        "recommended_interval": 50,
    },
    {
        "id": "dallas-memphis",
        "label": "Dallas, TX → Memphis, TN",
        "description": "I-30 / I-40 southern freight lane (~450 mi)",
        "origin": {"label": "Dallas, TX", "lat": 32.7767, "lon": -96.7970},
        "destination": {"label": "Memphis, TN", "lat": 35.1495, "lon": -90.0490},
        "recommended_interval": 25,
    },
    {
        "id": "seattle-slc",
        "label": "Seattle, WA → Salt Lake City, UT",
        "description": "Mountain pass winter & snow corridor (~840 mi)",
        "origin": {"label": "Seattle, WA", "lat": 47.6062, "lon": -122.3321},
        "destination": {"label": "Salt Lake City, UT", "lat": 40.7608, "lon": -111.8910},
        "recommended_interval": 50,
    },
    {
        "id": "chicago-detroit",
        "label": "Chicago, IL → Detroit, MI",
        "description": "Midwest short-haul lake-effect lane (~280 mi)",
        "origin": {"label": "Chicago, IL", "lat": 41.8781, "lon": -87.6298},
        "destination": {"label": "Detroit, MI", "lat": 42.3314, "lon": -83.0458},
        "recommended_interval": 10,
    },
]

FALLBACK_LOCATIONS = [
    {"label": "Chicago, IL, USA", "lat": 41.8781, "lon": -87.6298},
    {"label": "Denver, CO, USA", "lat": 39.7392, "lon": -104.9903},
    {"label": "Dallas, TX, USA", "lat": 32.7767, "lon": -96.7970},
    {"label": "Memphis, TN, USA", "lat": 35.1495, "lon": -90.0490},
    {"label": "Seattle, WA, USA", "lat": 47.6062, "lon": -122.3321},
    {"label": "Salt Lake City, UT, USA", "lat": 40.7608, "lon": -111.8910},
    {"label": "Detroit, MI, USA", "lat": 42.3314, "lon": -83.0458},
    {"label": "Atlanta, GA, USA", "lat": 33.7490, "lon": -84.3880},
    {"label": "Los Angeles, CA, USA", "lat": 34.0522, "lon": -118.2437},
    {"label": "Houston, TX, USA", "lat": 29.7604, "lon": -95.3698},
    {"label": "Phoenix, AZ, USA", "lat": 33.4484, "lon": -112.0740},
    {"label": "Kansas City, MO, USA", "lat": 39.0997, "lon": -94.5786},
    {"label": "Minneapolis, MN, USA", "lat": 44.9778, "lon": -93.2650},
    {"label": "Omaha, NE, USA", "lat": 41.2565, "lon": -95.9345},
    {"label": "Cheyenne, WY, USA", "lat": 41.1400, "lon": -104.8202},
    {"label": "Indianapolis, IN, USA", "lat": 39.7684, "lon": -86.1581},
    {"label": "Columbus, OH, USA", "lat": 39.9612, "lon": -82.9988},
    {"label": "New York, NY, USA", "lat": 40.7128, "lon": -74.0060},
    {"label": "Miami, FL, USA", "lat": 25.7617, "lon": -80.1918},
    {"label": "Portland, OR, USA", "lat": 45.5152, "lon": -122.6784},
]
