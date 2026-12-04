// The jobs map: airports, landmarks, job routes and where the aircraft is now.
//
// Uses Leaflet with OpenStreetMap's standard tiles (no API key needed),
// darkened with a CSS filter to fit the app (see .job-map in styles.css).
// Without an internet connection the tiles don't load, but routes and places
// still show.
import L from "leaflet";
import "leaflet/dist/leaflet.css";
import { useEffect, useRef } from "react";
import type { FlightData, Job, Leg, MapPlace } from "../api";

const TILES = "https://tile.openstreetmap.org/{z}/{x}/{y}.png";
const ATTRIBUTION = '&copy; <a href="https://www.openstreetmap.org/copyright">OpenStreetMap</a> contributors';

const css = (name: string) => getComputedStyle(document.documentElement).getPropertyValue(name).trim() || undefined;

export function JobMap({
  places,
  route,
  routeKey,
  nextLeg,
  others = [],
  onSelect,
  flight,
}: {
  places: MapPlace[];
  route: Leg[] | null;
  routeKey: string | null; // re-fit the view when this changes
  nextLeg?: number | null; // for the active job: legs before this are done
  others?: Job[];
  onSelect?: (jobId: string) => void;
  flight?: FlightData | null;
}) {
  const el = useRef<HTMLDivElement>(null);
  const map = useRef<L.Map | null>(null);
  const layers = useRef<L.LayerGroup | null>(null);
  const plane = useRef<L.Marker | null>(null);

  // Create the map once.
  useEffect(() => {
    if (!el.current) return;
    const m = L.map(el.current, { zoomControl: true, attributionControl: true, zoomSnap: 0.25 }).setView([50.3, -5.2], 9);
    L.tileLayer(TILES, { attribution: ATTRIBUTION, maxZoom: 18 }).addTo(m);
    layers.current = L.layerGroup().addTo(m);
    map.current = m;
    const ro = new ResizeObserver(() => m.invalidateSize());
    ro.observe(el.current);
    return () => {
      ro.disconnect();
      m.remove();
      map.current = null;
    };
  }, []);

  // Places, other offers and the selected route.
  useEffect(() => {
    const g = layers.current;
    if (!g) return;
    g.clearLayers();
    const accent = css("--accent") ?? "#2ec4b6";
    const text = css("--text") ?? "#e8eef2";
    const muted = css("--muted") ?? "#9fb3c2";

    for (const p of places) {
      if (p.kind === "landmark") {
        L.circleMarker([p.lat, p.lon], { radius: 2.5, color: muted, weight: 0, fillOpacity: 0.7 })
          .bindTooltip(p.name, { direction: "top", className: "map-tip" })
          .addTo(g);
      } else {
        L.circleMarker([p.lat, p.lon], {
          radius: 5,
          color: text,
          weight: 1.5,
          fillColor: p.kind === "heliport" ? "transparent" : text,
          fillOpacity: p.kind === "heliport" ? 0 : 0.35,
        })
          .bindTooltip(`<b>${p.name}</b><br>${p.note}`, { direction: "top", className: "map-tip" })
          .addTo(g);
      }
    }

    for (const j of others) {
      L.polyline(
        j.legs.map((l) => [l.lat, l.lon] as [number, number]),
        { color: text, weight: 2, opacity: 0.18, interactive: !!onSelect },
      )
        .on("click", () => onSelect?.(j.id))
        .bindTooltip(j.title, { sticky: true, className: "map-tip" })
        .addTo(g);
    }

    if (route && route.length) {
      const done = nextLeg ?? 0;
      const pts = route.map((l) => [l.lat, l.lon] as [number, number]);
      if (done > 0) L.polyline(pts.slice(0, done + 0), { color: muted, weight: 3, opacity: 0.8, dashArray: "4 6" }).addTo(g);
      L.polyline(pts.slice(Math.max(0, done - 1)), { color: accent, weight: 3.5, opacity: 0.95 }).addTo(g);
      const seen = new Set<string>();
      route.forEach((l, i) => {
        if (i === route.length - 1 && l.name === route[0].name && done < i) return; // round trip: base drawn once
        const key = `${l.name}-${i}`;
        if (seen.has(key)) return;
        seen.add(key);
        const isDone = nextLeg != null && i > 0 && i < done;
        const isNext = nextLeg != null && i === done;
        const label = i === 0 ? "" : isDone ? "✓" : String(i);
        L.marker([l.lat, l.lon], {
          icon: L.divIcon({
            className: "",
            html: `<div class="map-leg ${i === 0 ? "start" : ""} ${isDone ? "done" : ""} ${isNext ? "next" : ""}">${label}</div>`,
            iconSize: [24, 24],
            iconAnchor: [12, 12],
          }),
          keyboard: false,
        })
          .bindTooltip(`<b>${i === 0 ? "Start" : `${i}.`} ${l.name}</b><br>${l.action}`, { direction: "top", offset: [0, -10], className: "map-tip" })
          .addTo(g);
      });
    }
  }, [places, route, nextLeg, others, onSelect]);

  // Fit the view to the selected route.
  useEffect(() => {
    const m = map.current;
    if (!m || !route || !route.length) return;
    const b = L.latLngBounds(route.map((l) => [l.lat, l.lon] as [number, number]));
    m.fitBounds(b.pad(0.25), { maxZoom: 11, animate: false });
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [routeKey]);

  // The aircraft, moved on every live update.
  useEffect(() => {
    const m = map.current;
    if (!m) return;
    const ok = flight && flight.latitude != null && flight.longitude != null;
    if (!ok) {
      plane.current?.remove();
      plane.current = null;
      return;
    }
    const pos: [number, number] = [flight.latitude!, flight.longitude!];
    const hdg = Math.round(flight.heading_mag_deg ?? 0);
    const html = `<div class="map-plane" style="transform: rotate(${hdg}deg)"><svg viewBox="0 0 24 24" width="22" height="22"><path d="M12 2 L19 20 L12 16 L5 20 Z"/></svg></div>`;
    if (!plane.current) {
      plane.current = L.marker(pos, { icon: L.divIcon({ className: "", html, iconSize: [22, 22], iconAnchor: [11, 11] }), interactive: false, zIndexOffset: 1000 }).addTo(m);
    } else {
      plane.current.setLatLng(pos);
      const node = plane.current.getElement()?.querySelector(".map-plane") as HTMLElement | null;
      if (node) node.style.transform = `rotate(${hdg}deg)`;
    }
  }, [flight?.latitude, flight?.longitude, flight?.heading_mag_deg]);

  return <div ref={el} className="job-map" role="region" aria-label="Map of the job route" />;
}
