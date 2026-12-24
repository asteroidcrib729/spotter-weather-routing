import type {
  AnalyzeRequestPayload,
  AnalyzeResponse,
  DemoCorridor,
  LocationPoint,
} from "../types";

const API_BASE = (import.meta.env.VITE_API_BASE_URL ?? "").replace(/\/$/, "");

// Client-side response cache so toggling 10/25/50 mi back and forth is instantaneous
const analysisCache = new Map<string, AnalyzeResponse>();

function makeCacheKey(payload: AnalyzeRequestPayload): string {
  const o =
    typeof payload.origin === "string"
      ? payload.origin
      : `${payload.origin.lat.toFixed(3)},${payload.origin.lon.toFixed(3)}`;
  const d =
    typeof payload.destination === "string"
      ? payload.destination
      : `${payload.destination.lat.toFixed(3)},${payload.destination.lon.toFixed(3)}`;
  return `${o}|${d}|${payload.departure_time}|${payload.load_weight_lb}|${payload.sample_interval_miles}`;
}

export async function fetchDemoCorridors(): Promise<DemoCorridor[]> {
  const res = await fetch(`${API_BASE}/api/corridors/`);
  if (!res.ok) throw new Error("Failed to load demo corridors.");
  const data = (await res.json()) as { corridors: DemoCorridor[] };
  return data.corridors;
}

export async function searchLocations(
  query: string,
  signal?: AbortSignal
): Promise<LocationPoint[]> {
  if (query.trim().length < 2) return [];
  const res = await fetch(
    `${API_BASE}/api/geocode/?q=${encodeURIComponent(query.trim())}&limit=5`,
    { signal }
  );
  if (!res.ok) return [];
  const data = (await res.json()) as { results: LocationPoint[] };
  return data.results ?? [];
}

export async function analyzeRoutes(
  payload: AnalyzeRequestPayload,
  signal?: AbortSignal
): Promise<AnalyzeResponse> {
  const key = makeCacheKey(payload);
  const cached = analysisCache.get(key);
  if (cached) return cached;

  const res = await fetch(`${API_BASE}/api/routes/analyze/`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(payload),
    signal,
  });

  const data = await res.json().catch(() => ({}));
  if (!res.ok) {
    throw new Error(
      (data as { error?: string }).error ||
        `Route analysis failed (HTTP ${res.status}).`
    );
  }

  const typed = data as AnalyzeResponse;
  if (analysisCache.size >= 24) {
    const oldestKey = analysisCache.keys().next().value;
    if (oldestKey) analysisCache.delete(oldestKey);
  }
  analysisCache.set(key, typed);
  return typed;
}
