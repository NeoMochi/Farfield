# xp12-career-mode

A career and jobs mode for X-Plane 12. Run a small aviation company, fly real jobs and grow from one aircraft in a one-bay hangar to a mixed fleet of helicopters, small planes, bush and regional turboprops, and business jets.

The idea: the menu and career loop of Roblox's Flightworks, on top of X-Plane's flight model.

> Status: planning. Nothing to install yet.

## How it fits together

- **Career app** (`app/`): a separate UI with the menu, jobs, money, fleet, hangar, licences, logbook and save data. Runs natively on Linux, in its own window, a browser, a second screen or a tablet.
- **Link to X-Plane, now:** X-Plane 12's built-in local web API. Works with the Windows build under Proton, and needs nothing installed inside X-Plane.
- **Link to X-Plane, later** (`plugin/`): a small XPPython3 plugin for loading aircraft, variants and liveries, setting fuel and payload, and writing flight plans into the Garmin.

## Planned features

- Jobs: sightseeing, survey, photo, charter, cargo, sling loads, medevac, SAR, skydiving drops, bush freight
- Company: credits, upgradable hangar, reputation, persistent fleet (fuel, hours, condition)
- Licences, type ratings and checkrides
- One-click "Fly" that loads the right aircraft, livery, fuel and flight plan
- Upgrades that change the real aircraft: avionics, hook, hoist, floats, skis, tundra tyres, gravel kit
- Liveries picked from whatever is installed
- Bush and northern ops: gravel strips, runway limits, cold-weather costs
- Starting regions: Cornwall & Scilly, Scottish Highlands, Canadian North, Alaska, Nordic, Alps, Caribbean, Papua New Guinea, plus anywhere mode

## Build order

1. Connection test: read position, aircraft and fuel from X-Plane's web API and show them in a basic UI
2. Core job loop in one region with default aircraft
3. Fleet, hangar and save data
4. Plugin: Fly button and flight plans into the Garmin (after switching to native Linux X-Plane 12)
5. Own helicopters, then the Thranda DGS integration and upgrades
6. Licences, type ratings and checkrides
7. More regions, bush ops, anywhere mode, expansion bases

See `docs/design.md` for more.
