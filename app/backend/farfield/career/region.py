"""Region data: airports, heliports and landmarks.

Milestone 2 has one region, Cornwall & Scilly, with Newquay (EGHQ) as the base.

Airport positions, elevations and runways come from OurAirports
(ourairports.com, public domain), checked December 2026. X-Plane's own airport
data (apt.dat) has the same runways; reading it directly comes with "anywhere
mode" later. Landmark positions are approximate (within a few hundred metres),
which is fine: a waypoint counts as reached within about 0.8 nm.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Literal

Surface = Literal["paved", "grass"]


@dataclass(frozen=True)
class Runway:
    ident: str
    length_m: int
    surface: Surface


@dataclass(frozen=True)
class Airport:
    icao: str
    name: str
    short: str  # name for job titles: "Land's End"
    lat: float
    lon: float
    elevation_ft: int
    runways: tuple[Runway, ...] = ()
    helipad: bool = True  # helicopters can land here
    heliport_only: bool = False
    landing_fee_gbp: float = 15.0
    town: str = ""

    @property
    def label(self) -> str:
        return f"{self.short} ({self.icao})"

    def longest(self, surfaces: tuple[Surface, ...]) -> int:
        return max((r.length_m for r in self.runways if r.surface in surfaces), default=0)


@dataclass(frozen=True)
class Landmark:
    id: str
    name: str
    lat: float
    lon: float
    tags: tuple[str, ...]  # "coast", "survey", "sight", "scilly"
    note: str = ""


@dataclass(frozen=True)
class Client:
    name: str
    town: str
    job_types: tuple[str, ...]


@dataclass(frozen=True)
class Region:
    id: str
    name: str
    base_icao: str
    airports: tuple[Airport, ...]
    landmarks: tuple[Landmark, ...]
    clients: tuple[Client, ...]
    survey_runs: tuple[tuple[str, ...], ...] = field(default=())  # ordered landmark ids along a coast

    def airport(self, icao: str) -> Airport:
        for a in self.airports:
            if a.icao == icao:
                return a
        raise KeyError(icao)

    def landmark(self, lid: str) -> Landmark:
        for lm in self.landmarks:
            if lm.id == lid:
                return lm
        raise KeyError(lid)

    @property
    def base(self) -> Airport:
        return self.airport(self.base_icao)


CORNWALL = Region(
    id="cornwall",
    name="Cornwall & Scilly",
    base_icao="EGHQ",
    airports=(
        Airport("EGHQ", "Cornwall Airport Newquay", "Newquay", 50.440601, -4.995410, 390,
                (Runway("12/30", 2744, "paved"),), landing_fee_gbp=28.0, town="Newquay"),
        Airport("EGHC", "Land's End Airport", "Land's End", 50.102798, -5.670560, 398,
                (Runway("02/20", 483, "grass"), Runway("07/25", 693, "paved"),
                 Runway("12/30", 479, "grass"), Runway("16/34", 784, "paved")),
                landing_fee_gbp=18.0, town="St Just"),
        Airport("EGHE", "St Mary's Airport", "St Mary's", 49.913375, -6.291894, 116,
                (Runway("09/27", 522, "paved"), Runway("14/32", 694, "paved")),
                landing_fee_gbp=22.0, town="St Mary's"),
        Airport("EGTP", "Perranporth Airfield", "Perranporth", 50.330617, -5.179317, 330,
                (Runway("05/23", 940, "paved"), Runway("09/27", 750, "paved")),
                landing_fee_gbp=12.0, town="Perranporth"),
        Airport("EGLA", "Bodmin Airfield", "Bodmin", 50.499699, -4.665830, 650,
                (Runway("03/21", 480, "grass"), Runway("13/31", 610, "grass")),
                landing_fee_gbp=10.0, town="Bodmin"),
        Airport("EGHY", "Truro Aerodrome", "Truro", 50.278400, -5.142290, 127,
                (Runway("14/32", 540, "grass"),), landing_fee_gbp=10.0, town="Truro"),
        Airport("EGHT", "Tresco Heliport", "Tresco", 49.945599, -6.331390, 20,
                (), heliport_only=True, landing_fee_gbp=20.0, town="Tresco"),
        Airport("EGHK", "Penzance Heliport", "Penzance", 50.1304, -5.5139, 21,
                (), heliport_only=True, landing_fee_gbp=20.0, town="Penzance"),
    ),
    landmarks=(
        Landmark("fistral", "Fistral Beach", 50.4166, -5.1006, ("coast", "sight")),
        Landmark("bedruthan", "Bedruthan Steps", 50.4836, -5.0314, ("coast", "sight")),
        Landmark("trevose", "Trevose Head", 50.5487, -5.0346, ("coast", "sight", "survey")),
        Landmark("padstow", "Padstow harbour", 50.5420, -4.9380, ("sight",)),
        Landmark("pentire", "Pentire Point", 50.5880, -4.9220, ("coast", "survey")),
        Landmark("tintagel", "Tintagel Castle", 50.6683, -4.7600, ("coast", "sight")),
        Landmark("stagnes", "St Agnes Head", 50.3216, -5.2308, ("coast", "survey")),
        Landmark("portreath", "Portreath", 50.2622, -5.2918, ("coast", "survey")),
        Landmark("godrevy", "Godrevy Point", 50.2423, -5.4004, ("coast", "survey", "sight")),
        Landmark("stives", "St Ives", 50.2130, -5.4800, ("coast", "sight")),
        Landmark("capecornwall", "Cape Cornwall", 50.1270, -5.7066, ("coast", "survey", "sight")),
        Landmark("landsend", "Land's End", 50.0663, -5.7148, ("coast", "sight")),
        Landmark("minack", "Minack Theatre", 50.0405, -5.6515, ("coast", "sight")),
        Landmark("stmichael", "St Michael's Mount", 50.1167, -5.4778, ("sight",)),
        Landmark("kynance", "Kynance Cove", 49.9744, -5.2311, ("coast", "sight", "survey")),
        Landmark("lizard", "Lizard Point", 49.9590, -5.2066, ("coast", "survey")),
        Landmark("eden", "Eden Project", 50.3618, -4.7447, ("sight",)),
        Landmark("bishoprock", "Bishop Rock lighthouse", 49.8723, -6.4447, ("scilly", "sight")),
    ),
    clients=(
        Client("Atlantic Coast Tours", "Newquay", ("sightseeing",)),
        Client("Kernow Air Tours", "Newquay", ("sightseeing",)),
        Client("Camel Estuary Tours", "Padstow", ("sightseeing",)),
        Client("Coastal Survey Office", "Hayle", ("survey",)),
        Client("South West Coast Path Trust", "Truro", ("survey",)),
        Client("Kernow Aerial Photography", "Truro", ("survey",)),
        Client("Scilly Marine Services", "St Mary's", ("cargo",)),
        Client("Penwith Parcels", "Penzance", ("cargo",)),
        Client("Cornish Fresh Fish Co.", "Newlyn", ("cargo",)),
        Client("Trelowarren Estates", "Helston", ("charter",)),
        Client("Island Hotels", "Tresco", ("charter",)),
        Client("Fistral Surf School", "Newquay", ("charter",)),
        Client("Tregenna Weddings", "St Ives", ("charter",)),
    ),
    survey_runs=(
        ("trevose", "pentire"),
        ("stagnes", "portreath", "godrevy"),
        ("godrevy", "stives"),
        ("capecornwall", "landsend"),
        ("kynance", "lizard"),
    ),
)

REGIONS = {CORNWALL.id: CORNWALL}
