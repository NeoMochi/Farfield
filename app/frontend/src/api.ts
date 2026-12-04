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
  mode: "script" | "manual" | "job";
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
  job: ActiveJob | null; // the active job's live progress
  career_rev: number; // bumps when the career changes: time to reload /api/career
}

// ---------------------------------------------------------------------------
// Career (matches app/backend/farfield/models.py)

export type AircraftCategory = "piston_heli" | "turbine_heli" | "twin_heli" | "piston_single" | "piston_twin" | "turboprop" | "jet";

export const CATEGORY_NAMES: Record<AircraftCategory, string> = {
  piston_heli: "Piston helicopter",
  turbine_heli: "Turbine helicopter",
  twin_heli: "Twin helicopter",
  piston_single: "Piston single",
  piston_twin: "Piston twin",
  turboprop: "Turboprop",
  jet: "Jet",
};

export interface Company {
  name: string;
  balance_gbp: number;
  base_icao: string;
  base_name: string;
  hangar_size: number;
  reputation: number;
  jobs_done: number;
}

export interface Aircraft {
  id: string;
  type_id: string;
  registration: string;
  type_name: string;
  category: AircraftCategory;
  fuel_kg: number;
  fuel_max_kg: number;
  hours: number;
  xplane_path: string;
  location_icao: string;
  location_name: string;
  equipment: string[];
  seats: number;
  payload_kg: number;
  cruise_kt: number;
}

export interface Leg {
  name: string;
  lat: number;
  lon: number;
  action: string;
  kind: "depart" | "overfly" | "land";
  radius_nm: number;
  icao: string | null;
}

export type JobType = "sightseeing" | "survey" | "charter" | "cargo";

export interface Job {
  id: string;
  type: JobType;
  title: string;
  client: string;
  client_location: string;
  tags: string[];
  brief: string;
  payload: string;
  pax: number;
  cargo_kg: number;
  pay_gbp: number;
  estimated_costs_gbp: number;
  estimated_fuel_kg: number;
  distance_nm: number;
  flight_time_min: number;
  legs: Leg[];
  required_equipment: string[];
  required_category: AircraftCategory[];
  origin_icao: string;
  destination_icao: string;
}

export interface Landing {
  place: string | null;
  vs_fpm: number;
  rating: string;
}

export interface ActiveJob {
  job: Job;
  stage: "preflight" | "flying" | "done" | "failed";
  message: string;
  warnings: string[];
  next_leg: number;
  next_leg_distance_nm: number | null;
  next_leg_bearing: number | null;
  flight_time_s: number;
  fuel_start_kg: number | null;
  landings: Landing[];
  accepted_at: number;
}

export interface JobResult {
  job_id: string;
  title: string;
  client: string;
  outcome: "completed" | "failed" | "cancelled";
  reason: string;
  pay_gbp: number;
  bonus_gbp: number;
  costs_gbp: number;
  cost_lines: [string, number][];
  net_gbp: number;
  reputation_change: number;
  flight_time_min: number;
  estimated_time_min: number;
  fuel_used_kg: number;
  landing_vs_fpm: number | null;
  landing_rating: string | null;
  finished_at: number;
}

export interface MapPlace {
  id: string;
  name: string;
  kind: "airport" | "heliport" | "landmark";
  lat: number;
  lon: number;
  note: string;
}

export interface CareerState {
  company: Company;
  fleet: Aircraft[];
  offers: Job[];
  active: ActiveJob | null;
  last_result: JobResult | null;
  history: JobResult[];
  region: string;
  places: MapPlace[];
}

export interface AircraftTypeInfo {
  id: string;
  name: string;
  category: AircraftCategory;
  xplane_folder: string;
}

async function call<T>(method: string, url: string, body?: unknown): Promise<T> {
  const r = await fetch(url, {
    method,
    headers: body === undefined ? undefined : { "Content-Type": "application/json" },
    body: body === undefined ? undefined : JSON.stringify(body),
  });
  if (!r.ok) {
    let msg = `Something went wrong (${r.status})`;
    try {
      const j = await r.json();
      if (typeof j.detail === "string") msg = j.detail;
    } catch {
      /* not JSON */
    }
    throw new Error(msg);
  }
  return r.json();
}

export const careerApi = {
  get: () => call<CareerState>("GET", "/api/career"),
  types: () => call<AircraftTypeInfo[]>("GET", "/api/aircraft-types"),
  refresh: () => call<CareerState>("POST", "/api/jobs/refresh"),
  accept: (id: string) => call<ActiveJob>("POST", `/api/jobs/${encodeURIComponent(id)}/accept`),
  cancel: () => call<JobResult | null>("POST", "/api/jobs/active/cancel"),
  dismiss: () => call<CareerState>("POST", "/api/jobs/result/dismiss"),
  setAircraft: (type_id: string) => call<CareerState>("PUT", "/api/career/aircraft", { type_id }),
  reset: () => call<CareerState>("POST", "/api/career/reset"),
};

/** The career, reloaded whenever the backend says it changed. */
export function useCareer(rev: number) {
  const [career, setCareer] = useState<CareerState | null>(null);
  const reload = useCallback(() => {
    careerApi
      .get()
      .then(setCareer)
      .catch(() => {
        /* backend down: the badge already says so */
      });
  }, []);
  useEffect(() => reload(), [rev, reload]);
  return { career, setCareer, reload };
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
  job: null,
  career_rev: 0,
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
  | { action: "pause" | "resume" | "restart" | "refuel" | "fly_job" }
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
