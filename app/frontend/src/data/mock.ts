// Fake data for the parts of the career that aren't built yet.
//
// Milestone 2 made the company, fleet and jobs real (they come from the
// backend, see api.ts). What's left here fills the Today, Hangar, Shop and
// Pilot screens until their milestones arrive.
// All money is stored in GBP and converted for display.

import { CATEGORY_NAMES, type AircraftCategory } from "../api";

export { CATEGORY_NAMES };

export interface Goal {
  title: string;
  description: string;
  reward: string;
}

/** Fleet details that arrive with milestone 3 (condition, checks, liveries). */
export const fleetExtras = {
  condition: 0.86,
  hours_to_check: 37.3,
  livery: "Farfield white",
  liveries: ["Farfield white", "Default red", "Police blue", "Coastal yellow", "Training orange"],
};

export const nextGoal: Goal = {
  title: "Get the 2-bay hangar",
  description: "Save up for the two-bay hangar to make room for a second aircraft.",
  reward: "unlocks a 2nd bay",
};
export const GOAL_TARGET_GBP = 25000;

// ---------------------------------------------------------------------------
// Today

export const today = {
  region: "Cornwall & Scilly",
  headline: "Around the coast",
  subline: "Saturday · Light winds, good visibility",
  standing: {
    title: "Newcomer",
    next: "Known locally at 20",
    score: 9,
    of: 20,
    bars: [
      { label: "Safety", value: 0.33 },
      { label: "Reliability", value: 0.56 },
      { label: "Service", value: 0.38 },
      { label: "Speciality", value: 0.22 },
    ],
    hint: "Fly well for locals: on time, smooth, and the little extras they ask for.",
  },
  happening: {
    title: "Walker stuck below Pentire Point",
    text: "The coastguard reports a walker with a twisted ankle on the path below Pentire Point. Pick-up from the beach.",
    ends: "Ends in about 25 min",
  },
  contracts: [
    { tag: "CARGO", title: "Daily: newspapers to St Mary's", client: "Isles News", pay_gbp: 240 },
    { tag: "SURVEY", title: "Daily: beach count, Fistral to Watergate", client: "RNLI Newquay", pay_gbp: 180 },
    { tag: "SIGHTSEEING", title: "Daily: Padstow harbour hop", client: "Camel Estuary Tours", pay_gbp: 150 },
  ],
  weekly: {
    title: "Feather touch",
    text: "Land 5 jobs with a touchdown under 150 ft/min.",
    progress: 2 / 5,
    progressText: "2 of 5",
    reward_gbp: 750,
    ends: "Ends in 3 days",
  },
};

// ---------------------------------------------------------------------------
// Hangar

export const hangarLadder = [
  {
    name: "Single-bay hangar",
    price_gbp: 0,
    owned: true,
    text: "One small bay, an office corner and a kettle.",
    perks: ["1 bay for a small aircraft"],
  },
  {
    name: "Two-bay hangar",
    price_gbp: 25000,
    owned: false,
    text: "Two medium bays under a taller roof, a proper office and room for a workshop.",
    perks: ["2 bays for medium aircraft", "Enclosed office", "Workshop bench: small repairs at base"],
  },
  {
    name: "Maintenance hangar",
    price_gbp: 140000,
    owned: false,
    text: "Four bays, a maintenance pit and your own engineer.",
    perks: ["4 bays, including one large", "Do scheduled checks at base", "Cheaper repairs and faster turnarounds"],
  },
];

// ---------------------------------------------------------------------------
// Shop

export const shopAircraft = [
  { name: "Robinson R44 Raven II", category: "piston_heli" as AircraftCategory, price_gbp: 285000, seats: 4, note: "Four seats: tours and charter" },
  { name: "Bell 206B3 JetRanger", category: "turbine_heli" as AircraftCategory, price_gbp: 420000, seats: 5, note: "Needs a turbine helicopter rating" },
  { name: "Cessna 172 SP (steam)", category: "piston_single" as AircraftCategory, price_gbp: 165000, seats: 4, note: "Upgradable to G1000 later" },
  { name: "Piper Seneca II", category: "piston_twin" as AircraftCategory, price_gbp: 310000, seats: 6, note: "Needs a multi-engine rating" },
];

export const shopUpgrades = [
  { name: "Cargo hook", for: "R22 Beta II", price_gbp: 4200, unlocks: "Sling load jobs", owned: false },
  { name: "Pop-out floats", for: "R22 Beta II", price_gbp: 9800, unlocks: "Over-water and island jobs", owned: false },
  { name: "Camera mount", for: "R22 Beta II", price_gbp: 2600, unlocks: "Higher pay on survey and photo jobs", owned: false },
  { name: "Standard avionics", for: "R22 Beta II", price_gbp: 0, unlocks: "Fitted", owned: true },
];

export const shopServices = [
  { name: "Top up fuel", price_gbp: 48, text: "Fill your aircraft to full at Newquay." },
  { name: "100-hour inspection", price_gbp: 1850, text: "Due in 37 hours. Takes the aircraft out for one day." },
  { name: "Wash and polish", price_gbp: 120, text: "Clients notice. A small boost to service standing." },
];

// ---------------------------------------------------------------------------
// Pilot

export const careerStages = [
  {
    name: "Learn the ropes",
    done: 3,
    total: 5,
    steps: [
      { text: "Fly your first flight", done: true, reward: "Paid jobs" },
      { text: "Do your first paid job", done: true, reward: "Your first pay" },
      { text: "Fly 5 jobs without a hard landing", done: true, reward: "+10% pay on tours" },
      { text: "Earn the night rating", done: false, reward: "Night jobs" },
      { text: "Get the 2-bay hangar", done: false, reward: "2nd aircraft bay", current: true },
    ],
  },
  { name: "A second aircraft", done: 0, total: 6, steps: [] },
  { name: "Specialist pilot", done: 0, total: 6, steps: [] },
  { name: "Your own company", done: 0, total: 6, steps: [] },
  { name: "Top of the coast", done: 0, total: 7, steps: [] },
];

export const typeRatings = [
  { name: "Piston helicopters", example: "R22, R44", have: true },
  { name: "Turbine helicopters", example: "206B3, H125", have: false, next: true },
  { name: "Piston singles", example: "C172, PA46", have: false },
  { name: "Multi-engine", example: "Seneca, PA31", have: false },
  { name: "Turboprops", example: "PC-12, Caravan", have: false },
];

export const licence = {
  name: "Private Pilot Licence (H)",
  holder: "You",
  issued: "Farfield career, day 1",
  ratings: ["R22 type rating"],
  medical: "Class 2, valid",
};

export const logbook = [
  { date: "Today", aircraft: "G-FRFD", from: "EGHQ", to: "EGHQ", job: "Training circuit", time_h: 0.4, landing: "92 ft/min" },
  { date: "Yesterday", aircraft: "G-FRFD", from: "EGHQ", to: "EGHE", job: "Newspapers to St Mary's", time_h: 0.8, landing: "141 ft/min" },
  { date: "Yesterday", aircraft: "G-FRFD", from: "EGHE", to: "EGHQ", job: "Return, empty", time_h: 0.8, landing: "120 ft/min" },
  { date: "2 days ago", aircraft: "G-FRFD", from: "EGHQ", to: "EGHQ", job: "Beach count", time_h: 0.5, landing: "210 ft/min" },
];
