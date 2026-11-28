# Reference: Roblox Flightworks

Farfield's menu and career loop are inspired by the Roblox game *Flightworks* (Copper Dragon Studios). The frames in `flightworks/` come from a 45-second screen recording of its menus. Use them for **layout, hierarchy and feel**, not to copy its art, names or branding. Its flight model is the part we're replacing with X-Plane's.

The owner may also give you the original clip; if so, it shows the same screens in motion.

## Screens

| File | Screen | What to take from it |
| --- | --- | --- |
| `01-home.jpg` | Home in the hangar | Translucent panels over the 3D hangar. Next job card bottom left (tags, pay, distance, time, "Fly this job" / "More jobs"). Next goal card top right. Fleet card bottom right with selected aircraft and Fly button. Company name, credits and a breadcrumb line top left; tabs underneath. |
| `02-in-flight-cockpit.jpg` | In flight | Not needed: X-Plane is the cockpit. Note the minimal job HUD (job title and next step) top centre. |
| `03-home-job-in-progress.jpg` | Home with a job running | Next job card becomes "On a job": step 1 of 2, time left, "Continue" / "Abandon". Fleet card shows where the aircraft is parked, with "Fly it" and "Bring it home". |
| `04-shop-liveries.jpg` | Shop | Farfield doesn't sell liveries (they come from what's installed), but the card style for upgrades is useful. |
| `05-fleet.jpg` | Fleet | Aircraft tile with registration, fuel, hours; paint choices; cockpit options (Dials vs Screens = avionics upgrade). |
| `06-today.jpg` | Today | Standing with locals (safety, reliability, service, specialty), a "happening now" call-out job, daily contracts, weekly challenge. |
| `07-jobs-map.jpg` | Jobs (Career tab) | Map with the route drawn as numbered legs; list of offers with filters (type, distance, pay); detail panel with pay, estimated costs, "you keep", wind, conditions, leg table. |
| `08-hangar.jpg` | Hangar | Hangar upgrade ladder (single bay → two bay → maintenance hangar) with what each unlocks; decorate option. |
| `09-pilot-career.jpg` | Pilot | Career map in five stages with checklists, plus type ratings (one per aircraft class) unlocked by checkrides. Also licence and logbook tabs. |
| `10-settings.jpg` | Settings | Grouped sections down the left (Basics, Flight, Controls, Camera and HUD, Tablet and map, Audio…), two-column rows with label, one-line explanation and a segmented control or stepper on the right. |

## Differences in Farfield

- Real currency, chosen in Settings (default GBP), not credits.
- One aircraft slot at the start: no "Add aircraft" tile until there's a second bay.
- Goals card is compact; its button says "See goals".
- "You keep" becomes "You'll earn".
- Liveries are picked from those installed in X-Plane; nothing to buy.
- No walk-around or 3D hangar; the backdrop is a static image or gradient.
