import type { HeatmapLayerMode, RiskLevel } from "../types";

const SCORE_MAP: Record<RiskLevel, number> = {
  low: 1,
  moderate: 2,
  high: 3,
  severe: 4,
  no_travel: 5,
};

export function classifyWind(windMph: number): RiskLevel {
  if (windMph >= 55) return "no_travel";
  if (windMph >= 45) return "severe";
  if (windMph >= 35) return "high";
  if (windMph >= 25) return "moderate";
  return "low";
}

export function classifyRain(rainInHr: number): RiskLevel {
  if (rainInHr > 1.0) return "no_travel";
  if (rainInHr >= 0.5) return "severe";
  if (rainInHr >= 0.25) return "high";
  if (rainInHr >= 0.1) return "moderate";
  return "low";
}

export function classifySnow(snowInHr: number): RiskLevel {
  if (snowInHr > 3.0) return "no_travel";
  if (snowInHr >= 2.0) return "severe";
  if (snowInHr >= 1.0) return "high";
  if (snowInHr >= 0.5) return "moderate";
  return "low";
}

export function evaluateRiskScore(
  windMph: number,
  rainInHr: number,
  snowInHr: number,
  loadWeightLb: number
): number {
  let score = Math.max(
    SCORE_MAP[classifyWind(windMph)],
    SCORE_MAP[classifyRain(rainInHr)],
    SCORE_MAP[classifySnow(snowInHr)]
  );
  if (windMph >= 55) {
    score = 5;
  } else if (windMph >= 45 && loadWeightLb > 30_000) {
    score = Math.max(score, 5);
  } else if (windMph >= 35 && loadWeightLb > 40_000) {
    score = Math.max(score, 4);
  }
  return score;
}

/**
 * Normalize a corridor weather reading to [0, 1] for smooth WebGL heatmap rendering.
 * Combined risk maps Low (1) -> subtle 0.14 so calm corridors still show soft coverage,
 * scaling cleanly up to No Travel (5) -> 1.0.
 */
export function heatmapWeight(
  mode: HeatmapLayerMode,
  windMph: number,
  rainInHr: number,
  snowInHr: number,
  loadWeightLb: number
): number {
  switch (mode) {
    case "wind":
      return Math.min(1, Math.max(0.05, windMph / 55));
    case "rain":
      return rainInHr <= 0 ? 0 : Math.min(1, Math.max(0.15, rainInHr / 1.0));
    case "snow":
      return snowInHr <= 0 ? 0 : Math.min(1, Math.max(0.15, snowInHr / 3.0));
    case "risk":
    default: {
      const score = evaluateRiskScore(windMph, rainInHr, snowInHr, loadWeightLb);
      // Add mild continuous wind contribution inside low/moderate so slider motion stays visually dynamic
      const subWind = Math.min(0.12, (windMph / 55) * 0.12);
      const base = [0.0, 0.14, 0.42, 0.68, 0.88, 1.0][score] ?? 0.14;
      return Math.min(1, base + (score < 4 ? subWind : 0));
    }
  }
}
