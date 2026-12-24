import { useCallback, useEffect, useRef, useState } from "react";
import { analyzeRoutes, fetchDemoCorridors } from "./api/client";
import { ForecastSlider } from "./components/ForecastSlider";
import { RulesModal } from "./components/RulesModal";
import { Sidebar } from "./components/Sidebar";
import { WeatherMap } from "./components/WeatherMap";
import type {
  AnalyzeResponse,
  DemoCorridor,
  HeatmapLayerMode,
  LocationPoint,
  SampleInterval,
} from "./types";
import { defaultDepartureInputValue, localInputToUtcIso } from "./utils/format";

const FALLBACK_CORRIDOR: DemoCorridor = {
  id: "chicago-denver",
  label: "Chicago, IL → Denver, CO",
  description: "High-plains wind corridor (~1,000 mi)",
  origin: { label: "Chicago, IL", lat: 41.8781, lon: -87.6298 },
  destination: { label: "Denver, CO", lat: 39.7392, lon: -104.9903 },
  recommended_interval: 50,
};

export default function App() {
  const [corridors, setCorridors] = useState<DemoCorridor[]>([FALLBACK_CORRIDOR]);
  const [origin, setOrigin] = useState<LocationPoint | null>(FALLBACK_CORRIDOR.origin);
  const [originText, setOriginText] = useState(FALLBACK_CORRIDOR.origin.label);
  const [destination, setDestination] = useState<LocationPoint | null>(
    FALLBACK_CORRIDOR.destination
  );
  const [destinationText, setDestinationText] = useState(FALLBACK_CORRIDOR.destination.label);
  const [departureLocal, setDepartureLocal] = useState(defaultDepartureInputValue);
  const [loadWeightLb, setLoadWeightLb] = useState(35_000);
  const [sampleInterval, setSampleInterval] = useState<SampleInterval>(50);

  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [result, setResult] = useState<AnalyzeResponse | null>(null);
  const [selectedRouteId, setSelectedRouteId] = useState<string | null>(null);

  const [forecastHour, setForecastHour] = useState(0);
  const [isPlaying, setIsPlaying] = useState(false);
  const [layerMode, setLayerMode] = useState<HeatmapLayerMode>("risk");
  const [heatmapVisible, setHeatmapVisible] = useState(true);
  const [rulesOpen, setRulesOpen] = useState(false);

  const abortRef = useRef<AbortController | null>(null);

  const runAnalysis = useCallback(
    async (opts?: {
      origin?: LocationPoint | string;
      destination?: LocationPoint | string;
      departureLocal?: string;
      loadWeightLb?: number;
      sampleInterval?: SampleInterval;
    }) => {
      const o = opts?.origin ?? origin ?? originText.trim();
      const d = opts?.destination ?? destination ?? destinationText.trim();
      const dep = opts?.departureLocal ?? departureLocal;
      const weight = opts?.loadWeightLb ?? loadWeightLb;
      const interval = opts?.sampleInterval ?? sampleInterval;

      if (!o || !d) return;

      abortRef.current?.abort();
      const controller = new AbortController();
      abortRef.current = controller;

      setLoading(true);
      setError(null);
      try {
        const res = await analyzeRoutes(
          {
            origin: o,
            destination: d,
            departure_time: localInputToUtcIso(dep),
            load_weight_lb: weight,
            sample_interval_miles: interval,
            include_heatmap: true,
          },
          controller.signal
        );
        setResult(res);
        setOrigin(res.trip.origin);
        setOriginText(res.trip.origin.label);
        setDestination(res.trip.destination);
        setDestinationText(res.trip.destination.label);
        setSelectedRouteId(res.recommendation.recommended_route_id);
      } catch (err) {
        if ((err as Error).name === "AbortError") return;
        setError(err instanceof Error ? err.message : "Failed to analyze routes.");
      } finally {
        if (abortRef.current === controller) {
          setLoading(false);
        }
      }
    },
    [origin, originText, destination, destinationText, departureLocal, loadWeightLb, sampleInterval]
  );

  // Load curated demo corridors & auto-run initial corridor so reviewers land on a live map
  useEffect(() => {
    let active = true;
    fetchDemoCorridors()
      .then((list) => {
        if (active && list.length > 0) setCorridors(list);
      })
      .catch(() => {
        // Keep fallback corridor
      });

    void runAnalysis({
      origin: FALLBACK_CORRIDOR.origin,
      destination: FALLBACK_CORRIDOR.destination,
      sampleInterval: FALLBACK_CORRIDOR.recommended_interval,
    });

    return () => {
      active = false;
      abortRef.current?.abort();
    };
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, []);

  // Smooth 0–48h forecast playback timer
  useEffect(() => {
    if (!isPlaying) return;
    const timer = window.setInterval(() => {
      setForecastHour((h) => (h >= 48 ? 0 : h + 1));
    }, 260);
    return () => window.clearInterval(timer);
  }, [isPlaying]);

  const handleIntervalChange = (iv: SampleInterval) => {
    setSampleInterval(iv);
    if (result) {
      void runAnalysis({ sampleInterval: iv });
    }
  };

  const handlePickCorridor = (c: DemoCorridor) => {
    setOrigin(c.origin);
    setOriginText(c.origin.label);
    setDestination(c.destination);
    setDestinationText(c.destination.label);
    setSampleInterval(c.recommended_interval);
    setForecastHour(0);
    setIsPlaying(false);
    void runAnalysis({
      origin: c.origin,
      destination: c.destination,
      sampleInterval: c.recommended_interval,
    });
  };

  return (
    <div className="flex h-screen w-screen flex-col overflow-hidden bg-slate-950 md:flex-row">
      <Sidebar
        origin={origin}
        originText={originText}
        destination={destination}
        destinationText={destinationText}
        departureLocal={departureLocal}
        loadWeightLb={loadWeightLb}
        sampleInterval={sampleInterval}
        corridors={corridors}
        loading={loading}
        error={error}
        result={result}
        selectedRouteId={selectedRouteId}
        onOriginTextChange={setOriginText}
        onOriginSelect={setOrigin}
        onDestinationTextChange={setDestinationText}
        onDestinationSelect={setDestination}
        onDepartureChange={setDepartureLocal}
        onLoadWeightChange={setLoadWeightLb}
        onIntervalChange={handleIntervalChange}
        onPickCorridor={handlePickCorridor}
        onAnalyze={() => void runAnalysis()}
        onSelectRoute={setSelectedRouteId}
        onOpenRules={() => setRulesOpen(true)}
      />

      <main className="relative min-h-[55vh] flex-1 md:min-h-0">
        <WeatherMap
          origin={result?.trip.origin ?? origin}
          destination={result?.trip.destination ?? destination}
          routes={result?.routes ?? []}
          selectedRouteId={selectedRouteId}
          heatmap={result?.heatmap ?? null}
          heatmapVisible={heatmapVisible}
          layerMode={layerMode}
          forecastHour={forecastHour}
          loadWeightLb={loadWeightLb}
          onSelectRoute={setSelectedRouteId}
        />

        {/* Floating bottom 0–48h Forecast Slider */}
        <div className="pointer-events-none absolute inset-x-0 bottom-7 z-20 flex justify-center px-4">
          <ForecastSlider
            originTimeUtc={result?.heatmap?.origin_time_utc ?? result?.trip.departure_utc ?? null}
            forecastHour={forecastHour}
            isPlaying={isPlaying}
            layerMode={layerMode}
            heatmapVisible={heatmapVisible}
            heatmapError={result?.heatmap?.error}
            onHourChange={(h) => {
              setIsPlaying(false);
              setForecastHour(h);
            }}
            onTogglePlay={() => setIsPlaying((p) => !p)}
            onLayerChange={setLayerMode}
            onToggleHeatmap={() => setHeatmapVisible((v) => !v)}
          />
        </div>
      </main>

      <RulesModal open={rulesOpen} onClose={() => setRulesOpen(false)} />
    </div>
  );
}
