import { useEffect, useRef, useState } from "react";
import { Loader2, MapPin, X } from "lucide-react";
import type { LocationPoint } from "../types";
import { searchLocations } from "../api/client";

interface LocationAutocompleteProps {
  id: string;
  label: string;
  placeholder: string;
  value: LocationPoint | null;
  text: string;
  accentColor: "emerald" | "rose";
  onTextChange: (text: string) => void;
  onSelect: (loc: LocationPoint | null) => void;
}

export function LocationAutocomplete({
  id,
  label,
  placeholder,
  value,
  text,
  accentColor,
  onTextChange,
  onSelect,
}: LocationAutocompleteProps) {
  const [suggestions, setSuggestions] = useState<LocationPoint[]>([]);
  const [open, setOpen] = useState(false);
  const [loading, setLoading] = useState(false);
  const containerRef = useRef<HTMLDivElement>(null);

  useEffect(() => {
    const handleClickOutside = (e: MouseEvent) => {
      if (containerRef.current && !containerRef.current.contains(e.target as Node)) {
        setOpen(false);
      }
    };
    document.addEventListener("mousedown", handleClickOutside);
    return () => document.removeEventListener("mousedown", handleClickOutside);
  }, []);

  useEffect(() => {
    if (!open || value !== null) return;
    if (text.trim().length < 2) {
      setSuggestions([]);
      setLoading(false);
      return;
    }

    const controller = new AbortController();
    const timer = window.setTimeout(async () => {
      setLoading(true);
      try {
        const res = await searchLocations(text, controller.signal);
        setSuggestions(res);
      } catch {
        // Ignore aborted requests
      } finally {
        setLoading(false);
      }
    }, 280);

    return () => {
      window.clearTimeout(timer);
      controller.abort();
    };
  }, [text, open, value]);

  const dotClass = accentColor === "emerald" ? "bg-emerald-400" : "bg-rose-400";

  return (
    <div ref={containerRef} className="relative">
      <label
        htmlFor={id}
        className="mb-1 flex items-center gap-1.5 text-[11px] font-semibold uppercase tracking-wider text-slate-400"
      >
        <span className={`inline-block h-2 w-2 rounded-full ${dotClass}`} />
        {label}
      </label>
      <div className="relative">
        <input
          id={id}
          type="text"
          value={text}
          placeholder={placeholder}
          autoComplete="off"
          onFocus={() => setOpen(true)}
          onChange={(e) => {
            onTextChange(e.target.value);
            if (value !== null) onSelect(null);
            setOpen(true);
          }}
          className="w-full rounded-lg border border-slate-700/80 bg-slate-900/90 py-2 pl-3 pr-8 text-sm text-slate-100 placeholder-slate-500 transition focus:border-teal-400 focus:outline-none focus:ring-2 focus:ring-teal-500/25"
        />
        {loading ? (
          <Loader2 className="absolute right-2.5 top-2.5 h-4 w-4 animate-spin text-teal-400" />
        ) : text ? (
          <button
            type="button"
            aria-label={`Clear ${label}`}
            onClick={() => {
              onTextChange("");
              onSelect(null);
              setSuggestions([]);
            }}
            className="absolute right-2 top-2 rounded p-0.5 text-slate-400 hover:bg-slate-800 hover:text-slate-100"
          >
            <X className="h-3.5 w-3.5" />
          </button>
        ) : null}
      </div>

      {open && suggestions.length > 0 && value === null && (
        <ul className="absolute z-40 mt-1 max-h-52 w-full overflow-auto rounded-lg border border-slate-700 bg-slate-900/95 p-1 shadow-2xl backdrop-blur">
          {suggestions.map((loc, idx) => (
            <li key={`${loc.lat}-${loc.lon}-${idx}`}>
              <button
                type="button"
                onClick={() => {
                  onSelect(loc);
                  onTextChange(loc.label);
                  setOpen(false);
                  setSuggestions([]);
                }}
                className="flex w-full items-start gap-2 rounded-md px-2.5 py-2 text-left text-xs text-slate-200 transition hover:bg-teal-500/15 hover:text-white"
              >
                <MapPin className="mt-0.5 h-3.5 w-3.5 shrink-0 text-teal-400" />
                <span className="line-clamp-2">{loc.label}</span>
              </button>
            </li>
          ))}
        </ul>
      )}
    </div>
  );
}
