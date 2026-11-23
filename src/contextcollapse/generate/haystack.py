"""Neutral and topic-similar filler text for padding documents."""

from __future__ import annotations

import random

NEUTRAL_PARAGRAPHS = [
    "Regional logistics reports summarize warehouse throughput, transfer delays, and seasonal staffing patterns across inland corridors.",
    "Maintenance crews logged routine inspections of bridges, signal towers, and drainage channels after a week of steady rainfall.",
    "Committee notes describe agenda revisions, attendance changes, and postponed votes on minor administrative proposals.",
    "Agricultural bulletins list soil moisture readings, crop rotation schedules, and equipment rental availability for mid-season work.",
    "Municipal archives retain correspondence about zoning requests, sidewalk repairs, and temporary street closures near markets.",
    "Survey teams recorded elevation markers, transect observations, and weather conditions during a multi-day field study.",
    "Library catalogs continue to expand with translated monographs, regional periodicals, and donated manuscript collections.",
    "Harbor logs mention docking windows, cargo manifests, and tugboat assignments for vessels arriving before nightfall.",
    "Classroom modules introduce map reading, measurement conversion, and short written responses about local geography.",
    "Workshop manuals explain tool calibration, safety checklists, and stepwise assembly of modular storage frames.",
    "Weather summaries note mild temperatures, scattered cloud cover, and light winds across the central plains.",
    "Transit updates list platform renovations, temporary shuttle routes, and adjusted weekend service intervals.",
    "Museum labels describe ceramic fragments, trade routes, and conservation methods used for fragile textiles.",
    "Clinic memos outline appointment reminders, vaccination inventories, and revised waiting-room procedures.",
    "Financial digests compare quarterly revenues, operating expenses, and contingency reserves for mid-sized firms.",
    "Park rangers posted trail condition reports, wildlife sightings, and reminders about closed fire pits.",
    "Engineering notebooks contain torque measurements, material lot numbers, and sketches of revised brackets.",
    "Community newsletters announce volunteer shifts, fundraising totals, and dates for neighborhood cleanups.",
    "Language primers provide sample dialogues, vocabulary lists, and short comprehension exercises.",
    "Shipping invoices itemize crate counts, destination codes, and handling instructions for fragile goods.",
]

TOPIC_FILLERS = {
    "chemistry": [
        "Laboratory notebooks track titration endpoints, reagent purity grades, and fume-hood clearance times.",
        "Spectroscopy primers explain absorption peaks, baseline correction, and sample-cell cleaning routines.",
        "Safety binders list incompatible acids, spill response steps, and glove material ratings.",
    ],
    "geography": [
        "Atlases compare river basins, coastal erosion rates, and highland settlement density.",
        "Field guides describe ridge formations, seasonal floodplains, and caravan route markers.",
        "Cartography notes cover scale bars, contour intervals, and projection tradeoffs.",
    ],
    "history": [
        "Chronicles recount trade embargoes, succession disputes, and reconstruction after drought years.",
        "Archive indexes list treaty copies, census ledgers, and letters from provincial clerks.",
        "Lecture outlines summarize reforms, border revisions, and shifts in civic administration.",
    ],
    "engineering": [
        "Design reviews examine load paths, fastener grades, and tolerance stacks on mating surfaces.",
        "Shop travelers document heat treatment batches, inspection stamps, and rework loops.",
        "Reliability memos discuss vibration spectra, seal wear, and spare-part lead times.",
    ],
    "biology": [
        "Field journals note flowering windows, pollinator counts, and soil acidity near stream banks.",
        "Specimen catalogs record wing spans, coloration variants, and collection coordinates.",
        "Ecology briefs summarize food webs, invasive species alerts, and habitat restoration plots.",
    ],
    "institutions": [
        "Bylaws describe membership tiers, voting quorums, and conflict-of-interest disclosures.",
        "Annual reports list endowments, fellowship awards, and building renovation timelines.",
        "Minutes capture motions tabled, budget amendments, and committee appointments.",
    ],
    "security": [
        "Access policies define badge zones, visitor escorts, and key rotation intervals.",
        "Incident playbooks cover lockouts, audit trails, and escalation contacts.",
        "Training modules review phishing drills, password hygiene, and device inventory checks.",
    ],
    "astronomy": [
        "Observatory logs list seeing conditions, filter choices, and calibration lamp exposures.",
        "Orbital primers explain eccentricity, resonance, and eclipse seasons.",
        "Catalog notes identify faint companions, proper motion, and spectral class updates.",
    ],
    "materials": [
        "Metallurgy briefs compare hardness scores, grain size, and corrosion coupons.",
        "Foundry sheets record pour temperatures, mold coatings, and scrap rates.",
        "Composite guides discuss resin ratios, cure cycles, and fiber orientation.",
    ],
    "physics": [
        "Lab manuals describe interference fringes, detector gain, and dark-count rates.",
        "Lecture notes review energy bands, scattering angles, and unit conversions.",
        "Instrument logs track laser power, alignment drift, and cooling water flow.",
    ],
    "arts": [
        "Program notes discuss motif development, instrumentation, and premiere venues.",
        "Rehearsal diaries mention tempo maps, cue sheets, and seating charts.",
        "Criticism columns compare phrasing choices, dynamics, and audience reception.",
    ],
    "computing": [
        "Release notes list scheduler fixes, cache heuristics, and ABI compatibility caveats.",
        "Bench harnesses report latency percentiles, memory footprints, and thermal throttling.",
        "Architecture briefs outline interconnect widths, interrupt latency, and DMA paths.",
    ],
    "transport": [
        "Timetables summarize dwell times, crossing gates, and freight priority windows.",
        "Maintenance yards track wheel wear, brake pads, and overhead line inspections.",
        "Dispatch memos coordinate crew changes, weather holds, and siding capacity.",
    ],
    "literature": [
        "Annotations highlight chapter structure, recurring symbols, and translator footnotes.",
        "Reading lists pair primary texts with essays on form, voice, and reception history.",
        "Catalog cards record edition numbers, bindings, and provenance stamps.",
    ],
    "alchemy": [
        "Herbals describe drying racks, decoction times, and storage in amber vials.",
        "Workshop ledgers list mortar lots, distillation yields, and label conventions.",
        "Cautionary notes warn about incompatible infusions and ventilation requirements.",
    ],
    "logistics": [
        "Route planners weigh axle limits, layover yards, and customs paperwork queues.",
        "Warehouse dashboards show pick rates, aisle congestion, and pallet replenishment.",
        "Manifests enumerate seal numbers, temperature ranges, and handover signatures.",
    ],
    "culture": [
        "Festival guides list procession routes, volunteer shifts, and craft stall maps.",
        "Ethnographies describe kinship terms, gift exchanges, and seasonal ceremonies.",
        "Museum panels explain textile patterns, oral histories, and regional dialects.",
    ],
    "architecture": [
        "Blueprints annotate stair cores, facade joints, and daylighting studies.",
        "Site reports cover soil borings, crane placements, and scaffolding permits.",
        "Design critiques discuss massing, material palette, and public circulation.",
    ],
    "communications": [
        "Radio manuals cover channel spacing, antenna gain, and interference mitigation.",
        "Network runbooks list failover paths, packet loss thresholds, and on-call rotations.",
        "Spectrum notes summarize licensed bands, duty cycles, and indoor propagation.",
    ],
}


def _topic_pool(topic: str) -> list[str]:
    return TOPIC_FILLERS.get(topic, NEUTRAL_PARAGRAPHS[:3])


def build_filler(rng: random.Random, n_paragraphs: int, topic: str | None = None) -> list[str]:
    """Return filler paragraphs; topic-similar when topic is set."""
    if n_paragraphs <= 0:
        return []
    if topic:
        pool = _topic_pool(topic) + NEUTRAL_PARAGRAPHS
    else:
        pool = list(NEUTRAL_PARAGRAPHS)
    out: list[str] = []
    while len(out) < n_paragraphs:
        chunk = list(pool)
        rng.shuffle(chunk)
        out.extend(chunk)
    return out[:n_paragraphs]
