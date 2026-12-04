# Farfield

**A career and jobs mode for X-Plane 12.** Start a small aviation company with one aircraft in a one-bay hangar, take real jobs around a real region, earn money and reputation, and grow into a mixed fleet of helicopters, small planes, bush and regional turboprops, and business jets.

The idea is the menu and career loop of Roblox's Flightworks, on top of X-Plane's flight model. X-Plane 12 has no career mode of its own, and the add-ons that exist are either rescue-only, fixed-wing airline managers, or Windows-only. Farfield aims to be casual but realistic: one menu for jobs, fleet, hangar, licences and logbook, and the actual flying done in X-Plane.

> **Status (December 2026):** milestones 1 and 2 are built. The career app reads live flight data from X-Plane 12 (or from a built-in fake sim), and the core job loop works in Cornwall & Scilly with X-Plane's default R22 and C172: pick a job, fly it, get paid. Jump to [How to run](#how-to-run) to try it, and [Flying a job](#flying-a-job) for how jobs work.

## Contents

- [What you'll be able to do](#what-youll-be-able-to-do)
- [How it fits together](#how-it-fits-together)
- [Roadmap](#roadmap)
- [Aircraft and career ladder](#aircraft-and-career-ladder)
- [Regions and bases](#regions-and-bases)
- [Bush and northern ops](#bush-and-northern-ops)
- [Saving, failures and maintenance](#saving-failures-and-maintenance)
- [Open questions](#open-questions)
- [How to run](#how-to-run)

## What you'll be able to do

- **Pick up jobs:** sightseeing, survey and photo flights, passengers and charter, cargo, sling loads, medevac, search and rescue, skydiving drops and bush freight. Each job shows its pay, estimated costs, distance, wind and route legs before you accept it.
- **Fly them in X-Plane:** Farfield follows the flight live, ticks off each leg as you take off and land, checks you're in the right aircraft, and pays out at the end with a result screen (fuel used, flight time, landing quality).
- **Run a company:** money in a real currency (GBP by default, changeable in Settings), reputation with local clients, and a hangar that grows from one bay to two bays to a full maintenance hangar.
- **Build a fleet:** buy and sell aircraft. Each one keeps its fuel, hours, condition and position between flights, so where you leave it is where you'll find it.
- **Climb a career ladder:** licences, type ratings and checkrides unlock bigger aircraft and better-paying work.
- **Press Fly:** one button loads the right aircraft, variant and livery where it's parked, with fuel and payload set and the job's route already in the Garmin.
- **Upgrade the real aircraft:** avionics (steam gauges to glass), cargo hook, hoist, floats, skis, tundra tyres and gravel kit. Upgrades change the aircraft you actually fly, and equipment unlocks job types: no hook, no sling jobs.
- **Use your own liveries:** picked from whatever is installed in each aircraft's liveries folder. Nothing to buy.
- **Go bush flying:** rough gravel and dirt strips, runway limits, cold-weather costs and seasonal ice runways.
- **Start anywhere:** eight hand-picked starting regions, an anywhere mode, and extra bases as the company grows.

## How it fits together

- **Career app** (`app/`): a separate UI with the menu, jobs, money, fleet, hangar, licences, logbook and save data. A Python (FastAPI) backend with a React frontend. It runs natively on Linux and can sit in its own window, a browser, a second screen or a tablet.
- **Link to X-Plane, now:** X-Plane 12's built-in local web API (12.1.1 or newer). It works with the Windows build under Proton, because Proton shares `localhost` with Linux, and needs nothing installed inside X-Plane. It's enough to read position, aircraft, fuel and on-ground state, and to track jobs.
- **Link to X-Plane, later** (`plugin/`): a small XPPython3 plugin for what the web API can't do: loading aircraft, variant and livery, setting fuel and payload, writing flight plans into the Garmin, and putting an aircraft back where it was saved. This comes after the switch to native Linux X-Plane 12.
- **Fake sim:** a built-in pretend flight (and a pretend X-Plane web API) so everything can be built and tested without X-Plane running.
- The career app stays the same either way; only the link to X-Plane changes.

Target platform is CachyOS (Arch-based Linux) with X-Plane 12 running as the Windows build under Proton for now, and the native Linux build later.

## Roadmap

Seven milestones. The live task tracker is kept in Notion; this is a snapshot of it.

### ✅ Milestone 1: connection test and Home screen (done)

- [x] Python backend and one-command start (`./run.sh`, plus `dev`, `test`, `fake-xplane`, `--fake` and `--xplane`)
- [x] X-Plane web API client: WebSocket with a REST fallback, auto-reconnect every 3 seconds, and clear "Not connected" and "no flight loaded" states. All 14 datarefs checked against X-Plane's official list.
- [x] Fake sim: a scripted R22 flight at Newquay, plus a manual mode
- [x] Pretend X-Plane web API for testing without the sim
- [x] Home screen: next job, current goal, fleet tile and live flight strip
- [x] Jobs, Today, Fleet, Hangar, Shop and Pilot tabs with sample data
- [x] Settings: fake sim on or off, X-Plane address, units and currency
- [x] Flight emulator panel (press **E**)
- [x] Backend tests and run instructions
- [x] Tested against real X-Plane 12 under Proton
- [x] Commit `package-lock.json`

### 🛠️ Milestone 2: core job loop in one region (built, testing with X-Plane)

First region: **Cornwall & Scilly**, flying from **Newquay (EGHQ)**, with the default aircraft.

- [x] Pick the first region and starter base
- [x] Airport and landing-site data for the region: runway length, surface and helipads, from OurAirports (reading X-Plane's own airport data comes with anywhere mode)
- [x] Default aircraft list with categories and equipment (R22, C172 steam and C172 G1000), matched to the loaded aircraft
- [x] Job generator for the starter job types: sightseeing, survey and photo, passenger charter and light cargo, each with pay, costs, distance, legs and the aircraft type or equipment it needs
- [x] Replace the sample jobs in the app with real generated jobs
- [x] Jobs map showing jobs and their route legs
- [x] Accept a job and show it as active on Home and in the Today tab
- [x] Track a job in flight from position, on-ground and paused state: legs, take-off and landing
- [x] Check the right aircraft is loaded for the job
- [x] Complete a job: pay, costs, and a result screen with fuel used, flight time and landing quality
- [x] Company money and reputation update after each job
- [x] Cancel or fail a job
- [x] The fake sim can fly a generated job end to end
- [x] Tests for job generation and job tracking
- [x] Update this README for the job loop

### Milestone 3: fleet, hangar and career save

- [ ] Career save: automatic after every job and on quit
- [ ] Aircraft keep fuel, hours, condition and position between flights
- [ ] Multi-leg jobs resume mid-way
- [ ] Hangar upgrades: one bay, two bays, maintenance hangar
- [ ] Buy and sell aircraft; fleet slots
- [ ] Bring an aircraft home from away for a fee
- [ ] Goals with progress (for example, "get the two-bay hangar")

### Milestone 4: the X-Plane plugin

- [ ] XPPython3 plugin that talks to the career app
- [ ] Fly button: load aircraft, variant and livery where it's parked
- [ ] Set fuel and payload from the job
- [ ] Write job flight plans into the Garmin as named waypoints (430/530-style units and the G1000; custom GPS add-ons case by case)
- [ ] Restore an aircraft's saved position
- [ ] Liveries picked from each aircraft's installed liveries

### Milestone 5: aircraft integrations and upgrades

- [ ] CowanSim helicopters (206B3, 500E, L3, H125, EC130B4); one integration may cover several
- [ ] Thranda DGS range (PC-6, Grand Caravan, PC-12), which share the ThrandaPad options app
- [ ] AFL products and other aircraft that ship avionics as separate variants
- [ ] Upgrades that change the real aircraft: avionics, hook, hoist, floats, skis, tundra tyres, gravel kit
- [ ] More job types: sling loads, medevac, SAR, skydiving and bush freight

### Milestone 6: licences, failures and maintenance

- [ ] Licences and type ratings career ladder
- [ ] Checkrides, which can trigger failures (for example, an engine failure for an autorotation)
- [ ] Failures using X-Plane's own failure system: wear-based, plus damage from how you fly. Difficulty off, realistic or hard.
- [ ] Scheduled maintenance and repairs (for example, 100-hour checks that take the aircraft out of service)
- [ ] Logbook

### Milestone 7: more regions and bush ops

- [ ] More starting regions and bases (see the table below)
- [ ] New company setup: region, operator type, easy or hard start
- [ ] Bush and northern ops: runway limits, rough strips, cold-weather costs
- [ ] Anywhere mode
- [ ] Expansion bases

## Aircraft and career ladder

Farfield starts with X-Plane's free default aircraft and works up through add-ons.

| Tier | Helicopters | Planes | Typical jobs |
| --- | --- | --- | --- |
| Start | Default R22 | Default C172 (steam, then G1000) | Training, first cheap jobs |
| Step up | CowanSim 206B3, 500E | Seneca I → Seneca II, PA46 | Sightseeing, photo, survey, private charter |
| Utility / bush | CowanSim L3, H125, EC130B4 | PA31-350, PC-6, Short SC7 Skyvan, Grand Caravan, DHC-6 Twin Otter | Sling loads, lodge transfers, short strips, skydiving, cargo, floats |
| Twin / turboprop | AW109 | PC-12 | Medevac, VIP and premium charter |
| Top | AW139 | Saab 340, AN-24, DHC-4 Caribou (C-7A), default Citation X | Offshore, SAR, group charter, freight, heavy STOL cargo, jet charter |

Integration order:

1. **Default Laminar aircraft.** Free, and the C172 steam and G1000 pair is a ready-made avionics upgrade.
2. **Helicopters.** CowanSim models may share enough setup that one integration covers several.
3. **Thranda DGS range.** They share the ThrandaPad options app, so one integration could cover many aircraft.
4. **AFL products** and anything that ships avionics as separate variants.

Possible later additions: Aerobask Phenom 300 (bizjet tier), DHC-5 Buffalo, a DC-3.

## Regions and bases

A new company picks a region and a base. Every starter base needs a decent runway, room for helicopters and space for the hangar to grow.

| Region | Starter base | Flavour |
| --- | --- | --- |
| **Cornwall & Scilly** (first) | Newquay (EGHQ) | Island hops, coastal tours, survey, offshore heli work |
| Scottish Highlands & Islands | Inverness (EGPE) | Short island strips, Barra beach, mountain rescue |
| Canadian North | Yellowknife (CYZF) | Gravel strips, remote cargo, cold ops |
| Alaska | Merrill Field (PAMR) | Bush strips, floats (Lake Hood later), lodges, mail runs |
| Nordic | Bergen Flesland (ENBR) | Fjords, offshore heli hub, islands, medevac, seaplanes |
| Swiss / French Alps | Sion (LSGS) | Sling loads, altiports, mountain rescue |
| Caribbean | St Maarten (TNCM) | Short hot-weather strips, island charter, St Barths |
| Papua New Guinea | Mount Hagen (AYMH) | Sloped dirt strips, mountains |

- **Start options:** helicopter, plane or mixed operator; an easy start (cash and a paid-off aircraft) or a hard one (a loan and a tired aircraft).
- **Anywhere mode:** any airport that passes the same runway, surface and helipad checks.
- **Expansion:** open more bases later. Smaller fields such as Land's End (EGHC) and Oban work as hard-mode starts or expansions.

## Bush and northern ops

An Ice Pilots-style side to the game: bigger aircraft into small, often gravel or dirt strips. X-Plane's airport data records each runway's surface, so jobs can pick rough strips on purpose.

- **Runway limits:** strip length and surface are checked against the aircraft and its load. Too heavy means offloading or declining.
- **Gear upgrades** (gravel kit, tundra tyres, skis, floats) unlock unpaved, snow and water jobs.
- **Rough strips** wear aircraft faster and raise maintenance costs, but pay more.
- **Cold-weather ops:** de-icing and preheat costs, fuel not available at every strip, seasonal ice runways.
- **Cargo:** fuel drums, mining equipment, groceries for remote communities, bad-weather medevac.

## Saving, failures and maintenance

**Career save**, automatic after every job and when you quit:

- Company: money, reputation, hangar, licences and type ratings.
- Each aircraft: position (latitude, longitude, heading, and the airport or landing site), fuel, payload, hours, condition, damage and active failures.
- Jobs in progress: which legs are done, so multi-leg jobs resume mid-way.
- When you press Fly, the aircraft loads where you left it, in the same state. One left away from base can be flown home or brought back for a fee.
- Reading position already works through the web API; putting the aircraft back needs the plugin.

**Failures:**

- Built on X-Plane's own failure system.
- Wear-based: the risk rises with hours since the last maintenance.
- Damage from flying: hard landings, overspeed, overtorque, rotor overspeed and hot starts carry over until repaired.
- Checkrides can trigger failures on purpose.
- Difficulty: off, realistic or hard.
- Some add-ons ignore X-Plane's failures, so support varies by aircraft.

**Maintenance:**

- Scheduled checks (such as 100-hour inspections) cost money and take the aircraft out of service.
- Skipping checks raises the failure risk; repairs cost money and time.

## Open questions

- [x] Which region is built first: Cornwall or Nordic? **Cornwall & Scilly**, decided 4 December 2026.
- [ ] Launch with two or three polished regions, or include anywhere mode from day one?
- [ ] Can Thranda's aircraft options be set from outside the ThrandaPad?
- [ ] Which AFL products are owned?

More detail on every decision is in [`docs/design.md`](docs/design.md), and the brief for the first build is in [`docs/app-brief.md`](docs/app-brief.md).

## How to run

### One-time setup on CachyOS

Open a terminal and install the three tools Farfield needs:

```bash
sudo pacman -S --needed uv nodejs npm git
```

Then get the code (skip this if you already have the folder):

```bash
git clone https://github.com/NeoMochi/farfield.git ~/Documents/FarField
```

### Start Farfield

```bash
cd ~/Documents/FarField
./run.sh
```

The first run downloads packages and takes a minute or two. After that, your browser opens at **http://localhost:8420**. Press **Ctrl+C** in the terminal to stop the app.

Farfield starts in **fake sim** mode, so it works without X-Plane. The badge in the top-right corner shows where the data is coming from:

| Badge | Meaning |
| --- | --- |
| 🟠 Fake sim | Built-in fake sim, no X-Plane needed |
| 🟢 X-Plane connected | Live data from X-Plane |
| ⚪ X-Plane: no flight loaded | X-Plane is running but still on its main menu |
| ⚪ Not connected | Can't reach X-Plane; Farfield keeps retrying every 3 seconds |

### Testing with the flight emulator (no X-Plane)

Press **E**, or click the badge, to open the **flight emulator**:

- **Scripted flight:** an R22 at Newquay starts up, lifts off, flies a 3 nm loop at 700 ft and lands. Click a phase (Take-off, Cruise, Approach…) to jump straight to it.
- **Manual:** turn the engine on, then drag the height, speed and heading sliders, or use the presets (Hover, Climb out, Cruise high, Land).
- **Time:** pause, or speed up to 10×. **Refuel to full** and **Back to Newquay** reset things.

The live strip on Home (and the Fleet screen) updates as the emulated flight moves. Number keys **1–8** switch tabs.

### Flying a job

Your company, Farfield Airwork, has one aircraft (G-FRFD) based at Newquay (EGHQ). Jobs are generated around Cornwall and the Isles of Scilly for whichever aircraft you have: sightseeing tours, survey and photo flights, passenger charters and light cargo.

1. Open the **Jobs** tab (press **2**). Pick an offer on the left to see its route on the map, the pay, the estimated costs and the legs. Click **Accept job**.
2. **In X-Plane**, start a flight at the job's first airport in the right aircraft. The job panel tells you which: for example *Newquay (EGHQ)* in the *Robinson R22 Beta II*. (Farfield can't load the aircraft for you yet; that comes with the plugin in milestone 4.) When you're on the ground there, the panel says **Ready**.
3. **Take off.** The job starts. The panel and the map show the next leg, its distance and bearing (true). Fly over each waypoint (within about 0.7 nm) and land where it says land. Come to a stop to finish a landing.
4. When you stop at the last leg, the **Job complete** screen shows your pay, landing bonus, fuel, running costs and landing fees, and how your reputation changed. The money goes on your balance.

Good to know:

- **Landings:** under 120 ft/min is *Butter* (+10% pay), under 240 *Smooth* (+5%), then *Firm*, *Hard* (−10%) and *Very hard* (−25%). 900 ft/min or more damages the aircraft and the job fails.
- **A job fails** if you change aircraft or reload the flight (the aircraft jumps) in the middle of it.
- **Cancelling** is free before take-off. After take-off it costs 20% of the pay plus what you've flown, and a bit of reputation.
- **Charters and cargo are one way:** afterwards your aircraft is at the destination, and the new offers start from there (there's always one back to Newquay).
- **Pausing X-Plane** stops the job clock.
- **Change aircraft:** **Settings › Career › Your aircraft** swaps G-FRFD between the R22, the C172 and the C172 G1000 (the real fleet arrives in milestone 3). **New career** starts again from scratch.
- The career is saved in `saves/career.json` after every change, so money, reputation and an active job survive a restart.
- The map background needs an internet connection; the routes and airports show without it.

**Try it without X-Plane:** with the fake sim on, accept a job and click **Let the fake sim fly it** (or press **E** and choose **Fly the job**). Set the speed to **20×** in the emulator to watch a whole job in a couple of minutes.

### Testing with X-Plane 12 under Proton

You need X-Plane **12.1.1 or newer**, since that's when the web API was added. It's built into X-Plane, so there's nothing to install inside the sim.

1. **Start X-Plane** from Steam, the same way you normally do. Load a flight and wait until you're in the cockpit.
2. **Check the web API is allowed:** in X-Plane, open **Settings › Network** and make sure **"Disable incoming traffic"** is **not** ticked.
3. **Check X-Plane is answering.** In a terminal, run:

   ```bash
   curl http://localhost:8086/api/capabilities
   ```

   You should see something like `{"api":{"versions":["v1","v2",…]},"x-plane":{"version":"12.x.x"}}`. Proton shares `localhost` with Linux, so this address works the same as with native X-Plane. If you get "Connection refused", see the troubleshooting below.
4. **Start Farfield pointed at X-Plane:**

   ```bash
   ./run.sh --xplane
   ```

   Or start it normally, open **Settings › Connection**, and set **Fake sim** to **Off**. That choice is saved.
5. The badge turns green (**X-Plane connected**) and the live strip on Home shows your aircraft, altitude, speed, heading, fuel and engine state. Take off and watch it change, then pause X-Plane and check that the strip says **Paused**.
6. **Reconnect test:** quit X-Plane. Within a few seconds Farfield shows **Not connected**. Start X-Plane again and load a flight; Farfield reconnects on its own with no restart needed.

**Troubleshooting**

- *Connection refused:* make sure X-Plane is fully loaded (not still on the splash screen), and re-check step 2.
- *You changed X-Plane's port:* if you added `--web_server_port=NNNN` to Steam's launch options, enter that port in **Settings › Connection › X-Plane address**, or start with `XPLANE_PORT=NNNN ./run.sh --xplane`.
- *"X-Plane: no flight loaded":* X-Plane has no flight data until a flight is loaded. Start a flight.
- *Checking the X-Plane code without X-Plane:* run `./run.sh fake-xplane` in one terminal (a pretend X-Plane web API on port 8086), then `./run.sh --xplane` in another.

### Other commands

```bash
./run.sh dev
```

Development mode: the UI opens at http://localhost:5173 and reloads as you edit files in `app/frontend/src`.

```bash
./run.sh test
```

Runs the backend tests (X-Plane client parsing and reconnects, fake sim, job generation and tracking, API).

Settings are saved in `app/backend/settings.local.json`. Delete that file to reset them. The career is saved in `saves/career.json`; delete it (or use **Settings › Career › New career**) to start over.

