import { ShieldAlert, X } from "lucide-react";

interface RulesModalProps {
  open: boolean;
  onClose: () => void;
}

export function RulesModal({ open, onClose }: RulesModalProps) {
  if (!open) return null;

  return (
    <div
      className="fixed inset-0 z-50 flex items-center justify-center bg-slate-950/75 p-4 backdrop-blur-sm"
      onClick={onClose}
    >
      <div
        className="w-full max-w-2xl rounded-2xl border border-slate-700/80 bg-slate-900 p-6 shadow-2xl"
        onClick={(e) => e.stopPropagation()}
      >
        <div className="mb-4 flex items-center justify-between">
          <div className="flex items-center gap-2.5">
            <ShieldAlert className="h-5 w-5 text-teal-400" />
            <h2 className="text-base font-bold text-white">
              Weather Risk, Load Rules & Ranking Logic
            </h2>
          </div>
          <button
            type="button"
            onClick={onClose}
            aria-label="Close rules modal"
            className="rounded-lg p-1.5 text-slate-400 hover:bg-slate-800 hover:text-white"
          >
            <X className="h-4 w-4" />
          </button>
        </div>

        <div className="overflow-x-auto rounded-xl border border-slate-800">
          <table className="w-full text-left text-xs">
            <thead className="bg-slate-800/80 text-slate-300">
              <tr>
                <th className="px-3 py-2 font-semibold">Condition</th>
                <th className="px-3 py-2 font-semibold text-emerald-400">Low (1)</th>
                <th className="px-3 py-2 font-semibold text-yellow-400">Moderate (2)</th>
                <th className="px-3 py-2 font-semibold text-orange-400">High (3)</th>
                <th className="px-3 py-2 font-semibold text-red-400">Severe (4)</th>
                <th className="px-3 py-2 font-semibold text-fuchsia-300">No Travel (5)</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-slate-800 text-slate-200">
              <tr>
                <td className="px-3 py-2 font-medium">Wind (mph)</td>
                <td className="px-3 py-2">&lt;25</td>
                <td className="px-3 py-2">25–&lt;35</td>
                <td className="px-3 py-2">35–&lt;45</td>
                <td className="px-3 py-2">45–&lt;55</td>
                <td className="px-3 py-2">≥55</td>
              </tr>
              <tr>
                <td className="px-3 py-2 font-medium">Rain (in/hr)</td>
                <td className="px-3 py-2">&lt;0.10</td>
                <td className="px-3 py-2">0.10–&lt;0.25</td>
                <td className="px-3 py-2">0.25–&lt;0.50</td>
                <td className="px-3 py-2">0.50–1.00</td>
                <td className="px-3 py-2">&gt;1.00</td>
              </tr>
              <tr>
                <td className="px-3 py-2 font-medium">Snow (in/hr)</td>
                <td className="px-3 py-2">&lt;0.5</td>
                <td className="px-3 py-2">0.5–&lt;1.0</td>
                <td className="px-3 py-2">1.0–&lt;2.0</td>
                <td className="px-3 py-2">2.0–3.0</td>
                <td className="px-3 py-2">&gt;3.0</td>
              </tr>
            </tbody>
          </table>
        </div>

        <p className="mt-2.5 text-[11px] text-slate-400">
          Half-open intervals ensure fractional forecast readings (e.g., 34.6 mph wind) never fall
          into a gap. Each checkpoint takes the worst severity across Wind, Rain, and Snow.
        </p>

        <div className="mt-4 grid gap-3 sm:grid-cols-2">
          <div className="rounded-xl border border-slate-800 bg-slate-950/60 p-3.5">
            <h3 className="mb-2 text-xs font-bold uppercase tracking-wider text-teal-400">
              Load-Weight Escalation Rules
            </h3>
            <ul className="space-y-1.5 text-xs text-slate-300">
              <li>• Wind <strong className="text-white">≥55 mph</strong> → <span className="text-fuchsia-300 font-semibold">No Travel</span> (any load)</li>
              <li>• Wind <strong className="text-white">45–54 mph</strong> + <strong className="text-white">&gt;30,000 lb</strong> → <span className="text-fuchsia-300 font-semibold">No Travel</span></li>
              <li>• Wind <strong className="text-white">35–44 mph</strong> + <strong className="text-white">&gt;40,000 lb</strong> → <span className="text-red-400 font-semibold">Severe</span></li>
            </ul>
          </div>

          <div className="rounded-xl border border-slate-800 bg-slate-950/60 p-3.5">
            <h3 className="mb-2 text-xs font-bold uppercase tracking-wider text-teal-400">
              Recommendation Priority
            </h3>
            <ol className="space-y-1 text-xs text-slate-300">
              <li><span className="text-slate-500">0.</span> Fewest <span className="text-fuchsia-300 font-semibold">No Travel</span> miles (safety gate)</li>
              <li><span className="text-slate-500">1.</span> Fewest <span className="text-red-400 font-semibold">Severe</span> miles</li>
              <li><span className="text-slate-500">2.</span> Fewest <span className="text-orange-400 font-semibold">High</span> miles</li>
              <li><span className="text-slate-500">3.</span> Lowest distance-weighted avg risk</li>
              <li><span className="text-slate-500">4.</span> Shortest travel time</li>
            </ol>
          </div>
        </div>
      </div>
    </div>
  );
}
