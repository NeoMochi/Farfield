# Farfield app: build brief (milestone 1)

This is the brief for building the first version of the Farfield career app. Read `README.md` and `docs/design.md` first for the overall idea.

## Goal of milestone 1

Prove the whole chain works and set up the look of the app:

1. The app connects to a running X-Plane 12 and shows live flight data.
2. The main menu exists with the final look and navigation, filled with **fake data** for now.
3. A fake X-Plane mode lets everything be developed and tested without the sim running.

No real jobs, money or saving yet. That's milestone 2.

## The person you're building for

- Not a professional developer. Comfortable with a terminal, VS Code and GitHub, but needs clear, copy-paste run instructions.
- Runs **CachyOS (Arch-based Linux)** with the niri Wayland compositor.
- Currently runs the **Windows build of X-Plane 12 under Proton**. Will move to native Linux X-Plane 12 later. The app must work with both without changes.
- Every change should leave the app runnable with one command. Keep `README.md`'s "How to run" section up to date.

## Architecture

```
X-Plane 12  <-- web API (REST + WebSocket, localhost) -->  Backend (Python)  <-- HTTP + WebSocket -->  UI (browser)
```

- **Backend:** Python 3.12+, FastAPI, run with uvicorn. Talks to X-Plane, holds game state, serves the UI. Python because the later X-Plane plugin (XPPython3) is also Python.
- **UI:** TypeScript + React + Vite. Served by the backend in production, Vite dev server during development. Opens in a normal browser at `http://localhost:<port>`; can be wrapped as a desktop window later (Tauri or similar), not now.
- **Why a backend and not the browser talking to X-Plane directly:** avoids CORS and connection issues, keeps one place for game state and saves, and lets the UI work from a tablet on the same network later.

### Folder layout

```
app/
  backend/      FastAPI app, X-Plane client, fake sim
  frontend/     React + Vite UI
```

## Connecting to X-Plane

Use X-Plane 12's built-in local web API. **Check the current official docs before writing the client** (developer.x-plane.com, "X-Plane web API"): confirm the port, the REST and WebSocket endpoints, how datarefs are looked up by name to get their IDs, how to subscribe to value updates, and any setting that has to be enabled in X-Plane for incoming connections. Don't rely on memory for these details.

- Proton note: the Windows build under Proton listens on the Linux machine's localhost, so `localhost` works the same for both builds. Make the host and port configurable anyway (env var or settings file) in case it doesn't.
- Prefer the WebSocket subscription for live values; fall back to REST polling (about 2–5 times a second) if needed.
- Handle X-Plane not running or being restarted: show "Not connected", keep retrying every few seconds, never crash.

### Data to read for milestone 1

Look up the exact dataref names in the docs or X-Plane's DataRefs list; these are the values needed, not guaranteed names:

| What | Why |
| --- | --- |
| Latitude, longitude | Position, nearest airport later |
| Altitude MSL and above ground | Flight state |
| Groundspeed, indicated airspeed | Display |
| Heading | Display |
| On the ground (any wheel or skid) | Detecting takeoff and landing |
| Aircraft ICAO / type and file name | Detecting which aircraft is loaded |
| Fuel on board (total) | Fuel tracking |
| Engines running | Flight state |
| Sim paused | Don't count time while paused |

### Fake X-Plane mode

A built-in fake sim (`FARFIELD_FAKE_SIM=1` or a toggle in Settings) that produces the same data shape: sitting on the ground at Newquay (EGHQ) in an R22, then a scripted short flight (start engine, lift off, fly a loop, land). The UI should not know or care whether data is real or fake.

## Screens for milestone 1

The Home screen mockup is `docs/reference/home-mockup.html` (open it in a browser). Reference frames from Flightworks are in `docs/reference/flightworks/`, described in `docs/reference/flightworks.md`.

The look is modelled on the Roblox game Flightworks: a dark, slightly translucent "glass" UI over a hangar backdrop, top navigation tabs, rounded panels, clear hierarchy. It should feel calm and modern, not cluttered or gamey.

### Global layout

- **Top bar:** company name ("Farfield Airwork" as placeholder, editable later), small breadcrumb line above it (base name, hangar size, reputation), balance pill in real money (for example `£18,450`).
- **Nav tabs:** Home · Jobs · Today · Fleet · Hangar · Shop · Pilot · Settings. Number keys 1–8 switch tabs.
- **Connection badge** in a corner: green "X-Plane connected", amber "Fake sim", grey "Not connected".
- **Backdrop:** a subtle dark gradient or hangar-style image for now; real hangar art later.

### Home (the only screen that must be fully laid out)

- **Next job card** (bottom left): job title, client, tags (for example SURVEY, FEATURED), "You'll earn", distance, flight time, buttons "Fly this job" and "More jobs".
- **Next goal card** (top right): for example "Get the 2-bay hangar", progress bar, one line of progress text, small "See goals" button. Keep this card compact.
- **Fleet card** (bottom right): the one aircraft in the single-bay hangar as a full-width tile (registration, type, fuel, hours); no "Add aircraft" tile while there is only one bay, buttons "Fly C-FFZB", "Walk around" (disabled), "Go to aircraft".
- **Live flight strip:** small panel showing the live data from X-Plane (aircraft, altitude, speed, heading, on ground or airborne, fuel). This is the proof the connection works.

### Other tabs

Placeholder panels with the tab's title and a one-line description of what will go there, in the same style. Settings must already have: X-Plane host and port, fake sim on/off, units (kg/lb, nm/km), currency (GBP, USD, EUR, SEK, CAD; default GBP). Currency lives only in Settings, not the top bar.

## Visual design

- Dark theme. Background near-black blue-grey; panels slightly lighter, about 85–90% opaque, 12–16 px corner radius, subtle 1 px border.
- One accent colour (a calm teal or blue) for primary buttons and highlights; white primary buttons on dark panels like Flightworks.
- Status colours: green good, amber warning, red critical.
- Type: a clean sans-serif (Inter or similar). Numbers in tabular figures so values don't jump around.
- Spacing on an 8 px grid. Respect a "UI size" setting later (small / normal / large).
- Use CSS variables for all colours so themes are easy later.

## Data shapes (for the fake data)

Keep these in one place (`frontend/src/data/mock.ts` and matching backend models) so milestone 2 can swap them for real ones.

- **Company:** name, balance (stored in GBP, shown in the chosen currency), base ICAO, hangar size, reputation.
- **Aircraft:** id, registration, type name, category (piston heli, turbine heli, twin heli, piston single, piston twin, turboprop, jet), fuel now / max, hours, X-Plane aircraft file path.
- **Job:** id, title, client, type tags, pay, estimated costs, distance (nm), estimated flight time, legs (list of waypoints with name, lat, lon, action), required equipment, required aircraft category.
- **Goal:** title, description, progress (0–1), reward text.

## Out of scope for milestone 1

- Real job generation, payments, saving progress
- Loading aircraft, setting fuel, writing flight plans (needs the plugin later)
- Maps (the job map comes in milestone 2)
- Desktop packaging, installers, Windows or macOS builds

## Done means

- One command starts everything (for example `./run.sh`, or a `make dev`), documented in `README.md` with setup steps for CachyOS (`pacman` / `uv` / `npm` as needed).
- With X-Plane running, the live flight strip updates as you fly.
- With X-Plane closed, the app shows "Not connected" and recovers on its own when the sim starts.
- With fake sim on, the scripted flight plays and the strip updates.
- Home screen matches the layout above; other tabs show styled placeholders.
- Basic tests for the X-Plane client's parsing and reconnect logic, using the fake sim.
