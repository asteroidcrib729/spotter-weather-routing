import {
  AlertTriangle,
  Award,
  Clock,
  Info,
  Loader2,
  Navigation,
  Route,
  Scale,
  Wind,
} from "lucide-react";
import type {
  AnalyzeResponse,
  DemoCorridor,
  LocationPoint,
  RiskLevel,
  SampleInterval,
} from "../types";
import { RISK_BG_CLASSES, RISK_COLORS, formatDuration, formatEtaShort } from "../utils/format";
import { LocationAutocomplete } from "./LocationAutocomplete";

interface SidebarProps {
  origin: LocationPoint | null;
  originText: string;
  destination: LocationPoint | null;
  destinationText: string;
  departureLocal: string;
  loadWeightLb: number;
  sampleInterval: SampleInterval;
  corridors: DemoCorridor[];
  loading: boolean;
  error: string | null;
  result: AnalyzeResponse | null;
  selectedRouteId: string | null;
  onOriginTextChange: (t: string) => void;
  onOriginSelect: (l: LocationPoint | null) => void;
  onDestinationTextChange: (t: string) => void;
  onDestinationSelect: (l: LocationPoint | null) => void;
  onDepartureChange: (v: string) => void;
  onLoadWeightChange: (w: number) => void;
  onIntervalChange: (i: SampleInterval) => void;
  onPickCorridor: (c: DemoCorridor) => void;
  onAnalyze: () => void;
  onSelectRoute: (routeId: string) => void;
  onOpenRules: () => void;
}

const LOAD_PRESETS = [
  { label: "18k", value: 18_000, title: "Standard light load (<30k lb)" },
  { label: "35k", value: 35_000, title: "Triggers 45–54 mph No Travel rule (>30k lb)" },
  { label: "45k", value: 45_000, title: "Triggers 35–44 mph Severe rule (>40k lb)" },
];

const LEVEL_ORDER: RiskLevel[] = ["low", "moderate", "high", "severe", "no_travel"];

export function Sidebar({
  origin,
  originText,
  destination,
  destinationText,
  departureLocal,
  loadWeightLb,
  sampleInterval,
  corridors,
  loading,
  error,
  result,
  selectedRouteId,
  onOriginTextChange,
  onOriginSelect,
  onDestinationTextChange,
  onDestinationSelect,
  onDepartureChange,
  onLoadWeightChange,
  onIntervalChange,
  onPickCorridor,
  onAnalyze,
  onSelectRoute,
  onOpenRules,
}: SidebarProps) {
  const loadRuleHint =
    loadWeightLb > 40_000
      ? "Active: 35–44 mph → Severe & 45–54 mph → No Travel"
      : loadWeightLb > 30_000
        ? "Active: 45–54 mph → No Travel"
        : "Base wind rule: ≥55 mph → No Travel";

  const weightChangedFromResult =
    result !== null && Math.round(result.trip.load_weight_lb) !== Math.round(loadWeightLb);

  return (
    <aside className="flex h-full w-full flex-col border-r border-slate-800 bg-slate-950/95 md:w-[390px] lg:w-[410px]">
      {/* Brand Header */}
      <div className="flex items-center justify-between border-b border-slate-800/90 px-4 py-3">
        <div className="flex items-center gap-2.5">
          <div className="flex h-8 w-8 items-center justify-center rounded-lg bg-[#072b35] ring-1 ring-teal-500/30">
            <svg viewBox="0 0 32 32" className="h-6 w-6">
              <circle cx="9.5" cy="14" r="3.2" fill="#ff5a6e" />
              <circle cx="16.5" cy="19.5" r="3.6" fill="#14b8a6" />
              <circle cx="23.5" cy="19.5" r="3.2" fill="#e2e8f0" />
            </svg>
          </div>
          <div>
            <h1 className="text-sm font-bold tracking-tight text-white">
              spotter <span className="font-normal text-slate-400">| Weather Routing</span>
            </h1>
            <p className="text-[10px] text-slate-500">ETA-matched freight risk & corridor forecast</p>
          </div>
        </div>
        <button
          type="button"
          onClick={onOpenRules}
          className="flex items-center gap-1 rounded-lg border border-slate-700/80 bg-slate-900 px-2.5 py-1 text-[11px] font-medium text-slate-300 transition hover:border-teal-500/50 hover:text-teal-300"
        >
          <Info className="h-3.5 w-3.5" />
          Rules
        </button>
      </div>

      {/* Scrollable Body */}
      <div className="sidebar-scroll flex-1 overflow-y-auto px-3.5 py-2.5">
        {/* Input Form */}
        <form
          onSubmit={(e) => {
            e.preventDefault();
            onAnalyze();
          }}
          className="space-y-2"
        >
          <LocationAutocomplete
            id="origin-input"
            label="Origin"
            placeholder="e.g., Chicago, IL"
            value={origin}
            text={originText}
            accentColor="emerald"
            onTextChange={onOriginTextChange}
            onSelect={onOriginSelect}
          />

          <LocationAutocomplete
            id="destination-input"
            label="Destination"
            placeholder="e.g., Denver, CO"
            value={destination}
            text={destinationText}
            accentColor="rose"
            onTextChange={onDestinationTextChange}
            onSelect={onDestinationSelect}
          />

          <div className="grid grid-cols-1 gap-3 sm:grid-cols-2 md:grid-cols-1">
            <div>
              <label
                htmlFor="departure-input"
                className="mb-1 flex items-center gap-1.5 text-[11px] font-semibold uppercase tracking-wider text-slate-400"
              >
                <Clock className="h-3 w-3 text-teal-400" />
                Departure Date / Time
              </label>
              <input
                id="departure-input"
                type="datetime-local"
                value={departureLocal}
                onChange={(e) => onDepartureChange(e.target.value)}
                className="w-full rounded-lg border border-slate-700/80 bg-slate-900/90 px-3 py-2 text-sm text-slate-100 transition focus:border-teal-400 focus:outline-none focus:ring-2 focus:ring-teal-500/25 [color-scheme:dark]"
              />
            </div>
          </div>

          {/* Load Weight */}
          <div>
            <div className="mb-1 flex items-center justify-between">
              <label
                htmlFor="weight-input"
                className="flex items-center gap-1.5 text-[11px] font-semibold uppercase tracking-wider text-slate-400"
              >
                <Scale className="h-3 w-3 text-teal-400" />
                Load Weight (lb)
              </label>
              <span className="text-xs font-bold text-teal-300">
                {loadWeightLb.toLocaleString()} lb
              </span>
            </div>
            <div className="flex items-center gap-2">
              <input
                id="weight-input"
                type="range"
                min={0}
                max={80_000}
                step={1_000}
                value={Math.min(80_000, loadWeightLb)}
                onChange={(e) => onLoadWeightChange(Number(e.target.value))}
                className="spotter-slider flex-1"
              />
              <div className="flex gap-1">
                {LOAD_PRESETS.map((p) => (
                  <button
                    key={p.value}
                    type="button"
                    title={p.title}
                    onClick={() => onLoadWeightChange(p.value)}
                    className={`rounded-md border px-1.5 py-1 text-[10px] font-semibold transition ${
                      loadWeightLb === p.value
                        ? "border-teal-400/60 bg-teal-500/20 text-teal-200"
                        : "border-slate-700 bg-slate-900 text-slate-400 hover:text-slate-200"
                    }`}
                  >
                    {p.label}
                  </button>
                ))}
              </div>
            </div>
            <p className="mt-1 text-[10px] text-slate-500">{loadRuleHint}</p>
          </div>

          {/* Sampling Interval */}
          <div>
            <span className="mb-1 block text-[11px] font-semibold uppercase tracking-wider text-slate-400">
              Weather Sampling Interval
            </span>
            <div className="grid grid-cols-3 gap-1.5 rounded-lg border border-slate-800 bg-slate-900/90 p-1">
              {([10, 25, 50] as SampleInterval[]).map((iv) => (
                <button
                  key={iv}
                  type="button"
                  onClick={() => onIntervalChange(iv)}
                  className={`rounded-md py-1.5 text-xs font-semibold transition ${
                    sampleInterval === iv
                      ? "bg-teal-500 text-slate-950 shadow"
                      : "text-slate-400 hover:bg-slate-800 hover:text-slate-200"
                  }`}
                >
                  {iv} miles
                </button>
              ))}
            </div>
          </div>

          <button
            type="submit"
            disabled={loading || !originText.trim() || !destinationText.trim()}
            className="flex w-full items-center justify-center gap-2 rounded-xl bg-teal-500 px-4 py-2.5 text-sm font-bold text-slate-950 shadow-lg shadow-teal-500/20 transition hover:bg-teal-400 disabled:cursor-not-allowed disabled:opacity-50"
          >
            {loading ? (
              <>
                <Loader2 className="h-4 w-4 animate-spin" />
                Analyzing 3 routes & weather...
              </>
            ) : (
              <>
                <Navigation className="h-4 w-4" />
                {weightChangedFromResult ? "Re-analyze with New Load" : "Find Safest Route"}
              </>
            )}
          </button>
        </form>

        {/* Demo Corridors */}
        {corridors.length > 0 && (
          <div className="mt-3.5">
            <span className="mb-1.5 block text-[10px] font-semibold uppercase tracking-wider text-slate-500">
              Quick Freight Corridors
            </span>
            <div className="flex flex-wrap gap-1.5">
              {corridors.map((c) => (
                <button
                  key={c.id}
                  type="button"
                  onClick={() => onPickCorridor(c)}
                  className="rounded-lg border border-slate-800 bg-slate-900/70 px-2 py-1 text-[11px] text-slate-300 transition hover:border-teal-500/50 hover:bg-teal-500/10 hover:text-teal-200"
                >
                  {c.label}
                </button>
              ))}
            </div>
          </div>
        )}

        {/* Error */}
        {error && (
          <div className="mt-3 rounded-xl border border-red-500/40 bg-red-500/10 p-3 text-xs text-red-200">
            <strong className="font-semibold">Error:</strong> {error}
          </div>
        )}

        {/* Results */}
        {result && (
          <div className="mt-4 space-y-3 border-t border-slate-800/80 pt-3.5">
            {/* No Travel Warning */}
            {result.recommendation.has_no_travel_warning && result.recommendation.warning_message && (
              <div className="flex gap-2 rounded-xl border border-fuchsia-400/50 bg-fuchsia-500/15 p-3 text-xs text-fuchsia-100">
                <AlertTriangle className="mt-0.5 h-4 w-4 shrink-0 text-fuchsia-300" />
                <div>
                  <div className="font-bold text-fuchsia-200">No Travel Alert</div>
                  <p className="mt-0.5 text-[11px] leading-snug text-fuchsia-100/90">
                    {result.recommendation.warning_message}
                  </p>
                </div>
              </div>
            )}

            {/* Recommendation Banner */}
            <div className="rounded-xl border border-teal-500/40 bg-teal-500/10 p-3">
              <div className="flex items-center gap-1.5 text-[11px] font-bold uppercase tracking-wider text-teal-300">
                <Award className="h-3.5 w-3.5" />
                Recommended Route
              </div>
              <div className="mt-0.5 text-sm font-bold text-white">
                {result.recommendation.recommended_route_name}
              </div>
              <p className="mt-1 text-[11px] leading-snug text-slate-300">
                {result.recommendation.reason}
              </p>
            </div>

            {/* Route Cards */}
            <div className="space-y-2.5">
              <div className="flex items-center justify-between text-[11px] text-slate-400">
                <span className="flex items-center gap-1 font-semibold uppercase tracking-wider">
                  <Route className="h-3 w-3" />
                  {result.routes.length} Route Options
                </span>
                <span>Every {result.trip.sample_interval_miles} mi</span>
              </div>

              {result.routes.map((route) => {
                const selected = route.id === selectedRouteId;
                const totalMiles = Math.max(0.1, route.distance_miles);

                return (
                  <button
                    key={route.id}
                    type="button"
                    onClick={() => onSelectRoute(route.id)}
                    className={`w-full rounded-xl border p-3 text-left transition ${
                      selected
                        ? "border-teal-400/70 bg-slate-900 shadow-lg shadow-teal-950/50 ring-1 ring-teal-400/30"
                        : "border-slate-800 bg-slate-900/50 hover:border-slate-700 hover:bg-slate-900/80"
                    }`}
                  >
                    <div className="flex items-start justify-between gap-2">
                      <div>
                        <div className="flex items-center gap-1.5">
                          <span className="text-xs font-bold text-white">{route.name}</span>
                          {route.is_recommended && (
                            <span className="rounded-full bg-teal-500/20 px-1.5 py-0.5 text-[9px] font-bold uppercase text-teal-300">
                              Best
                            </span>
                          )}
                        </div>
                        <div className="mt-0.5 text-[11px] text-slate-400">
                          {route.distance_miles.toFixed(0)} mi · {formatDuration(route.duration_minutes)} · ETA{" "}
                          {formatEtaShort(route.arrival_utc)}
                        </div>
                      </div>
                      <span
                        className={`shrink-0 rounded-full border px-2 py-0.5 text-[10px] font-bold ${
                          RISK_BG_CLASSES[route.summary.worst_level]
                        }`}
                      >
                        {route.summary.worst_label}
                      </span>
                    </div>

                    {/* Stacked severity mile bar */}
                    <div className="mt-2.5 flex h-2 w-full overflow-hidden rounded-full bg-slate-800">
                      {LEVEL_ORDER.map((lvl) => {
                        const mi = route.summary.miles_by_level[lvl] ?? 0;
                        if (mi <= 0) return null;
                        return (
                          <div
                            key={lvl}
                            style={{
                              width: `${(mi / totalMiles) * 100}%`,
                              backgroundColor: RISK_COLORS[lvl],
                            }}
                            title={`${lvl.replace("_", " ")}: ${mi.toFixed(1)} mi`}
                          />
                        );
                      })}
                    </div>

                    {/* Compact metrics */}
                    <div className="mt-2 flex flex-wrap items-center justify-between gap-x-3 gap-y-1 text-[10px] text-slate-400">
                      <span>
                        Avg Risk: <strong className="text-slate-200">{route.summary.avg_risk_score.toFixed(2)}</strong>
                      </span>
                      <span className="flex items-center gap-0.5">
                        <Wind className="h-3 w-3 text-sky-400" />
                        Peak {route.summary.max_wind_mph.toFixed(0)} mph
                      </span>
                      <span>
                        {route.checkpoints.length} checkpoints
                      </span>
                      {route.summary.severe_miles > 0 && (
                        <span className="font-semibold text-red-400">
                          {route.summary.severe_miles.toFixed(0)} mi Sev
                        </span>
                      )}
                      {route.summary.no_travel_miles > 0 && (
                        <span className="font-semibold text-fuchsia-300">
                          {route.summary.no_travel_miles.toFixed(0)} mi NT
                        </span>
                      )}
                      {route.summary.load_escalated_checkpoints > 0 && (
                        <span className="font-semibold text-fuchsia-300">
                          {route.summary.load_escalated_checkpoints} load-escalated
                        </span>
                      )}
                    </div>
                  </button>
                );
              })}
            </div>
          </div>
        )}
      </div>

      {/* Footer attribution */}
      <div className="border-t border-slate-800/80 px-4 py-2 text-[10px] text-slate-500">
        Routing: OSRM · Weather: Open-Meteo · Click any checkpoint dot for ETA details
      </div>
    </aside>
  );
}
