# Career app

The separate UI: menu, jobs, fleet, hangar, licences, logbook and save data. Talks to X-Plane 12 through its local web API. To run it, see "How to run" in the main `README.md`.

```
X-Plane 12  <-- web API (REST + WebSocket) -->  backend (Python, FastAPI)  <-- HTTP + WebSocket -->  frontend (React, in the browser)
```

## backend/

- `farfield/main.py`: the web server. API routes plus serving the built UI.
- `farfield/hub.py`: picks the data source (X-Plane or the fake sim) and pushes live state to the UI.
- `farfield/xplane/client.py`: X-Plane web API client. It looks up dataref IDs, subscribes over WebSocket, falls back to REST polling, and reconnects forever.
- `farfield/xplane/datarefs.py`: the datarefs we read. Each one was checked against X-Plane's official list.
- `farfield/xplane/parse.py`: pure parsing and unit conversion, which makes it easy to test.
- `farfield/career/`: the career.
  - `region.py`: Cornwall & Scilly airports (runways from OurAirports), landmarks and clients.
  - `aircraft.py`: the default aircraft types (R22, C172, C172 G1000) and recognising which one is loaded.
  - `generator.py`: makes job offers (sightseeing, survey/photo, charter, cargo) that fit the aircraft.
  - `tracker.py`: follows the active job from live flight data: start checks, legs, landings, failures.
  - `career.py`: company money and reputation, accepting, cancelling and paying jobs, saving to `saves/career.json`.
- `farfield/fakesim.py`: the fake sim, with a scripted flight, manual mode, and a mode that flies the active job.
- `farfield/fake_xplane.py`: a pretend X-Plane web API, used by tests and `./run.sh fake-xplane`.
- `farfield/models.py`: data shapes, matching `frontend/src/data/mock.ts`.
- `tests/`: run them with `./run.sh test`.

## frontend/

- `src/App.tsx`: the layout, tabs, keyboard shortcuts.
- `src/screens/`: one file per tab.
- `src/components/`: top bar, nav, live strip, flight emulator, small UI pieces.
- `src/career.tsx`: the career (company, fleet, jobs) shared by every screen.
- `src/components/JobMap.tsx`: the jobs map (Leaflet with OpenStreetMap tiles, darkened in CSS).
- `src/data/mock.ts`: fake data for screens that aren't built yet (Today extras, Hangar, Shop, Pilot).
- `src/styles.css`: every colour is a CSS variable at the top.
