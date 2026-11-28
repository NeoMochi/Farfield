# Farfield design

The full design for Farfield. `docs/app-brief.md` is the brief for what to build first; this file is the bigger picture it fits into.

## Overview

A career mode for X-Plane 12: run a small aviation company, fly real jobs and grow from one aircraft in a one-bay hangar to a mixed fleet. It takes the menu and career loop of Roblox's Flightworks (see `docs/reference/flightworks.md`) and puts it on top of X-Plane's flight model.

- **Aircraft:** helicopters, small planes, bush and regional turboprops, business jets at the top.
- **Feel:** casual but realistic; one menu for jobs, fleet, hangar, licences and logbook.
- **Scope:** its own project, separate from the owner's virtual airline (Insert Destination Here).
- **Gap it fills:** X-Plane 12 has no built-in career mode; existing add-ons are rescue-only, fixed-wing airline managers, or Windows-only.

## Architecture

- **Career app (separate UI):** menu, jobs, money, fleet, hangar, licences, logbook and save data. Its own window, a browser, a second screen or a tablet.
- **Link to X-Plane, now:** X-Plane 12's built-in local web API. Works with the Windows build under Proton (Proton shares localhost with Linux); nothing installed inside X-Plane. Enough for reading position, aircraft, fuel and on-ground state, and for tracking jobs.
- **Link to X-Plane, later:** a small XPPython3 plugin for what the web API can't do: loading aircraft, variant and livery; setting fuel and payload; writing flight plans into the Garmin; putting the aircraft back where it was saved. After the switch to native Linux X-Plane 12.
- The career app stays the same either way; only the link changes.

## Core features

- **Jobs:** sightseeing, survey and photo flights, passengers and charter, cargo, sling loads, medevac, search and rescue, skydiving drops, bush freight. Each shows pay, estimated costs, distance, wind and route legs before you accept.
- **Company:** money in a real currency (chosen in Settings, default GBP), an upgradable hangar (one bay → two bays → maintenance hangar), reputation and standing with local clients.
- **Fleet:** each aircraft keeps its fuel, hours, condition and position between flights. Starts with one slot.
- **Licences and type ratings:** a career ladder plus checkrides to unlock aircraft classes.
- **Fly button:** loads the right aircraft, variant and livery where it's parked, with fuel and payload set and the flight plan in the GPS (plugin).
- **Auto flight plan:** accepted jobs load into the Garmin as named waypoints. Default 430/530-style units, the G1000 and add-ons using X-Plane's own nav system; custom GPS add-ons handled case by case.
- **Upgrades that change the real aircraft:** avionics (steam to glass, by loading a different variant or setting the add-on's options), cargo hook, hoist, floats, skis, tundra tyres, gravel kit. Equipment unlocks job types: no hook, no sling jobs.
- **Liveries:** picked from whatever is installed in each aircraft's liveries folder. Nothing to buy.

## Aircraft and career ladder

The owner's hangar already covers every tier except a proper bizjet.

| Tier | Helicopters | Planes | Typical jobs |
| --- | --- | --- | --- |
| Start | Default R22 | Default C172 (steam, then G1000) | Training, first cheap jobs |
| Step up | CowanSim 206B3, 500E | Seneca I → Seneca II, PA46 | Sightseeing, photo, survey, private charter |
| Utility / bush | CowanSim L3, H125, EC130B4 | PA31-350, PC-6, Short SC7 Skyvan, Grand Caravan, DHC-6 Twin Otter | Sling loads, lodge transfers, short strips, skydiving, cargo, floats |
| Twin / turboprop | AW109 | PC-12 | Medevac, VIP and premium charter |
| Top | AW139 | Saab 340, AN-24, DHC-4 Caribou (C-7A), default Citation X | Offshore, SAR, group charter, freight, heavy STOL cargo, jet charter |

Integration order:

1. Default Laminar aircraft (free; the C172 steam/G1000 pair is a ready-made avionics upgrade).
2. The owner's helicopters. CowanSim models may share enough setup that one integration covers several.
3. Thranda DGS range (PC-6, Grand Caravan, PC-12 owned): they share the ThrandaPad options app, so one integration could cover many aircraft. First test: can those options be set from outside the tablet?
4. AFL products and anything that ships avionics as separate variants.

Possible later buys: Aerobask Phenom 300 (bizjet tier), DHC-5 Buffalo, a DC-3.

## Bush and northern ops

An Ice Pilots-style side: bigger aircraft into small, often gravel or dirt strips. X-Plane's airport data marks each runway's surface, so jobs can pick rough strips on purpose.

- Runway limits: strip length and surface checked against aircraft and load; too heavy means offloading or declining.
- Gear upgrades (gravel kit, tundra tyres, skis, floats) unlock unpaved, snow and water jobs.
- Rough strips wear aircraft faster and raise maintenance costs, but pay more.
- Cold-weather ops: de-icing and preheat costs, fuel not at every strip, seasonal ice runways.
- Cargo: fuel drums, mining equipment, groceries for remote communities, bad-weather medevac.

## Starting regions and bases

A new company picks a region and base. Every starter base needs a decent runway, room for helicopters and space for the hangar to grow.

| Region | Starter base | Flavour |
| --- | --- | --- |
| Cornwall & Scilly | Newquay (EGHQ) | Island hops, coastal tours, survey, offshore heli work |
| Scottish Highlands & Islands | Inverness (EGPE) | Short island strips, Barra beach, mountain rescue |
| Canadian North | Yellowknife (CYZF) | Gravel strips, remote cargo, cold ops |
| Alaska | Merrill Field (PAMR) | Bush strips, floats (Lake Hood later), lodges, mail runs |
| Nordic | Bergen Flesland (ENBR) | Fjords, offshore heli hub, islands, medevac, seaplanes |
| Swiss / French Alps | Sion (LSGS) | Sling loads, altiports, mountain rescue |
| Caribbean | St Maarten (TNCM) | Short hot-weather strips, island charter, St Barths |
| Papua New Guinea | Mount Hagen (AYMH) | Sloped dirt strips, mountains |

- Start options: helicopter, plane or mixed operator; easy (cash, paid-off aircraft) or hard (loan, tired aircraft).
- Anywhere mode: any airport passing the same runway, surface and helipad checks.
- Expansion: open more bases later.
- Smaller bases (Land's End EGHC, Oban) as hard-mode starts or expansions.

## Saving, failures and maintenance

**Career save** (automatic after every job and on quit):

- Company: money, reputation, hangar, licences and type ratings.
- Each aircraft: position (lat, lon, heading, airport or landing site), fuel, payload, hours, condition, damage and active failures.
- Jobs in progress: which legs are done, so multi-leg jobs resume mid-way.
- On Fly, the aircraft loads where it was left, in the same state. One left away from base can be flown or brought home for a fee.
- Reading position works now (web API); putting the aircraft back needs the plugin.

**Failures:**

- Use X-Plane's built-in failure system.
- Wear-based: risk rises with hours since last maintenance.
- Damage from flying: hard landings, overspeed, overtorque, rotor overspeed and hot starts carry over until repaired.
- Checkrides can trigger failures (for example an engine failure for an autorotation).
- Difficulty: off, realistic, hard.
- Some add-ons ignore X-Plane's failures; support varies by aircraft.

**Maintenance:**

- Scheduled checks (for example 100-hour inspections) cost money and take the aircraft out of service.
- Skipping checks raises failure risk; repairs cost money and time.

## Build order

1. Connection test and Home screen (`docs/app-brief.md`).
2. Core job loop in one region with default aircraft.
3. Fleet, hangar and career save (including position).
4. Plugin: Fly button, flight plans into the Garmin, restoring saved position (after switching to native Linux X-Plane 12).
5. Own helicopters, Thranda DGS integration and upgrades.
6. Licences, type ratings, checkrides, failures and maintenance.
7. More regions, bush ops, anywhere mode, expansion bases.

## Open questions

- Launch with two or three polished regions, or include anywhere mode from day one?
- Which region is built first (Cornwall or Nordic)?
- Can Thranda's aircraft options be set from outside the ThrandaPad?
- Which AFL products are owned?
