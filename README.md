# Farfield

A career and jobs mode for X-Plane 12. Run a small aviation company, fly real jobs and grow from one aircraft in a one-bay hangar to a mixed fleet of helicopters, small planes, bush and regional turboprops, and business jets.

The idea: the menu and career loop of Roblox's Flightworks, on top of X-Plane's flight model.

> Status: milestone 1. The menu runs with fake career data, and live flight data comes from a built-in fake sim or from X-Plane 12.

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

Runs the backend tests (X-Plane client parsing and reconnects, fake sim, API).

Settings are saved in `app/backend/settings.local.json`. Delete that file to reset them.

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
