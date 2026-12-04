import { createContext, useContext } from "react";
import { DEFAULT_SETTINGS, type Currency, type Settings } from "./api";

// Placeholder exchange rates from GBP. Real rates can come later.
const RATES: Record<Currency, number> = { GBP: 1, USD: 1.27, EUR: 1.17, SEK: 13.6, CAD: 1.75 };

const KG_TO_LB = 2.20462;
const NM_TO_KM = 1.852;

export function money(gbp: number, currency: Currency, opts: { signed?: boolean } = {}): string {
  const v = gbp * RATES[currency];
  const s = new Intl.NumberFormat("en-GB", {
    style: "currency",
    currency,
    currencyDisplay: currency === "SEK" ? "code" : "narrowSymbol",
    maximumFractionDigits: 0,
  }).format(Math.abs(v));
  if (opts.signed) return (v < 0 ? "−" : "+") + s;
  return v < 0 ? `−${s}` : s;
}

export function weight(kg: number | null | undefined, unit: Settings["weight_unit"], digits = 1): string {
  if (kg == null) return "—";
  const v = unit === "lb" ? kg * KG_TO_LB : kg;
  return `${v.toFixed(digits)} ${unit}`;
}

export function weightValue(kg: number, unit: Settings["weight_unit"]): number {
  return unit === "lb" ? kg * KG_TO_LB : kg;
}

export function distance(nm: number, unit: Settings["distance_unit"]): string {
  const v = unit === "km" ? nm * NM_TO_KM : nm;
  return `${v.toFixed(1)} ${unit}`;
}

export function int(n: number | null | undefined): string {
  if (n == null || Number.isNaN(n)) return "—";
  return Math.round(n).toLocaleString("en-GB");
}

export function heading(deg: number | null | undefined): string {
  if (deg == null) return "—";
  const d = Math.round(deg) % 360;
  return `${String(d === 0 ? 360 : d).padStart(3, "0")}°`;
}

/** App-wide settings, so any component can format in the chosen units. */
export const SettingsContext = createContext<{
  settings: Settings;
  save: (patch: Partial<Settings>) => Promise<Settings>;
}>({ settings: DEFAULT_SETTINGS, save: async () => DEFAULT_SETTINGS });

export const useAppSettings = () => useContext(SettingsContext);

/** Little toast messages for things that aren't built yet. */
export const ToastContext = createContext<(msg: string) => void>(() => {});
export const useToast = () => useContext(ToastContext);
