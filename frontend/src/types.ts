export type RiskLevel = "low" | "moderate" | "high" | "severe" | "no_travel";

export type SampleInterval = 10 | 25 | 50;

export type HeatmapLayerMode = "risk" | "wind" | "rain" | "snow";

export interface LocationPoint {
  label: string;
  lat: number;
  lon: number;
}

export interface DemoCorridor {
  id: string;
  label: string;
  description: string;
  origin: LocationPoint;
  destination: LocationPoint;
  recommended_interval: SampleInterval;
}

export interface CheckpointWeather {
  wind_mph: number;
  rain_in_hr: number;
  snow_in_hr: number;
  forecast_time_utc: string;
  out_of_range: boolean;
}

export interface CheckpointRisk {
  level: RiskLevel;
  label: string;
  score: number;
  base_level: RiskLevel;
  wind_level: RiskLevel;
  rain_level: RiskLevel;
  snow_level: RiskLevel;
  load_escalated: boolean;
  load_rule_applied: string | null;
  primary_hazard: "wind" | "rain" | "snow" | "clear";
}

export interface RouteCheckpoint {
  index: number;
  lat: number;
  lon: number;
  mile_marker: number;
  segment_miles: number;
  eta_minutes: number;
  eta_utc: string;
  weather: CheckpointWeather;
  risk: CheckpointRisk;
}

export interface RouteSummary {
  miles_by_level: Record<RiskLevel, number>;
  avg_risk_score: number;
  worst_level: RiskLevel;
  worst_label: string;
  max_wind_mph: number;
  max_rain_in_hr: number;
  max_snow_in_hr: number;
  load_escalated_checkpoints: number;
  no_travel_miles: number;
  severe_miles: number;
  high_miles: number;
}

export interface AnalyzedRoute {
  id: string;
  name: string;
  distance_miles: number;
  duration_minutes: number;
  arrival_utc: string;
  rank: number;
  is_recommended: boolean;
  recommendation_reason: string;
  geometry: {
    type: "LineString";
    coordinates: [number, number][];
  };
  checkpoints: RouteCheckpoint[];
  summary: RouteSummary;
}

export interface HeatmapMatrix {
  origin_time_utc: string;
  hours: number[];
  points: [number, number][]; // [lat, lon]
  wind: number[][];
  rain: number[][];
  snow: number[][];
  error?: string;
}

export interface RecommendationInfo {
  recommended_route_id: string;
  recommended_route_name: string;
  reason: string;
  has_no_travel_warning: boolean;
  warning_message: string | null;
  ordered_route_ids: string[];
}

export interface AnalyzeResponse {
  trip: {
    origin: LocationPoint;
    destination: LocationPoint;
    departure_utc: string;
    load_weight_lb: number;
    sample_interval_miles: SampleInterval;
  };
  recommendation: RecommendationInfo;
  routes: AnalyzedRoute[];
  heatmap: HeatmapMatrix | null;
  meta: {
    route_count: number;
    routing_provider: string;
    weather_provider: string;
    geocoding_provider: string;
  };
}

export interface AnalyzeRequestPayload {
  origin: LocationPoint | string;
  destination: LocationPoint | string;
  departure_time: string;
  load_weight_lb: number;
  sample_interval_miles: SampleInterval;
  include_heatmap?: boolean;
}
