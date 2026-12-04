// Talking to the Farfield backend.
import { useCallback, useEffect, useRef, useState } from "react";

export interface FlightData {
  latitude: number | null;
  longitude: number | null;
  altitude_msl_ft: number | null;
  altitude_agl_ft: number | null;
  groundspeed_kt: number | null;
  indicated_airspeed_kt: number | null;
  heading_mag_deg: number | null;
  on_ground: boolean | null;
  aircraft_icao: string | null;
  aircraft_name: string | null;
  aircraft_path: string | null;
  fuel_kg: number | null;
  engines_running: boolean | null;
  paused: boolean | null;
}

export type SimStatusName = "connected" | "fake" | "waiting" | "disconnected";

export interface SimStatus {
  status: SimStatusName;
  source: "xplane" | "fake";
  detail: string;
  xplane_version: string | null;
}

export interface FakeSimInfo {
  mode: "script" | "manual";
  phase: string;
  paused: boolean;
  time_scale: number;
  engine_on: boolean;
  target_agl_ft: number;
  target_speed_kt: number;
  target_heading: number;
}

export interface LiveState {
  sim: SimStatus;
  flight: FlightData | null;
  fake: FakeSimInfo | null;
}

export type Currency = "GBP" | "USD" | "EUR" | "SEK" | "CAD";

export interface Settings {
  xplane_host: string;
  xplane_port: number;
  fake_sim: boolean;
  weight_unit: "kg" | "lb";
  distance_unit: "nm" | "km";
  currency: Currency;
}

export const DEFAULT_SETTINGS: Settings = {
  xplane_host: "localhost",
  xplane_port: 8086,
  fake_sim: true,
  weight_unit: "kg",
  distance_unit: "nm",
  currency: "GBP",
};

const OFFLINE: LiveState = {
  sim: { status: "disconnected", source: "xplane", detail: "Can't reach the Farfield backend. Is ./run.sh still running?", xplane_version: null },
  flight: null,
  fake: null,
};

/** Live connection + flight state, pushed from the backend over a WebSocket. */
export function useLiveState(): { live: LiveState; backendUp: boolean } {
  const [live, setLive] = useState<LiveState>({ ...OFFLINE, sim: { ...OFFLINE.sim, detail: "Connecting to the Farfield backend…" } });
  const [backendUp, setBackendUp] = useState(false);

  useEffect(() => {
    let ws: WebSocket | null = null;
    let retry: number | undefined;
    let stopped = false;

    const open = () => {
      const proto = location.protocol === "https:" ? "wss" : "ws";
      ws = new WebSocket(`${proto}://${location.host}/api/live`);
      ws.onopen = () => setBackendUp(true);
      ws.onmessage = (e) => {
        try {
          setLive(JSON.parse(e.data));
        } catch {
          /* ignore bad frames */
        }
      };
      ws.onclose = () => {
        setBackendUp(false);
        setLive(OFFLINE);
        if (!stopped) retry = window.setTimeout(open, 2000);
      };
    };
    open();
    return () => {
      stopped = true;
      window.clearTimeout(retry);
      ws?.close();
    };
  }, []);

  return { live, backendUp };
}

/** Settings stored by the backend. */
export function useSettings() {
  const [settings, setSettings] = useState<Settings>(DEFAULT_SETTINGS);
  const [loaded, setLoaded] = useState(false);
  const current = useRef(settings);
  current.current = settings;

  useEffect(() => {
    let cancelled = false;
    const load = () =>
      fetch("/api/settings")
        .then((r) => r.json())
        .then((s: Settings) => {
          if (!cancelled) {
            setSettings(s);
            setLoaded(true);
          }
        })
        .catch(() => {
          if (!cancelled) window.setTimeout(load, 2000);
        });
    load();
    return () => {
      cancelled = true;
    };
  }, []);

  const save = useCallback(async (patch: Partial<Settings>) => {
    const next: Settings = { ...current.current, ...patch };
    current.current = next;
    setSettings(next);
    const r = await fetch("/api/settings", {
      method: "PUT",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(next),
    });
    if (!r.ok) throw new Error(`Couldn't save settings (${r.status})`);
    const saved: Settings = await r.json();
    setSettings(saved);
    return saved;
  }, []);

  return { settings, save, loaded };
}

export type FakeCommand =
  | { action: "pause" | "resume" | "restart" | "refuel" }
  | { action: "speed"; value: number }
  | { action: "jump"; value: string }
  | { action: "mode"; value: "script" | "manual" }
  | { action: "engine"; value: boolean }
  | { action: "set"; agl_ft?: number; speed_kt?: number; heading?: number };

export async function sendFake(cmd: FakeCommand): Promise<FakeSimInfo | null> {
  const r = await fetch("/api/fake", {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(cmd),
  });
  return r.ok ? r.json() : null;
}

/** Calls `fn` at most once per `ms`, always sending the latest value. */
export function useThrottled<T>(fn: (v: T) => void, ms = 120) {
  const last = useRef(0);
  const pending = useRef<{ v: T } | null>(null);
  const timer = useRef<number | undefined>(undefined);
  return useCallback(
    (v: T) => {
      const now = Date.now();
      pending.current = { v };
      const fire = () => {
        last.current = Date.now();
        if (pending.current) fn(pending.current.v);
        pending.current = null;
        timer.current = undefined;
      };
      if (now - last.current >= ms) fire();
      else if (timer.current === undefined) timer.current = window.setTimeout(fire, ms - (now - last.current));
    },
    [fn, ms],
  );
}
