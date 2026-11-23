"""Procedurally varied filler text for padding documents.

Filler is digit-free and avoids proper nouns so it cannot collide with probe
entities or answers.
"""

from __future__ import annotations

import random
from collections.abc import Iterator

_SUBJECTS = [
    "The regional office",
    "A maintenance crew",
    "The planning committee",
    "Field surveyors",
    "The archive staff",
    "Harbor clerks",
    "The transit authority",
    "A volunteer group",
    "The library board",
    "Workshop instructors",
    "The district council",
    "Inspection teams",
    "The procurement desk",
    "A visiting delegation",
    "The records department",
    "Seasonal staff",
    "The editorial team",
    "Site supervisors",
    "The finance subcommittee",
    "A small working group",
]

_VERBS = [
    "reviewed",
    "documented",
    "summarized",
    "postponed",
    "revised",
    "catalogued",
    "inspected",
    "discussed",
    "approved",
    "compared",
    "reorganized",
    "circulated",
    "audited",
    "drafted",
    "simplified",
]

_OBJECTS = [
    "the drainage schedules",
    "the staffing rotations",
    "several equipment inventories",
    "the visitor guidelines",
    "the storage layouts",
    "a set of signage updates",
    "the training materials",
    "pending supply orders",
    "minor route adjustments",
    "the safety checklists",
    "the meeting agendas",
    "older correspondence files",
    "the cleaning procedures",
    "a backlog of permit requests",
    "the shared calendar",
    "the vendor contracts",
    "the onboarding notes",
    "the parking arrangements",
    "the lighting plans",
    "the filing conventions",
]

_TAILS = [
    "before the end of the season.",
    "after a series of delays.",
    "during the weekly meeting.",
    "with input from local residents.",
    "ahead of the next inspection cycle.",
    "without any major objections.",
    "following a request from management.",
    "as part of a broader cleanup effort.",
    "while waiting for further guidance.",
    "in preparation for the coming quarter.",
    "after comparing several alternatives.",
    "to reduce confusion among new staff.",
    "once the weather had improved.",
    "at the suggestion of an outside advisor.",
    "so that the process would be easier to follow.",
]

_CONNECTIVES = [
    "Meanwhile,",
    "Separately,",
    "In addition,",
    "Later that week,",
    "As expected,",
    "By contrast,",
    "Around the same time,",
    "",
    "",
    "",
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
        "Specimen catalogs record wing spans, coloration variants, and collection sites.",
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
        "Release notes list scheduler fixes, cache heuristics, and compatibility caveats.",
        "Benchmark harnesses report latency percentiles, memory footprints, and thermal throttling.",
        "Architecture briefs outline interconnect widths, interrupt latency, and memory access paths.",
    ],
    "transport": [
        "Timetables summarize dwell times, crossing gates, and freight priority windows.",
        "Maintenance yards track wheel wear, brake pads, and overhead line inspections.",
        "Dispatch memos coordinate crew changes, weather holds, and siding capacity.",
    ],
    "literature": [
        "Annotations highlight chapter structure, recurring symbols, and translator footnotes.",
        "Reading lists pair primary texts with essays on form, voice, and reception history.",
        "Catalog cards record edition details, bindings, and provenance stamps.",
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

TOPIC_TERMS = {
    "chemistry": ["reagent storage", "titration methods", "solvent disposal", "sample labeling"],
    "geography": ["river surveys", "regional boundaries", "terrain mapping", "settlement records"],
    "history": ["treaty archives", "census ledgers", "provincial reforms", "old charters"],
    "engineering": ["load testing", "fastener audits", "prototype reviews", "maintenance intervals"],
    "biology": ["specimen collection", "habitat surveys", "species catalogs", "field sampling"],
    "institutions": ["board elections", "membership rules", "endowment reports", "committee charters"],
    "security": ["access badges", "audit logs", "credential rotation", "incident drills"],
    "astronomy": ["telescope scheduling", "orbit catalogs", "sky surveys", "instrument calibration"],
    "materials": ["alloy testing", "hardness trials", "corrosion studies", "casting quality"],
    "physics": ["detector calibration", "beam alignment", "spectral analysis", "vacuum systems"],
    "arts": ["concert programs", "gallery loans", "rehearsal schedules", "commission records"],
    "computing": ["firmware releases", "chip validation", "protocol drafts", "display panels"],
    "transport": ["timetable changes", "rolling stock", "ferry schedules", "line extensions"],
    "literature": ["manuscript drafts", "printing records", "author archives", "edition notes"],
    "alchemy": ["tincture recipes", "herbal stores", "distillation logs", "serum batches"],
    "logistics": ["terminal throughput", "depot transfers", "freight routing", "berth allocation"],
    "culture": ["festival planning", "dialect surveys", "household mottos", "folk traditions"],
    "architecture": ["tower designs", "hall renovations", "facade studies", "structural drawings"],
    "communications": ["radio licensing", "transmitter upkeep", "gateway configuration", "channel plans"],
}


def _neutral_sentence(rng: random.Random) -> str:
    connective = rng.choice(_CONNECTIVES)
    subject = rng.choice(_SUBJECTS)
    if connective:
        subject = subject[0].lower() + subject[1:]
        prefix = connective + " "
    else:
        prefix = ""
    return f"{prefix}{subject} {rng.choice(_VERBS)} {rng.choice(_OBJECTS)} {rng.choice(_TAILS)}"


def _topic_sentence(rng: random.Random, topic: str) -> str:
    terms = TOPIC_TERMS.get(topic)
    if not terms:
        return _neutral_sentence(rng)
    return (
        f"{rng.choice(_SUBJECTS)} {rng.choice(_VERBS)} notes on "
        f"{rng.choice(terms)} {rng.choice(_TAILS)}"
    )


def _neutral_paragraph(rng: random.Random) -> str:
    return " ".join(_neutral_sentence(rng) for _ in range(rng.randint(2, 4)))


def _topic_paragraph(rng: random.Random, topic: str) -> str:
    lines = [rng.choice(TOPIC_FILLERS[topic])] if topic in TOPIC_FILLERS else []
    lines.extend(_topic_sentence(rng, topic) for _ in range(rng.randint(1, 3)))
    rng.shuffle(lines)
    return " ".join(lines)


def iter_filler(
    rng: random.Random,
    topic: str | None = None,
    topic_ratio: float = 0.0,
) -> Iterator[str]:
    """Yield an endless stream of varied filler paragraphs.

    With a topic and topic_ratio > 0, that share of paragraphs is drawn from
    topic-similar text (same domain as the probe, but no probe facts).
    """
    while True:
        if topic and rng.random() < topic_ratio:
            yield _topic_paragraph(rng, topic)
        else:
            yield _neutral_paragraph(rng)


def build_filler(rng: random.Random, n_paragraphs: int, topic: str | None = None) -> list[str]:
    stream = iter_filler(rng, topic=topic, topic_ratio=0.6 if topic else 0.0)
    return [next(stream) for _ in range(max(0, n_paragraphs))]
