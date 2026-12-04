"""The aircraft types Farfield knows about, and matching what's loaded in X-Plane.

Milestone 2 covers X-Plane 12's default Laminar Research R22 and C172 SP
(steam gauges and G1000). The loaded aircraft is recognised by its ICAO code
(the `sim/aircraft/view/acf_ICAO` dataref) and, for the C172, by whether the
.acf file path mentions G1000.

Performance numbers are rounded real-world figures, good enough for
estimating time, fuel and payload.
"""

from __future__ import annotations

from dataclasses import dataclass

from ..models import AircraftCategory, FlightData
from .region import Airport

AVGAS_GBP_PER_KG = 3.40  # about £2.45 a litre
JET_A1_GBP_PER_KG = 1.90


@dataclass(frozen=True)
class AircraftType:
    id: str
    name: str
    short: str
    icao: str
    category: AircraftCategory
    xplane_folder: str  # under X-Plane 12/Aircraft
    variant_hint: str  # bit of the .acf file name that tells variants apart ("" = default)
    seats: int  # passenger seats (not counting the pilot)
    payload_kg: float
    cruise_kt: float
    fuel_max_kg: float
    burn_kg_h: float
    running_gbp_h: float  # maintenance reserve, insurance and so on, per flight hour
    min_runway_paved_m: int = 0  # 0 = helicopter, needs no runway
    min_runway_grass_m: int = 0
    equipment: tuple[str, ...] = ()
    fuel_gbp_per_kg: float = AVGAS_GBP_PER_KG
    fake_path: str = ""  # path the fake sim reports

    @property
    def is_heli(self) -> bool:
        return self.category in ("piston_heli", "turbine_heli", "twin_heli")

    def can_use(self, airport: Airport) -> bool:
        """Can this aircraft land at the airport?"""
        if self.is_heli:
            return airport.helipad
        if airport.heliport_only:
            return False
        return airport.longest(("paved",)) >= self.min_runway_paved_m or airport.longest(("grass",)) >= self.min_runway_grass_m

    def range_nm(self, reserve_min: float = 30.0) -> float:
        hours = self.fuel_max_kg / self.burn_kg_h - reserve_min / 60.0
        return max(0.0, hours * self.cruise_kt)


TYPES: dict[str, AircraftType] = {
    t.id: t
    for t in (
        AircraftType(
            id="r22",
            name="Robinson R22 Beta II",
            short="R22",
            icao="R22",
            category="piston_heli",
            xplane_folder="Laminar Research/Robinson R22 Beta II",
            variant_hint="",
            seats=1,
            payload_kg=90,
            cruise_kt=85,
            fuel_max_kg=79,
            burn_kg_h=30,
            running_gbp_h=85,
            equipment=("Standard avionics", "Skids"),
            fake_path="Aircraft/Laminar Research/Robinson R22 Beta II/R22.acf",
        ),
        AircraftType(
            id="c172",
            name="Cessna 172 SP",
            short="C172",
            icao="C172",
            category="piston_single",
            xplane_folder="Laminar Research/Cessna 172 SP",
            variant_hint="",
            seats=3,
            payload_kg=250,
            cruise_kt=110,
            fuel_max_kg=145,
            burn_kg_h=25,
            running_gbp_h=60,
            min_runway_paved_m=500,
            min_runway_grass_m=550,
            equipment=("Steam gauges", "Wheels"),
            fake_path="Aircraft/Laminar Research/Cessna 172 SP/Cessna_172SP.acf",
        ),
        AircraftType(
            id="c172_g1000",
            name="Cessna 172 SP (G1000)",
            short="C172 G1000",
            icao="C172",
            category="piston_single",
            xplane_folder="Laminar Research/Cessna 172 SP",
            variant_hint="g1000",
            seats=3,
            payload_kg=250,
            cruise_kt=110,
            fuel_max_kg=145,
            burn_kg_h=25,
            running_gbp_h=65,
            min_runway_paved_m=500,
            min_runway_grass_m=550,
            equipment=("G1000", "Wheels"),
            fake_path="Aircraft/Laminar Research/Cessna 172 SP/Cessna_172SP_G1000.acf",
        ),
    )
}


def identify(flight: FlightData | None) -> AircraftType | None:
    """Which known type is loaded in the sim, if any."""
    if flight is None or not flight.aircraft_icao:
        return None
    icao = flight.aircraft_icao.strip().upper()
    path = (flight.aircraft_path or "").lower()
    candidates = [t for t in TYPES.values() if t.icao == icao]
    if not candidates:
        return None
    # The most specific variant whose hint appears in the file path wins.
    hinted = [t for t in candidates if t.variant_hint and t.variant_hint in path]
    if hinted:
        return hinted[0]
    plain = [t for t in candidates if not t.variant_hint]
    return plain[0] if plain else candidates[0]


def check_loaded(expected: AircraftType, flight: FlightData | None) -> tuple[bool, str | None]:
    """Is the right aircraft loaded? Returns (ok, warning).

    A different variant of the same type (C172 steam instead of G1000) is
    allowed with a warning; a different type is not.
    """
    if flight is None or not flight.aircraft_icao:
        return False, "Waiting to see which aircraft is loaded."
    got = identify(flight)
    if got is None:
        return False, f"Load the {expected.name}. The sim has {flight.aircraft_name or flight.aircraft_icao} loaded."
    if got.icao != expected.icao:
        return False, f"Load the {expected.name}. The sim has the {got.name} loaded."
    if got.id != expected.id:
        return True, f"You're flying the {got.name}; this job is booked for the {expected.name}. That's fine for now."
    return True, None
