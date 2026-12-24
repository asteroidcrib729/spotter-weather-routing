import { useEffect, useMemo, useRef, useState } from "react";
import maplibregl, { type GeoJSONSource } from "maplibre-gl";
import { Moon, Sun } from "lucide-react";
import type {
  AnalyzedRoute,
  HeatmapLayerMode,
  HeatmapMatrix,
  LocationPoint,
  RouteCheckpoint,
} from "../types";
import { RISK_COLORS, RISK_LABELS, formatEtaShort, formatUtcShort } from "../utils/format";
import { heatmapWeight } from "../utils/risk";

interface WeatherMapProps {
  origin: LocationPoint | null;
  destination: LocationPoint | null;
  routes: AnalyzedRoute[];
  selectedRouteId: string | null;
  heatmap: HeatmapMatrix | null;
  heatmapVisible: boolean;
  layerMode: HeatmapLayerMode;
  forecastHour: number;
  loadWeightLb: number;
  onSelectRoute: (routeId: string) => void;
}

const DARK_STYLE = "https://tiles.openfreemap.org/styles/dark";
const LIGHT_STYLE = "https://basemaps.cartocdn.com/gl/voyager-gl-style/style.json";

const HEATMAP_COLOR_RAMPS: Record<HeatmapLayerMode, maplibregl.ExpressionSpecification> = {
  risk: [
    "interpolate",
    ["linear"],
    ["heatmap-density"],
    0, "rgba(16,185,129,0)",
    0.12, "rgba(34,197,94,0.22)",
    0.34, "rgba(234,179,8,0.44)",
    0.58, "rgba(249,115,22,0.62)",
    0.80, "rgba(239,68,68,0.76)",
    1, "rgba(217,70,239,0.88)",
  ],
  wind: [
    "interpolate",
    ["linear"],
    ["heatmap-density"],
    0, "rgba(20,184,166,0)",
    0.20, "rgba(56,189,248,0.28)",
    0.48, "rgba(250,204,21,0.52)",
    0.75, "rgba(249,115,22,0.70)",
    1, "rgba(225,29,72,0.86)",
  ],
  rain: [
    "interpolate",
    ["linear"],
    ["heatmap-density"],
    0, "rgba(59,130,246,0)",
    0.16, "rgba(125,211,252,0.34)",
    0.46, "rgba(59,130,246,0.58)",
    0.76, "rgba(99,102,241,0.76)",
    1, "rgba(168,85,247,0.90)",
  ],
  snow: [
    "interpolate",
    ["linear"],
    ["heatmap-density"],
    0, "rgba(226,232,240,0)",
    0.16, "rgba(186,230,253,0.38)",
    0.46, "rgba(103,232,249,0.60)",
    0.76, "rgba(224,242,254,0.82)",
    1, "rgba(232,121,249,0.88)",
  ],
};

function buildPopupHtml(cp: RouteCheckpoint, routeName: string): string {
  const color = RISK_COLORS[cp.risk.level];
  const loadBadge = cp.risk.load_escalated
    ? `<div style="margin-top:8px;padding:6px 8px;border-radius:8px;background:rgba(217,70,239,0.16);border:1px solid rgba(217,70,239,0.4);font-size:11px;color:#f5d0fe;">
         <strong>Load Escalation:</strong> ${cp.risk.load_rule_applied ?? ""}
         <div style="opacity:0.8;margin-top:2px;">Base weather: ${RISK_LABELS[cp.risk.base_level]} → Adjusted: ${cp.risk.label}</div>
       </div>`
    : cp.risk.load_rule_applied
      ? `<div style="margin-top:8px;padding:5px 8px;border-radius:8px;background:rgba(239,68,68,0.15);border:1px solid rgba(239,68,68,0.35);font-size:11px;color:#fecaca;">
           ${cp.risk.load_rule_applied}
         </div>`
      : "";

  return `
    <div style="font-size:12px;line-height:1.45;">
      <div style="display:flex;align-items:center;justify-content:space-between;gap:8px;margin-bottom:6px;">
        <span style="font-weight:700;color:#fff;">Mile ${cp.mile_marker.toFixed(0)}</span>
        <span style="padding:2px 8px;border-radius:999px;font-size:10px;font-weight:700;background:${color}29;color:${color};border:1px solid ${color}66;">
          ${cp.risk.label.toUpperCase()}
        </span>
      </div>
      <div style="font-size:10px;color:#94a3b8;margin-bottom:8px;">${routeName}</div>
      <div style="display:grid;grid-template-columns:1fr 1fr;gap:4px 10px;font-size:11px;margin-bottom:8px;padding-bottom:8px;border-bottom:1px solid rgba(148,163,184,0.2);">
        <div><span style="color:#94a3b8;">ETA:</span> <strong style="color:#f8fafc;">${formatEtaShort(cp.eta_utc)}</strong></div>
        <div style="text-align:right;color:#64748b;">${formatUtcShort(cp.eta_utc)}</div>
      </div>
      <div style="display:grid;grid-template-columns:repeat(3,1fr);gap:6px;text-align:center;">
        <div style="background:rgba(30,41,59,0.85);padding:5px 4px;border-radius:8px;">
          <div style="font-size:9px;color:#94a3b8;text-transform:uppercase;">Wind</div>
          <div style="font-weight:700;color:#fff;font-size:12px;">${cp.weather.wind_mph.toFixed(1)}</div>
          <div style="font-size:9px;color:${RISK_COLORS[cp.risk.wind_level]};">${RISK_LABELS[cp.risk.wind_level]}</div>
        </div>
        <div style="background:rgba(30,41,59,0.85);padding:5px 4px;border-radius:8px;">
          <div style="font-size:9px;color:#94a3b8;text-transform:uppercase;">Rain</div>
          <div style="font-weight:700;color:#fff;font-size:12px;">${cp.weather.rain_in_hr.toFixed(2)}</div>
          <div style="font-size:9px;color:${RISK_COLORS[cp.risk.rain_level]};">${RISK_LABELS[cp.risk.rain_level]}</div>
        </div>
        <div style="background:rgba(30,41,59,0.85);padding:5px 4px;border-radius:8px;">
          <div style="font-size:9px;color:#94a3b8;text-transform:uppercase;">Snow</div>
          <div style="font-weight:700;color:#fff;font-size:12px;">${cp.weather.snow_in_hr.toFixed(2)}</div>
          <div style="font-size:9px;color:${RISK_COLORS[cp.risk.snow_level]};">${RISK_LABELS[cp.risk.snow_level]}</div>
        </div>
      </div>
      ${loadBadge}
    </div>
  `;
}

export function WeatherMap({
  origin,
  destination,
  routes,
  selectedRouteId,
  heatmap,
  heatmapVisible,
  layerMode,
  forecastHour,
  loadWeightLb,
  onSelectRoute,
}: WeatherMapProps) {
  const containerRef = useRef<HTMLDivElement>(null);
  const mapRef = useRef<maplibregl.Map | null>(null);
  const markersRef = useRef<maplibregl.Marker[]>([]);
  const popupRef = useRef<maplibregl.Popup | null>(null);
  const [darkBasemap, setDarkBasemap] = useState(true);
  const [styleReadyTick, setStyleReadyTick] = useState(0);
  const onSelectRouteRef = useRef(onSelectRoute);
  onSelectRouteRef.current = onSelectRoute;

  const heatmapGeoJson = useMemo<GeoJSON.FeatureCollection>(() => {
    if (!heatmap || !heatmap.points.length) {
      return { type: "FeatureCollection", features: [] };
    }
    const h = Math.max(0, Math.min(48, Math.round(forecastHour)));
    const features: GeoJSON.Feature[] = [];
    for (let i = 0; i < heatmap.points.length; i++) {
      const [lat, lon] = heatmap.points[i];
      const wind = heatmap.wind[i]?.[h] ?? 0;
      const rain = heatmap.rain[i]?.[h] ?? 0;
      const snow = heatmap.snow[i]?.[h] ?? 0;
      const weight = heatmapWeight(layerMode, wind, rain, snow, loadWeightLb);
      if (weight <= 0.01) continue;
      features.push({
        type: "Feature",
        properties: { weight },
        geometry: { type: "Point", coordinates: [lon, lat] },
      });
    }
    return { type: "FeatureCollection", features };
  }, [heatmap, forecastHour, layerMode, loadWeightLb]);

  const routesGeoJson = useMemo<GeoJSON.FeatureCollection>(() => {
    const ordered = [...routes].sort((a, b) => {
      const aActive = a.id === selectedRouteId ? 2 : a.is_recommended ? 1 : 0;
      const bActive = b.id === selectedRouteId ? 2 : b.is_recommended ? 1 : 0;
      return aActive - bActive;
    });
    return {
      type: "FeatureCollection",
      features: ordered.map((r) => ({
        type: "Feature",
        properties: {
          id: r.id,
          name: r.name,
          isRecommended: r.is_recommended ? 1 : 0,
          isSelected: r.id === selectedRouteId ? 1 : 0,
          worstColor: RISK_COLORS[r.summary.worst_level],
          rank: r.rank,
        },
        geometry: r.geometry,
      })),
    };
  }, [routes, selectedRouteId]);

  const checkpointsGeoJson = useMemo<GeoJSON.FeatureCollection>(() => {
    const features: GeoJSON.Feature[] = [];
    for (const route of routes) {
      const isSelected = route.id === selectedRouteId;
      for (const cp of route.checkpoints) {
        features.push({
          type: "Feature",
          properties: {
            routeId: route.id,
            routeName: route.name,
            isSelected: isSelected ? 1 : 0,
            color: RISK_COLORS[cp.risk.level],
            loadEscalated: cp.risk.load_escalated ? 1 : 0,
            payload: JSON.stringify(cp),
          },
          geometry: { type: "Point", coordinates: [cp.lon, cp.lat] },
        });
      }
    }
    return { type: "FeatureCollection", features };
  }, [routes, selectedRouteId]);

  // Initialize MapLibre map once
  useEffect(() => {
    if (!containerRef.current || mapRef.current) return;

    const map = new maplibregl.Map({
      container: containerRef.current,
      style: darkBasemap ? DARK_STYLE : LIGHT_STYLE,
      center: [-96.5, 39.2],
      zoom: 4.1,
      attributionControl: { compact: true },
    });

    map.addControl(new maplibregl.NavigationControl({ showCompass: true }), "top-right");

    const ensureLayers = () => {
      if (!map.getSource("heatmap-src")) {
        map.addSource("heatmap-src", {
          type: "geojson",
          data: { type: "FeatureCollection", features: [] },
        });
      }
      if (!map.getSource("routes-src")) {
        map.addSource("routes-src", {
          type: "geojson",
          data: { type: "FeatureCollection", features: [] },
        });
      }
      if (!map.getSource("checkpoints-src")) {
        map.addSource("checkpoints-src", {
          type: "geojson",
          data: { type: "FeatureCollection", features: [] },
        });
      }

      if (!map.getLayer("weather-heatmap")) {
        map.addLayer({
          id: "weather-heatmap",
          type: "heatmap",
          source: "heatmap-src",
          paint: {
            "heatmap-weight": ["get", "weight"],
            "heatmap-intensity": ["interpolate", ["linear"], ["zoom"], 3, 1.15, 6, 1.45, 9, 1.75],
            "heatmap-radius": ["interpolate", ["linear"], ["zoom"], 3, 62, 5, 112, 7, 152, 9, 195],
            "heatmap-opacity": 0.72,
            "heatmap-color": HEATMAP_COLOR_RAMPS.risk,
          },
        });
      }

      if (!map.getLayer("routes-casing")) {
        map.addLayer({
          id: "routes-casing",
          type: "line",
          source: "routes-src",
          layout: { "line-join": "round", "line-cap": "round" },
          paint: {
            "line-color": "#020617",
            "line-width": [
              "case",
              ["==", ["get", "isSelected"], 1],
              9,
              ["==", ["get", "isRecommended"], 1],
              8,
              5.5,
            ],
            "line-opacity": [
              "case",
              ["==", ["get", "isSelected"], 1],
              0.9,
              0.55,
            ],
          },
        });
      }

      if (!map.getLayer("routes-line")) {
        map.addLayer({
          id: "routes-line",
          type: "line",
          source: "routes-src",
          layout: { "line-join": "round", "line-cap": "round" },
          paint: {
            "line-color": [
              "case",
              ["==", ["get", "isRecommended"], 1],
              "#14b8a6",
              ["==", ["get", "isSelected"], 1],
              "#38bdf8",
              "#94a3b8",
            ],
            "line-width": [
              "case",
              ["==", ["get", "isSelected"], 1],
              5.5,
              ["==", ["get", "isRecommended"], 1],
              4.5,
              3,
            ],
            "line-opacity": [
              "case",
              ["==", ["get", "isSelected"], 1],
              1,
              ["==", ["get", "isRecommended"], 1],
              0.9,
              0.68,
            ],
          },
        });
      }

      if (!map.getLayer("checkpoints-layer")) {
        map.addLayer({
          id: "checkpoints-layer",
          type: "circle",
          source: "checkpoints-src",
          paint: {
            "circle-radius": [
              "case",
              ["==", ["get", "loadEscalated"], 1],
              7,
              ["==", ["get", "isSelected"], 1],
              5,
              3.5,
            ],
            "circle-color": ["get", "color"],
            "circle-stroke-width": [
              "case",
              ["==", ["get", "loadEscalated"], 1],
              2.5,
              1.25,
            ],
            "circle-stroke-color": [
              "case",
              ["==", ["get", "loadEscalated"], 1],
              "#fdf4ff",
              "#0f172a",
            ],
            "circle-opacity": [
              "case",
              ["==", ["get", "isSelected"], 1],
              0.98,
              0.72,
            ],
          },
        });
      }

      setStyleReadyTick((t) => t + 1);
    };

    map.on("styleimagemissing", (e) => {
      if (!map.hasImage(e.id)) {
        map.addImage(e.id, { width: 1, height: 1, data: new Uint8Array([0, 0, 0, 0]) });
      }
    });

    map.on("style.load", ensureLayers);

    map.on("click", "routes-line", (e) => {
      const id = e.features?.[0]?.properties?.id;
      if (typeof id === "string") onSelectRouteRef.current(id);
    });

    map.on("click", "checkpoints-layer", (e) => {
      const feat = e.features?.[0];
      if (!feat || feat.geometry.type !== "Point") return;
      const routeName = String(feat.properties?.routeName ?? "Route");
      const raw = feat.properties?.payload;
      if (typeof raw !== "string") return;
      const cp = JSON.parse(raw) as RouteCheckpoint;

      popupRef.current?.remove();
      popupRef.current = new maplibregl.Popup({
        className: "spotter-popup",
        offset: 10,
        maxWidth: "300px",
      })
        .setLngLat(feat.geometry.coordinates as [number, number])
        .setHTML(buildPopupHtml(cp, routeName))
        .addTo(map);
    });

    for (const layerId of ["routes-line", "checkpoints-layer"]) {
      map.on("mouseenter", layerId, () => {
        map.getCanvas().style.cursor = "pointer";
      });
      map.on("mouseleave", layerId, () => {
        map.getCanvas().style.cursor = "";
      });
    }

    mapRef.current = map;
    return () => {
      popupRef.current?.remove();
      markersRef.current.forEach((m) => m.remove());
      map.remove();
      mapRef.current = null;
    };
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, []);

  // Switch basemap cleanly without losing state
  const firstStyleRef = useRef(true);
  useEffect(() => {
    if (firstStyleRef.current) {
      firstStyleRef.current = false;
      return;
    }
    const map = mapRef.current;
    if (!map) return;
    map.setStyle(darkBasemap ? DARK_STYLE : LIGHT_STYLE);
  }, [darkBasemap]);

  // Update heatmap GeoJSON smoothly via requestAnimationFrame
  useEffect(() => {
    const map = mapRef.current;
    if (!map) return;
    const raf = requestAnimationFrame(() => {
      const src = map.getSource("heatmap-src") as GeoJSONSource | undefined;
      if (src) src.setData(heatmapGeoJson);
      if (map.getLayer("weather-heatmap")) {
        map.setLayoutProperty(
          "weather-heatmap",
          "visibility",
          heatmapVisible ? "visible" : "none"
        );
        map.setPaintProperty("weather-heatmap", "heatmap-color", HEATMAP_COLOR_RAMPS[layerMode]);
      }
    });
    return () => cancelAnimationFrame(raf);
  }, [heatmapGeoJson, heatmapVisible, layerMode, styleReadyTick]);

  // Update route lines & checkpoints
  useEffect(() => {
    const map = mapRef.current;
    if (!map) return;
    const rSrc = map.getSource("routes-src") as GeoJSONSource | undefined;
    const cSrc = map.getSource("checkpoints-src") as GeoJSONSource | undefined;
    if (rSrc) rSrc.setData(routesGeoJson);
    if (cSrc) cSrc.setData(checkpointsGeoJson);
  }, [routesGeoJson, checkpointsGeoJson, styleReadyTick]);

  // Origin & Destination markers + fitBounds on new routes
  const lastFitKeyRef = useRef<string>("");
  useEffect(() => {
    const map = mapRef.current;
    if (!map) return;

    markersRef.current.forEach((m) => m.remove());
    markersRef.current = [];

    const makePin = (label: string, bg: string) => {
      const el = document.createElement("div");
      el.className = "flex h-7 w-7 items-center justify-center rounded-full border-2 border-white text-xs font-extrabold text-white shadow-lg";
      el.style.background = bg;
      el.textContent = label;
      return el;
    };

    if (origin) {
      markersRef.current.push(
        new maplibregl.Marker({ element: makePin("A", "#10b981") })
          .setLngLat([origin.lon, origin.lat])
          .addTo(map)
      );
    }
    if (destination) {
      markersRef.current.push(
        new maplibregl.Marker({ element: makePin("B", "#f43f5e") })
          .setLngLat([destination.lon, destination.lat])
          .addTo(map)
      );
    }

    if (routes.length > 0) {
      const firstCoords = routes[0].geometry.coordinates;
      const startPt = firstCoords[0];
      const endPt = firstCoords[firstCoords.length - 1];
      const fitKey = `${startPt?.[0]},${startPt?.[1]}->${endPt?.[0]},${endPt?.[1]}`;
      if (fitKey !== lastFitKeyRef.current) {
        lastFitKeyRef.current = fitKey;
        const bounds = new maplibregl.LngLatBounds();
        for (const r of routes) {
          for (const coord of r.geometry.coordinates) {
            bounds.extend(coord);
          }
        }
        map.fitBounds(bounds, {
          padding: { top: 70, right: 70, bottom: 160, left: 70 },
          duration: 750,
          maxZoom: 10,
        });
      }
    }
  }, [origin, destination, routes]);

  return (
    <div className="relative h-full w-full">
      <div ref={containerRef} className="h-full w-full" />

      <button
        type="button"
        onClick={() => setDarkBasemap((d) => !d)}
        title={darkBasemap ? "Switch to light basemap" : "Switch to dark basemap"}
        className="absolute right-2.5 top-[116px] z-10 flex h-[29px] w-[29px] items-center justify-center rounded-[4px] border border-slate-700/80 bg-slate-900/90 text-slate-200 shadow transition hover:bg-slate-800 hover:text-teal-300"
      >
        {darkBasemap ? <Sun className="h-3.5 w-3.5" /> : <Moon className="h-3.5 w-3.5" />}
      </button>
    </div>
  );
}
