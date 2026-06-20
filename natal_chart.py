#!/usr/bin/env python3
"""
Natal Chart Calculator
Uses the ephem library (Swiss Ephemeris-based) to calculate precise planetary
positions, house cusps, and aspects for a birth chart.
"""

import ephem
import math
from dataclasses import dataclass

ZODIAC_SIGNS = [
    "Aries", "Taurus", "Gemini", "Cancer",
    "Leo", "Virgo", "Libra", "Scorpio",
    "Sagittarius", "Capricorn", "Aquarius", "Pisces",
]

ZODIAC_GLYPHS = [
    "♈", "♉", "♊", "♋",
    "♌", "♍", "♎", "♏",
    "♐", "♑", "♒", "♓",
]

ELEMENTS = {
    "Aries": "Fire", "Taurus": "Earth", "Gemini": "Air", "Cancer": "Water",
    "Leo": "Fire", "Virgo": "Earth", "Libra": "Air", "Scorpio": "Water",
    "Sagittarius": "Fire", "Capricorn": "Earth", "Aquarius": "Air", "Pisces": "Water",
}

MODALITIES = {
    "Aries": "Cardinal", "Taurus": "Fixed", "Gemini": "Mutable",
    "Cancer": "Cardinal", "Leo": "Fixed", "Virgo": "Mutable",
    "Libra": "Cardinal", "Scorpio": "Fixed", "Sagittarius": "Mutable",
    "Capricorn": "Cardinal", "Aquarius": "Fixed", "Pisces": "Mutable",
}

RULERS = {
    "Aries": "Mars", "Taurus": "Venus", "Gemini": "Mercury",
    "Cancer": "Moon", "Leo": "Sun", "Virgo": "Mercury",
    "Libra": "Venus", "Scorpio": "Pluto", "Sagittarius": "Jupiter",
    "Capricorn": "Saturn", "Aquarius": "Uranus", "Pisces": "Neptune",
}

ASPECT_DEFINITIONS = [
    ("Conjunction", 0, 8),
    ("Opposition", 180, 8),
    ("Trine", 120, 8),
    ("Square", 90, 7),
    ("Sextile", 60, 6),
    ("Quincunx", 150, 3),
    ("Semi-sextile", 30, 2),
    ("Semi-square", 45, 2),
    ("Sesquiquadrate", 135, 2),
]

ASPECT_SYMBOLS = {
    "Conjunction": "☌",
    "Opposition": "☍",
    "Trine": "△",
    "Square": "□",
    "Sextile": "✱",
    "Quincunx": "Qx",
    "Semi-sextile": "SS",
    "Semi-square": "SQ",
    "Sesquiquadrate": "Sq",
}


@dataclass
class Placement:
    name: str
    longitude: float
    sign: str
    sign_degree: float
    retrograde: bool = False

    @property
    def glyph(self):
        idx = ZODIAC_SIGNS.index(self.sign)
        return ZODIAC_GLYPHS[idx]

    def format_degree(self):
        deg = int(self.sign_degree)
        minutes = int((self.sign_degree - deg) * 60)
        seconds = int(((self.sign_degree - deg) * 60 - minutes) * 60)
        return f"{deg}°{minutes:02d}'{seconds:02d}\""

    def __str__(self):
        retro = " (R)" if self.retrograde else ""
        return f"{self.sign} {self.glyph} {self.format_degree()}{retro}"


def ecliptic_longitude(body, observer):
    body.compute(observer)
    ecl = ephem.Ecliptic(body)
    return math.degrees(float(ecl.lon)) % 360


def longitude_to_sign(lon):
    lon = lon % 360
    sign_idx = int(lon / 30)
    sign_degree = lon - (sign_idx * 30)
    return ZODIAC_SIGNS[sign_idx], sign_degree


def compute_obliquity(date):
    """Compute the obliquity of the ecliptic for a given date."""
    sun = ephem.Sun()
    obs = ephem.Observer()
    obs.date = date
    sun.compute(obs)
    ecl = ephem.Ecliptic(sun, epoch=date)
    ra_sun = float(sun.g_ra)
    dec_sun = float(sun.g_dec)
    lon_sun = float(ecl.lon)
    if abs(math.sin(lon_sun)) > 0.1:
        obliquity = math.atan(math.sin(dec_sun) / (math.cos(ra_sun) * math.sin(lon_sun)))
    else:
        obliquity = math.radians(23.4393)
    return obliquity


def compute_ramc(observer):
    """Compute Right Ascension of the Midheaven (local sidereal time in radians)."""
    return float(observer.sidereal_time())


def compute_ascendant(observer):
    """Compute the Ascendant degree using the observer's latitude and sidereal time."""
    ramc = compute_ramc(observer)
    lat = float(observer.lat)
    obliquity = math.radians(23.4393)

    sin_ramc = math.sin(ramc)
    cos_ramc = math.cos(ramc)

    y = -cos_ramc
    x = sin_ramc * math.cos(obliquity) + math.tan(lat) * math.sin(obliquity)

    asc = math.degrees(math.atan2(y, x)) % 360
    return asc


def compute_mc(observer):
    """Compute the Midheaven (MC) degree."""
    ramc = compute_ramc(observer)
    obliquity = math.radians(23.4393)

    mc_lon = math.degrees(math.atan2(math.sin(ramc), math.cos(ramc) * math.cos(obliquity))) % 360
    return mc_lon


def compute_houses_whole_sign(asc_lon):
    """
    Compute house cusps using the Whole Sign system.
    The sign containing the Ascendant is the 1st house; each subsequent
    sign is the next house.
    """
    first_sign_idx = int(asc_lon / 30)
    cusps = []
    for i in range(12):
        cusp = ((first_sign_idx + i) * 30) % 360
        cusps.append(cusp)
    return cusps


def determine_house(longitude, cusps):
    """Determine which house a planet falls in given the cusps."""
    for i in range(12):
        next_i = (i + 1) % 12
        start = cusps[i]
        end = cusps[next_i]
        if start < end:
            if start <= longitude < end:
                return i + 1
        else:
            if longitude >= start or longitude < end:
                return i + 1
    return 1


def compute_chart(name, year, month, day, hour, minute, lat, lon, tz_offset):
    """
    Compute a full natal chart.
    tz_offset: hours behind UTC (e.g., 5 for CDT/EST in these cases)
    """
    observer = ephem.Observer()
    observer.lat = str(lat)
    observer.lon = str(lon)
    observer.pressure = 0
    observer.elevation = 0

    utc_hour = hour + tz_offset
    utc_day = day
    utc_month = month
    utc_year = year
    if utc_hour >= 24:
        utc_hour -= 24
        utc_day += 1
    elif utc_hour < 0:
        utc_hour += 24
        utc_day -= 1

    observer.date = f"{utc_year}/{utc_month}/{utc_day} {int(utc_hour)}:{minute}:00"

    planets = [
        ("Sun", ephem.Sun()),
        ("Moon", ephem.Moon()),
        ("Mercury", ephem.Mercury()),
        ("Venus", ephem.Venus()),
        ("Mars", ephem.Mars()),
        ("Jupiter", ephem.Jupiter()),
        ("Saturn", ephem.Saturn()),
        ("Uranus", ephem.Uranus()),
        ("Neptune", ephem.Neptune()),
        ("Pluto", ephem.Pluto()),
    ]

    placements = []
    for pname, body in planets:
        lon_deg = ecliptic_longitude(body, observer)
        sign, sign_deg = longitude_to_sign(lon_deg)
        retro = False
        if hasattr(body, "elong"):
            body.compute(observer)
            prev_observer = ephem.Observer()
            prev_observer.lat = observer.lat
            prev_observer.lon = observer.lon
            prev_observer.date = observer.date - 1
            prev_lon = ecliptic_longitude(type(body)(), prev_observer)
            diff = lon_deg - prev_lon
            if diff > 180:
                diff -= 360
            elif diff < -180:
                diff += 360
            retro = diff < 0
        placements.append(Placement(pname, lon_deg, sign, sign_deg, retro))

    # North Node (Mean) - calculated from orbital elements
    jd = ephem.julian_date(observer.date)
    T = (jd - 2451545.0) / 36525.0
    node_lon = 125.0445479 - 1934.1362891 * T + 0.0020754 * T * T
    node_lon = node_lon % 360
    node_sign, node_deg = longitude_to_sign(node_lon)
    placements.append(Placement("North Node", node_lon, node_sign, node_deg, False))

    south_node_lon = (node_lon + 180) % 360
    sn_sign, sn_deg = longitude_to_sign(south_node_lon)
    placements.append(Placement("South Node", south_node_lon, sn_sign, sn_deg, False))

    # Chiron - approximate using orbital elements
    chiron_period = 50.42
    chiron_epoch_lon = 48.0  # approximate longitude at J2000
    years_since_j2000 = (jd - 2451545.0) / 365.25
    chiron_lon = (chiron_epoch_lon + (360 / chiron_period) * years_since_j2000) % 360
    ch_sign, ch_deg = longitude_to_sign(chiron_lon)
    placements.append(Placement("Chiron", chiron_lon, ch_sign, ch_deg, False))

    asc_lon = compute_ascendant(observer)
    asc_sign, asc_deg = longitude_to_sign(asc_lon)

    mc_lon = compute_mc(observer)
    mc_sign, mc_deg = longitude_to_sign(mc_lon)

    cusps = compute_houses_whole_sign(asc_lon)

    return {
        "name": name,
        "date": f"{month}/{day}/{year}",
        "time": f"{hour}:{minute:02d}",
        "placements": placements,
        "ascendant": Placement("Ascendant", asc_lon, asc_sign, asc_deg),
        "mc": Placement("Midheaven", mc_lon, mc_sign, mc_deg),
        "cusps": cusps,
        "observer": observer,
    }


def find_aspects(placements):
    """Find all major aspects between planets."""
    aspects = []
    bodies = placements[:]
    for i in range(len(bodies)):
        for j in range(i + 1, len(bodies)):
            lon1 = bodies[i].longitude
            lon2 = bodies[j].longitude
            diff = abs(lon1 - lon2)
            if diff > 180:
                diff = 360 - diff
            for asp_name, asp_angle, orb in ASPECT_DEFINITIONS:
                if abs(diff - asp_angle) <= orb:
                    actual_orb = abs(diff - asp_angle)
                    aspects.append((bodies[i].name, bodies[j].name, asp_name, actual_orb))
                    break
    return aspects


def element_modality_summary(placements):
    """Count elements and modalities for chart interpretation."""
    elements = {"Fire": 0, "Earth": 0, "Air": 0, "Water": 0}
    modalities = {"Cardinal": 0, "Fixed": 0, "Mutable": 0}
    for p in placements:
        if p.name in ("North Node", "South Node", "Chiron"):
            continue
        elements[ELEMENTS[p.sign]] += 1
        modalities[MODALITIES[p.sign]] += 1
    return elements, modalities


def print_chart(chart):
    """Print a beautifully formatted natal chart to the terminal."""
    w = 64
    name = chart["name"]

    print()
    print("╔" + "═" * w + "╗")
    print("║" + f"  NATAL CHART: {name}".ljust(w) + "║")
    print("║" + f"  Born: {chart['date']} at {chart['time']}".ljust(w) + "║")
    print("╠" + "═" * w + "╣")

    # Big Three
    sun = next(p for p in chart["placements"] if p.name == "Sun")
    moon = next(p for p in chart["placements"] if p.name == "Moon")
    asc = chart["ascendant"]

    print("║" + "".ljust(w) + "║")
    print("║" + "  ☆ THE BIG THREE".ljust(w) + "║")
    print("║" + "  ───────────────".ljust(w) + "║")
    print("║" + f"  Sun        {sun}".ljust(w) + "║")
    print("║" + f"  Moon       {moon}".ljust(w) + "║")
    print("║" + f"  Rising     {asc}".ljust(w) + "║")
    print("║" + "".ljust(w) + "║")
    print("╠" + "═" * w + "╣")

    # All Planetary Positions
    print("║" + "".ljust(w) + "║")
    print("║" + "  ☉ PLANETARY POSITIONS".ljust(w) + "║")
    print("║" + "  ─────────────────────".ljust(w) + "║")

    cusps = chart["cusps"]
    for p in chart["placements"]:
        house = determine_house(p.longitude, cusps)
        line = f"  {p.name:<13} {str(p):<32} House {house}"
        print("║" + line.ljust(w) + "║")

    print("║" + "".ljust(w) + "║")
    print("╠" + "═" * w + "╣")

    # Angles
    print("║" + "".ljust(w) + "║")
    print("║" + "  ⊕ ANGLES & HOUSE CUSPS (Whole Sign)".ljust(w) + "║")
    print("║" + "  ──────────────────────".ljust(w) + "║")

    mc = chart["mc"]
    print("║" + f"  Ascendant (1st)    {asc}".ljust(w) + "║")
    print("║" + f"  Midheaven (10th)   {mc}".ljust(w) + "║")

    ic_lon = (mc.longitude + 180) % 360
    ic_sign, ic_deg = longitude_to_sign(ic_lon)
    ic = Placement("IC", ic_lon, ic_sign, ic_deg)
    desc_lon = (asc.longitude + 180) % 360
    desc_sign, desc_deg = longitude_to_sign(desc_lon)
    desc = Placement("Descendant", desc_lon, desc_sign, desc_deg)
    print("║" + f"  Descendant (7th)   {desc}".ljust(w) + "║")
    print("║" + f"  IC (4th)           {ic}".ljust(w) + "║")
    print("║" + "".ljust(w) + "║")

    ordinals = ["1st", "2nd", "3rd", "4th", "5th", "6th",
                "7th", "8th", "9th", "10th", "11th", "12th"]
    for i, cusp_lon in enumerate(cusps):
        c_sign, c_deg = longitude_to_sign(cusp_lon)
        cp = Placement(f"House {ordinals[i]}", cusp_lon, c_sign, c_deg)
        print("║" + f"  House {ordinals[i]:<5}  {cp}".ljust(w) + "║")

    print("║" + "".ljust(w) + "║")
    print("╠" + "═" * w + "╣")

    # Aspects
    core_placements = [p for p in chart["placements"]
                       if p.name not in ("North Node", "South Node", "Chiron")]
    core_placements.append(asc)
    core_placements.append(mc)
    aspects = find_aspects(core_placements)

    print("║" + "".ljust(w) + "║")
    print("║" + "  ✦ ASPECTS".ljust(w) + "║")
    print("║" + "  ─────────".ljust(w) + "║")

    for p1, p2, asp_name, orb in sorted(aspects, key=lambda a: a[3]):
        symbol = ASPECT_SYMBOLS.get(asp_name, "")
        line = f"  {p1:<10} {symbol} {asp_name:<15} {p2:<10} (orb {orb:.1f}°)"
        print("║" + line.ljust(w) + "║")

    print("║" + "".ljust(w) + "║")
    print("╠" + "═" * w + "╣")

    # Element & Modality Breakdown
    elements, modalities = element_modality_summary(chart["placements"])

    print("║" + "".ljust(w) + "║")
    print("║" + "  ◇ ELEMENT & MODALITY BALANCE".ljust(w) + "║")
    print("║" + "  ─────────────────────────────".ljust(w) + "║")
    for elem, count in elements.items():
        bar = "█" * (count * 3)
        print("║" + f"  {elem:<7} {bar} {count}".ljust(w) + "║")
    print("║" + "".ljust(w) + "║")
    for mod, count in modalities.items():
        bar = "█" * (count * 3)
        print("║" + f"  {mod:<9} {bar} {count}".ljust(w) + "║")

    print("║" + "".ljust(w) + "║")
    print("╠" + "═" * w + "╣")

    # Chart Ruler
    asc_ruler = RULERS[asc.sign]
    ruler_placement = next((p for p in chart["placements"] if p.name == asc_ruler), None)
    print("║" + "".ljust(w) + "║")
    print("║" + "  ♛ CHART RULER".ljust(w) + "║")
    print("║" + "  ─────────────".ljust(w) + "║")
    print("║" + f"  Rising sign {asc.sign} is ruled by {asc_ruler}".ljust(w) + "║")
    if ruler_placement:
        house = determine_house(ruler_placement.longitude, cusps)
        print("║" + f"  {asc_ruler} is in {ruler_placement.sign} (House {house})".ljust(w) + "║")
    print("║" + "".ljust(w) + "║")
    print("╚" + "═" * w + "╝")
    print()


def print_synastry(chart1, chart2):
    """Print cross-aspects between two charts."""
    w = 64
    print()
    print("╔" + "═" * w + "╗")
    print("║" + f"  SYNASTRY: {chart1['name']} & {chart2['name']}".ljust(w) + "║")
    print("╠" + "═" * w + "╣")

    p1_list = chart1["placements"] + [chart1["ascendant"], chart1["mc"]]
    p2_list = chart2["placements"] + [chart2["ascendant"], chart2["mc"]]

    aspects = []
    for p1 in p1_list:
        if p1.name in ("South Node", "Chiron"):
            continue
        for p2 in p2_list:
            if p2.name in ("South Node", "Chiron"):
                continue
            diff = abs(p1.longitude - p2.longitude)
            if diff > 180:
                diff = 360 - diff
            for asp_name, asp_angle, orb in ASPECT_DEFINITIONS:
                if abs(diff - asp_angle) <= orb:
                    actual_orb = abs(diff - asp_angle)
                    aspects.append((p1.name, p2.name, asp_name, actual_orb))
                    break

    aspects.sort(key=lambda a: a[3])

    r_name = chart1["name"].split()[0]
    h_name = chart2["name"].split()[0]

    print("║" + f"  {r_name + ':':<14} {'Aspect:':<17} {h_name + ':':<14} Orb".ljust(w) + "║")
    print("║" + "  " + "─" * 56 + "".ljust(w - 58) + "║")

    for p1_name, p2_name, asp_name, orb in aspects:
        symbol = ASPECT_SYMBOLS.get(asp_name, "")
        line = f"  {p1_name:<14} {symbol} {asp_name:<14} {p2_name:<14} {orb:.1f}°"
        print("║" + line.ljust(w) + "║")

    print("║" + "".ljust(w) + "║")
    print("╚" + "═" * w + "╝")
    print()


def main():
    print()
    print("=" * 66)
    print("       ★  N A T A L   C H A R T   C A L C U L A T O R  ★")
    print("         Powered by PyEphem (Swiss Ephemeris)")
    print("=" * 66)

    # PERSON 1 - RYAN
    # August 22, 1982 at 8:41 PM CDT (UTC-5) in Oklahoma City, OK
    ryan = compute_chart(
        name="Ryan Crosser",
        year=1982, month=8, day=22,
        hour=20, minute=41,
        lat=35.4676, lon=-97.5164,
        tz_offset=5,  # CDT = UTC-5
    )

    # PERSON 2 - HEATHER
    # February 11, 1986 at 5:26 PM EST (UTC-5) in Atlanta, GA
    heather = compute_chart(
        name="Heather Stamper",
        year=1986, month=2, day=11,
        hour=17, minute=26,
        lat=33.7490, lon=-84.3880,
        tz_offset=5,  # EST = UTC-5
    )

    print_chart(ryan)
    print_chart(heather)
    print_synastry(ryan, heather)


if __name__ == "__main__":
    main()
