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
- `farfield/fakesim.py`: the fake sim, with a scripted flight plus manual mode for the flight emulator.
- `farfield/fake_xplane.py`: a pretend X-Plane web API, used by tests and `./run.sh fake-xplane`.
- `farfield/models.py`: data shapes, matching `frontend/src/data/mock.ts`.
- `tests/`: run them with `./run.sh test`.

## frontend/

- `src/App.tsx`: the layout, tabs, keyboard shortcuts.
- `src/screens/`: one file per tab.
- `src/components/`: top bar, nav, live strip, flight emulator, small UI pieces.
- `src/data/mock.ts`: all the fake career data in one place (swapped for real data in milestone 2).
- `src/styles.css`: every colour is a CSS variable at the top.
