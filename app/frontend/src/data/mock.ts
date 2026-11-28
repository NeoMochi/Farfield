// Fake career data for milestone 1.
//
// The shapes match the backend models in app/backend/farfield/models.py so
// milestone 2 can swap this file for real data from the backend.
// All money is stored in GBP and converted for display.

export type AircraftCategory =
  | "piston_heli"
  | "turbine_heli"
  | "twin_heli"
  | "piston_single"
  | "piston_twin"
  | "turboprop"
  | "jet";

export const CATEGORY_NAMES: Record<AircraftCategory, string> = {
  piston_heli: "Piston helicopter",
  turbine_heli: "Turbine helicopter",
  twin_heli: "Twin helicopter",
  piston_single: "Piston single",
  piston_twin: "Piston twin",
  turboprop: "Turboprop",
  jet: "Jet",
};

export interface Company {
  name: string;
  balance_gbp: number;
  base_icao: string;
  base_name: string;
  hangar_size: number; // bays
  reputation: number;
}

export interface Aircraft {
  id: string;
  registration: string;
  type_name: string;
  category: AircraftCategory;
  fuel_kg: number;
  fuel_max_kg: number;
  hours: number;
  xplane_path: string;
  // Extra display fields for milestone 1
  condition: number; // 0–1
  location: string;
  hours_to_check: number;
  equipment: string[];
  livery: string;
  liveries: string[];
}

export interface Leg {
  name: string;
  lat: number;
  lon: number;
  action: string;
}

export interface Job {
  id: string;
  title: string;
  client: string;
  client_location: string;
  tags: string[];
  pay_gbp: number;
  estimated_costs_gbp: number;
  distance_nm: number;
  flight_time_min: number;
  legs: Leg[];
  required_equipment: string[];
  required_category: AircraftCategory[];
  // Extra display fields
  brief: string;
  wind: string;
  conditions: "Good" | "Fair" | "Marginal";
  payload: string;
}

export interface Goal {
  title: string;
  description: string;
  progress: number; // 0–1
  reward: string;
}

// ---------------------------------------------------------------------------

export const company: Company = {
  name: "Farfield Airwork",
  balance_gbp: 18450,
  base_icao: "EGHQ",
  base_name: "Newquay",
  hangar_size: 1,
  reputation: 3,
};

const EGHQ = { lat: 50.4406, lon: -4.9954 };

export const fleet: Aircraft[] = [
  {
    id: "ac-1",
    registration: "G-FRFD",
    type_name: "Robinson R22 Beta II",
    category: "piston_heli",
    fuel_kg: 60,
    fuel_max_kg: 79,
    hours: 412.7,
    xplane_path: "Aircraft/Laminar Research/Robinson R22 Beta II/R22.acf",
    condition: 0.86,
    location: "Bay 1, Newquay (EGHQ)",
    hours_to_check: 37.3,
    equipment: ["Standard avionics", "Skids"],
    livery: "Farfield white",
    liveries: ["Farfield white", "Default red", "Police blue", "Coastal yellow", "Training orange"],
  },
];

export const jobs: Job[] = [
  {
    id: "job-1",
    title: "Erosion imagery along the Godrevy coastline",
    client: "Coastal Survey Office",
    client_location: "Hayle",
    tags: ["SURVEY", "FEATURED"],
    pay_gbp: 520,
    estimated_costs_gbp: 135,
    distance_nm: 21.4,
    flight_time_min: 14,
    brief: "Hold 500 ft along the cliffs so the camera gets a steady strip. A landing spot is reserved at Godrevy car park if you need a break.",
    wind: "290° 8 kt",
    conditions: "Good",
    payload: "Camera pod, 1 operator",
    required_equipment: [],
    required_category: ["piston_heli", "turbine_heli", "piston_single"],
    legs: [
      { name: "Newquay (EGHQ)", ...EGHQ, action: "Depart" },
      { name: "St Agnes Head", lat: 50.3216, lon: -5.2308, action: "Start survey run" },
      { name: "Portreath", lat: 50.2622, lon: -5.2918, action: "Hold 500 ft" },
      { name: "Godrevy Point", lat: 50.2423, lon: -5.4004, action: "End survey run" },
      { name: "Newquay (EGHQ)", ...EGHQ, action: "Land" },
    ],
  },
  {
    id: "job-2",
    title: "Sunset tour over Bedruthan Steps",
    client: "Atlantic Coast Tours",
    client_location: "Newquay",
    tags: ["SIGHTSEEING"],
    pay_gbp: 310,
    estimated_costs_gbp: 70,
    distance_nm: 12.8,
    flight_time_min: 10,
    brief: "One passenger, smooth flying, a slow orbit over the steps for photos.",
    wind: "270° 6 kt",
    conditions: "Good",
    payload: "1 passenger",
    required_equipment: [],
    required_category: ["piston_heli", "turbine_heli"],
    legs: [
      { name: "Newquay (EGHQ)", ...EGHQ, action: "Depart" },
      { name: "Bedruthan Steps", lat: 50.4836, lon: -5.0314, action: "Orbit twice" },
      { name: "Trevose Head", lat: 50.5487, lon: -5.0346, action: "Fly past" },
      { name: "Newquay (EGHQ)", ...EGHQ, action: "Land" },
    ],
  },
  {
    id: "job-3",
    title: "Lifeboat crew parts to St Mary's",
    client: "Scilly Marine Services",
    client_location: "St Mary's",
    tags: ["CARGO", "URGENT"],
    pay_gbp: 980,
    estimated_costs_gbp: 260,
    distance_nm: 56.2,
    flight_time_min: 42,
    brief: "A boxed pump for the lifeboat station. Long over-water leg: check your fuel before you go.",
    wind: "250° 14 kt",
    conditions: "Fair",
    payload: "18 kg cargo",
    required_equipment: [],
    required_category: ["piston_heli", "turbine_heli", "piston_single", "piston_twin"],
    legs: [
      { name: "Newquay (EGHQ)", ...EGHQ, action: "Depart" },
      { name: "Land's End (EGHC)", lat: 50.1028, lon: -5.6706, action: "Fuel stop" },
      { name: "St Mary's (EGHE)", lat: 49.9133, lon: -6.2917, action: "Deliver cargo" },
    ],
  },
  {
    id: "job-4",
    title: "Powerline patrol, Indian Queens to Bodmin",
    client: "South West Grid",
    client_location: "Bodmin",
    tags: ["PATROL"],
    pay_gbp: 640,
    estimated_costs_gbp: 150,
    distance_nm: 27.5,
    flight_time_min: 22,
    brief: "Follow the 132 kV line low and slow and note anything touching it.",
    wind: "300° 10 kt",
    conditions: "Good",
    payload: "1 observer",
    required_equipment: [],
    required_category: ["piston_heli", "turbine_heli"],
    legs: [
      { name: "Newquay (EGHQ)", ...EGHQ, action: "Depart" },
      { name: "Indian Queens substation", lat: 50.3969, lon: -4.9216, action: "Join the line" },
      { name: "Bodmin (EGLA)", lat: 50.4997, lon: -4.6658, action: "Leave the line" },
      { name: "Newquay (EGHQ)", ...EGHQ, action: "Land" },
    ],
  },
  {
    id: "job-5",
    title: "Sling load: timber to Lanhydrock estate",
    client: "Lanhydrock Estate",
    client_location: "Bodmin",
    tags: ["SLING"],
    pay_gbp: 1250,
    estimated_costs_gbp: 300,
    distance_nm: 18.9,
    flight_time_min: 30,
    brief: "Six lifts of bridge timber into the woods. Needs a cargo hook.",
    wind: "280° 7 kt",
    conditions: "Good",
    payload: "6 × 120 kg lifts",
    required_equipment: ["Cargo hook"],
    required_category: ["turbine_heli"],
    legs: [
      { name: "Newquay (EGHQ)", ...EGHQ, action: "Depart" },
      { name: "Respryn timber yard", lat: 50.4503, lon: -4.6603, action: "Pick up" },
      { name: "Lanhydrock woods", lat: 50.4419, lon: -4.6911, action: "Set down" },
      { name: "Newquay (EGHQ)", ...EGHQ, action: "Land" },
    ],
  },
];

export const nextGoal: Goal = {
  title: "Get the 2-bay hangar",
  description: "Save up for the two-bay hangar to make room for a second aircraft.",
  progress: 18450 / 25000,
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
  { name: "Top up fuel", price_gbp: 48, text: "Fill G-FRFD to full at Newquay." },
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
