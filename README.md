# Spotter — Weather-Aware Truck Routing

**Live Demo:** [https://spotter-weather-routing-gold.vercel.app](https://spotter-weather-routing-gold.vercel.app) *(public, zero login required)*

A full-stack **React + Django** web application that helps truck drivers and dispatchers choose the safest drivable route based on **ETA-matched hourly weather forecasts**, **truck load weight rules**, and **travel time**.

Built for the **Spotter Labs Full Stack Developer** technical assessment.

---

## Key Features

- **3 Distinct Route Options:** Queries OSRM (`alternatives=3`) and falls back to perpendicular detour waypoints when road topology yields fewer than 3 unique routes, deduplicating by quantile separation.
- **ETA-Matched Weather Sampling (`10 / 25 / 50 mi`):** Samples checkpoints at the user's selected interval along each route, computes proportional ETA from departure time, and batches **Open-Meteo** hourly forecast queries (`wind_speed_10m`, `rain`, `snowfall` in `mph` / `in/hr`).
- **Exact Risk & Load-Weight Rules:** Applies continuous gap-free severity intervals plus load-weight wind escalations (`≥55 mph`, `45–54 mph + >30,000 lb`, `35–44 mph + >40,000 lb`). Surfaces both **base weather tier** and **load-adjusted tier** on every checkpoint.
- **Deterministic Route Recommendation:** Ranks routes by (0) fewest **No Travel** miles (safety gate), then (1) fewest **Severe** miles, (2) fewest **High** miles, (3) lowest distance-weighted **average risk**, and (4) shortest **travel time**, with a human-readable explanation of why the winner was chosen.
- **Interactive WebGL Map & Smooth `0–48h` Heatmap:** Built with **MapLibre GL JS** (GPU-accelerated heatmap layer). Preloads a compact `35-point × 49-hour` corridor matrix of raw `(wind, rain, snow)` readings so scrubbing the `0–48h` forecast slider, switching layers (`Risk / Wind / Rain / Snow`), playing the animation, or adjusting load weight runs at **60fps with zero extra API calls**.
- **Load-Escalation Transparency:** Checkpoints escalated by load weight display a highlighted ring on the map and show the exact rule triggered inside the click popup.

---

## Risk Classification & Assumptions

### Weather Thresholds (worst severity across Wind, Rain, Snow)

| Condition | Low (1) | Moderate (2) | High (3) | Severe (4) | No Travel (5) |
| --- | --- | --- | --- | --- | --- |
| **Wind (mph)** | `<25` | `25 – <35` | `35 – <45` | `45 – <55` | `≥55` |
| **Rain (in/hr)** | `<0.10` | `0.10 – <0.25` | `0.25 – <0.50` | `0.50 – 1.00` | `>1.00` |
| **Snow (in/hr)** | `<0.5` | `0.5 – <1.0` | `1.0 – <2.0` | `2.0 – 3.0` | `>3.0` |

> **Boundary assumption:** Half-open intervals (`25–<35`, `35–<45`, `45–<55`, etc.) prevent fractional forecast values like `34.6 mph` from falling into integer gaps between `34` and `35`.

### Load-Weight Rules
- Wind **≥55 mph** → **No Travel** for any load
- Wind **45–54 mph** (`[45, 55)`) **and** load **>30,000 lb** → **No Travel**
- Wind **35–44 mph** (`[35, 45)`) **and** load **>40,000 lb** → **Severe**
- Escalations never downgrade a higher hazard caused by rain or snow.

### Segment Mile Rollup & Recommendation Gate
- Each checkpoint `i` owns the segment `[mile_i, mile_{i+1}]` so the stacked severity bar and `miles_by_level` sum exactly to total route distance.
- `avg_risk_score` is distance-weighted across segments (`Low=1 … No Travel=5`).
- `no_travel_miles` is evaluated **before** `severe_miles` as a safety disqualification gate. If all 3 routes hit **No Travel**, the least severe route is still surfaced alongside an explicit warning alert.

---

## Architecture & Mono-Deployment

```text
spotter-weather-routing/
├── vercel.json               # Mono-deployment via Vercel Services (Vite SPA + Django WSGI)
├── Dockerfile                # Portable single-container fallback (Vite -> WhiteNoise + Gunicorn)
├── backend/
│   ├── spotter_api/          # Django settings, WSGI entrypoint, URL routing
│   ├── routing/
│   │   ├── views.py          # /api/health/, /api/corridors/, /api/geocode/, /api/routes/analyze/
│   │   ├── serializers.py    # Strict input validation & ISO-8601 UTC normalization
│   │   └── services/         # geometry, risk, recommender, osrm, weather, geocoding, heatmap
│   └── tests/                # 48 pytest unit & API tests
└── frontend/
    └── src/
        ├── api/client.ts     # Typed API client + in-memory response cache + AbortController
        ├── utils/risk.ts     # Client-side risk scoring for instant 0–48h heatmap scrubbing
        └── components/       # Sidebar, WeatherMap (MapLibre GL), ForecastSlider, RulesModal
```

### External Zero-Key APIs
- **Routing:** [OSRM](https://project-osrm.org/) public driving API (`alternatives=3` + detour fallback)
- **Weather:** [Open-Meteo](https://open-meteo.com/) batched `/v1/forecast` (`wind_speed_unit=mph`, `precipitation_unit=inch`)
- **Geocoding:** [Nominatim](https://nominatim.openstreetmap.org/) with [Photon](https://photon.komoot.io/) and local US freight-hub fallbacks
- **Basemap:** [CARTO Dark Matter / Positron GL](https://carto.com/basemaps/) vector styles via MapLibre GL JS

No API keys are required, so reviewers can run and test immediately with zero credential setup.

### Hosting Choice (Mono-Deployment)
- **Primary:** **Vercel Services** (Beta) — serves both the compiled Vite SPA (`/`) and Django WSGI API (`/api/*`) from **one project and one public origin**, avoiding Render free-tier cold-sleep timeouts and eliminating CORS complexity. Because the app is stateless (no database required), Vercel Functions (`Python 3.14`, Fluid Compute) run cleanly.
- **Portable Alternative:** Run the included root `Dockerfile` on Render, Railway, Fly.io, or local Docker.

---

## Local Development

### 1. Backend (Django)
```bash
cd backend
python -m venv .venv
# Windows: .venv\Scripts\activate   |   macOS/Linux: source .venv/bin/activate
pip install -r requirements.txt
python manage.py runserver 8000
```

### 2. Frontend (React + Vite)
```bash
cd frontend
npm install
npm run dev
```
Open `http://localhost:5173`. Vite proxies `/api/*` directly to Django at `http://127.0.0.1:8000`.

### 3. Run Tests
```bash
cd backend
pytest
```
All **48 unit & API tests** cover wind/rain/snow boundaries, load escalation rules, `10/25/50 mi` ETA alignment, route separation, tie-breaking order, safety warnings, and mocked end-to-end API behavior.

---

## Docker (Single Container)
```bash
docker build -t spotter-weather-routing .
docker run -p 8000:8000 spotter-weather-routing
```
Open `http://localhost:8000`.
