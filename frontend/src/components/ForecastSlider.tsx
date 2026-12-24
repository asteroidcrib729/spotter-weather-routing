import { CloudRain, Flame, Pause, Play, Snowflake, Wind } from "lucide-react";
import type { HeatmapLayerMode } from "../types";
import { addHoursIso, formatEtaShort, formatUtcShort } from "../utils/format";

interface ForecastSliderProps {
  originTimeUtc: string | null;
  forecastHour: number;
  isPlaying: boolean;
  layerMode: HeatmapLayerMode;
  heatmapVisible: boolean;
  heatmapError?: string;
  onHourChange: (hour: number) => void;
  onTogglePlay: () => void;
  onLayerChange: (mode: HeatmapLayerMode) => void;
  onToggleHeatmap: () => void;
}

const LAYER_OPTIONS: {
  id: HeatmapLayerMode;
  label: string;
  Icon: typeof Flame;
}[] = [
  { id: "risk", label: "Risk", Icon: Flame },
  { id: "wind", label: "Wind", Icon: Wind },
  { id: "rain", label: "Rain", Icon: CloudRain },
  { id: "snow", label: "Snow", Icon: Snowflake },
];

export function ForecastSlider({
  originTimeUtc,
  forecastHour,
  isPlaying,
  layerMode,
  heatmapVisible,
  heatmapError,
  onHourChange,
  onTogglePlay,
  onLayerChange,
  onToggleHeatmap,
}: ForecastSliderProps) {
  const activeIso = originTimeUtc ? addHoursIso(originTimeUtc, forecastHour) : null;

  return (
    <div className="pointer-events-auto w-full max-w-2xl rounded-2xl border border-slate-700/80 bg-slate-950/90 px-4 py-2.5 shadow-2xl backdrop-blur-md">
      <div className="flex flex-wrap items-center justify-between gap-2 pb-2">
        <div className="flex items-center gap-2.5">
          <button
            type="button"
            onClick={onTogglePlay}
            aria-label={isPlaying ? "Pause forecast playback" : "Play 48-hour forecast"}
            className="flex h-8 w-8 items-center justify-center rounded-full bg-teal-500 text-slate-950 shadow-md shadow-teal-500/30 transition hover:bg-teal-400 active:scale-95"
          >
            {isPlaying ? <Pause className="h-4 w-4 fill-current" /> : <Play className="h-4 w-4 translate-x-0.5 fill-current" />}
          </button>
          <div>
            <div className="flex items-center gap-2">
              <span className="text-xs font-bold text-white">
                +{forecastHour}h Forecast Heatmap
              </span>
              {activeIso && (
                <span className="rounded-md bg-slate-800/90 px-1.5 py-0.5 text-[11px] font-medium text-teal-300">
                  {formatEtaShort(activeIso)}
                </span>
              )}
            </div>
            <p className="text-[10px] text-slate-400">
              {activeIso ? `${formatUtcShort(activeIso)} · ` : ""}Corridor forecast 0–48 hrs
            </p>
          </div>
        </div>

        <div className="flex items-center gap-1.5">
          <div className="flex rounded-lg border border-slate-800 bg-slate-900/90 p-0.5">
            {LAYER_OPTIONS.map(({ id, label, Icon }) => {
              const active = heatmapVisible && layerMode === id;
              return (
                <button
                  key={id}
                  type="button"
                  onClick={() => {
                    if (!heatmapVisible) onToggleHeatmap();
                    onLayerChange(id);
                  }}
                  className={`flex items-center gap-1 rounded-md px-2 py-1 text-[11px] font-medium transition ${
                    active
                      ? "bg-teal-500/20 text-teal-300 shadow-inner"
                      : "text-slate-400 hover:text-slate-200"
                  }`}
                >
                  <Icon className="h-3 w-3" />
                  {label}
                </button>
              );
            })}
          </div>
          <button
            type="button"
            onClick={onToggleHeatmap}
            className={`rounded-lg border px-2 py-1 text-[11px] font-medium transition ${
              heatmapVisible
                ? "border-teal-500/40 bg-teal-500/10 text-teal-300"
                : "border-slate-700 bg-slate-900 text-slate-400 hover:text-slate-200"
            }`}
          >
            {heatmapVisible ? "On" : "Off"}
          </button>
        </div>
      </div>

      <div className="flex items-center gap-3">
        <span className="w-7 text-right text-[10px] font-semibold text-slate-400">0h</span>
        <input
          type="range"
          min={0}
          max={48}
          step={1}
          value={forecastHour}
          aria-label="Forecast hour slider (0 to 48 hours)"
          onChange={(e) => onHourChange(Number(e.target.value))}
          className="spotter-slider w-full cursor-pointer"
        />
        <span className="w-8 text-[10px] font-semibold text-slate-400">48h</span>
      </div>

      <div className="mt-2 flex flex-wrap items-center justify-between gap-2 text-[10px] text-slate-400">
        {heatmapError ? (
          <span className="text-amber-400">Heatmap temporarily unavailable: {heatmapError}</span>
        ) : (
          <div className="flex items-center gap-3">
            <span className="flex items-center gap-1"><i className="inline-block h-2 w-2 rounded-full bg-emerald-500" />Low</span>
            <span className="flex items-center gap-1"><i className="inline-block h-2 w-2 rounded-full bg-yellow-500" />Mod</span>
            <span className="flex items-center gap-1"><i className="inline-block h-2 w-2 rounded-full bg-orange-500" />High</span>
            <span className="flex items-center gap-1"><i className="inline-block h-2 w-2 rounded-full bg-red-500" />Severe</span>
            <span className="flex items-center gap-1"><i className="inline-block h-2 w-2 rounded-full bg-fuchsia-400" />No Travel</span>
          </div>
        )}
        <span className="text-slate-500">GPU heatmap · zero re-fetch on scrub</span>
      </div>
    </div>
  );
}
