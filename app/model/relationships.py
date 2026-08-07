"""Relationship legality.

SPEC.md section 9 asks for "a legality table keyed by (source_type, target_type)".
That is what this module exposes: LEGALITY is a real dict, built once at import
time by applying the nine rules the spec lists. Building it from named rules
rather than typing out ~3400 pairs by hand keeps it auditable - you can read the
rules, and tests can read the resulting table.

Two deliberate choices, both recorded in docs/decisions.md:
  * "association" is appended to every in-table pair. Association is legal
    between any two ArchiMate elements, so offering it never invents anything,
    and a user who picks it still gets legality "exact".
  * A pair that no rule matches is NOT in the table at all. resolve() then
    returns ["association"] and marks the result as a fallback.
"""

import logging
from typing import Dict, List, Tuple

from . import element_types as et

log = logging.getLogger(__name__)

# Ordered strongest to weakest, exactly as SPEC.md section 9 lists them.
RELATIONSHIP_STRENGTH = (
    "composition",
    "aggregation",
    "assignment",
    "realization",
    "serving",
    "access",
    "influence",
    "triggering",
    "flow",
    "specialization",
    "association",
)

_STRENGTH_INDEX = dict((name, i) for i, name in enumerate(RELATIONSHIP_STRENGTH))

RELATIONSHIP_LABELS = {
    "composition": "is composed of",
    "aggregation": "aggregates",
    "assignment": "is assigned to",
    "realization": "realizes",
    "serving": "serves",
    "access": "accesses",
    "influence": "influences",
    "triggering": "triggers",
    "flow": "flows to",
    "specialization": "is a kind of",
    "association": "is associated with",
}

ACCESS_MODES = ("read", "write", "readwrite")

LEGALITY_EXACT = "exact"
LEGALITY_FALLBACK = "fallback-association"


def _sorted_unique(names):
    seen = []
    for name in names:
        if name not in seen:
            seen.append(name)
    return sorted(seen, key=lambda n: _STRENGTH_INDEX[n])


# --------------------------------------------------------------------------
# Rules. Each takes the two ElementType records and returns a list of
# relationship names, empty when the rule does not apply.
# --------------------------------------------------------------------------


def _same_core_layer(src, tgt):
    return (
        src.layer == tgt.layer
        and src.layer in et.CORE_LADDER
        and src.kind != "motivation"
        and tgt.kind != "motivation"
    )


def rule_structure_to_behaviour(src, tgt):
    """Structure to behaviour of the same layer: assignment."""
    if _same_core_layer(src, tgt) and src.kind in ("active", "interface"):
        if tgt.kind in ("behaviour", "service"):
            return ["assignment"]
    return []


def rule_structure_to_interface(src, tgt):
    """Component or node to interface: composition, assignment."""
    if _same_core_layer(src, tgt) and src.kind == "active" and tgt.kind == "interface":
        return ["composition", "aggregation", "assignment"]
    return []


def rule_same_layer_structure(src, tgt):
    """Structure to structure of the same layer."""
    if _same_core_layer(src, tgt) and src.kind == "active" and tgt.kind == "active":
        return ["composition", "aggregation", "serving", "specialization"]
    return []


def rule_node_to_infrastructure(src, tgt):
    """Node to device or system software: composition, aggregation.

    ArchiMate 3.2 stopped treating Device, System Software, Facility and
    Equipment as subtypes of Node, so this pairing is spelled out.
    """
    if src.key == "Node" and tgt.key in ("Device", "SystemSoftware", "Equipment", "Facility"):
        return ["composition", "aggregation"]
    return []


def rule_behaviour_sequence(src, tgt):
    """Behaviour to behaviour: triggering in sequence, flow with content."""
    if src.kind in ("behaviour", "service") and tgt.kind in ("behaviour", "service"):
        if src.layer == tgt.layer:
            return ["composition", "aggregation", "triggering", "flow", "specialization"]
        return ["triggering", "flow"]
    return []


def rule_behaviour_realizes_service(src, tgt):
    """Internal behaviour realizes the external behaviour of its own layer."""
    if _same_core_layer(src, tgt) and src.kind == "behaviour" and tgt.kind == "service":
        return ["realization"]
    return []


def rule_service_serves(src, tgt):
    """Provider to consumer, within a layer."""
    if src.kind == "service" and src.layer == tgt.layer:
        if tgt.kind in ("active", "interface", "behaviour"):
            return ["serving"]
    return []


def rule_interface_serves(src, tgt):
    """An interface is external active structure: it serves its consumers."""
    if src.kind != "interface":
        return []
    src_rank = et.CORE_LADDER.get(src.layer)
    tgt_rank = et.CORE_LADDER.get(tgt.layer)
    if src_rank is None or tgt_rank is None or tgt_rank < src_rank:
        return []
    if tgt.kind in ("active", "interface", "behaviour", "service"):
        return ["serving"]
    return []


def rule_node_deploys_artifact(src, tgt):
    """A node is assigned to an artifact to say the artifact is deployed on it."""
    if tgt.key == "Artifact" and src.key in ("Node", "Device", "Equipment", "Facility"):
        return ["assignment"]
    return []


def rule_product_bundles(src, tgt):
    """A product aggregates the services and contracts it is made of."""
    if src.key == "Product" and tgt.key in (
        "BusinessService",
        "ApplicationService",
        "TechnologyService",
        "Contract",
        "BusinessInterface",
    ):
        return ["composition", "aggregation"]
    return []


def rule_accesses_passive(src, tgt):
    """Access to a data or business object. Works across layers too.

    ArchiMate 3.2: "the access relationship models the ability of behavior and
    active structure elements to observe or act upon passive structure
    elements". Active structure is included deliberately - the questionnaire
    asks "which application reads or writes which data", and the natural answer
    names an application component rather than one of its functions.
    """
    if src.kind in ("behaviour", "service", "active", "interface") and tgt.kind == "passive":
        return ["access"]
    return []


def rule_passive_structure(src, tgt):
    """Objects compose, aggregate, specialize and realize other objects."""
    if src.kind == "passive" and tgt.kind == "passive":
        if src.layer == tgt.layer:
            return ["composition", "aggregation", "realization", "specialization"]
        if et.CORE_LADDER.get(src.layer, 99) < et.CORE_LADDER.get(tgt.layer, 99):
            return ["realization"]
    return []


def rule_up_the_ladder(src, tgt):
    """More concrete to more abstract across core layers: realization, serving."""
    src_rank = et.CORE_LADDER.get(src.layer)
    tgt_rank = et.CORE_LADDER.get(tgt.layer)
    if src_rank is None or tgt_rank is None or src_rank >= tgt_rank:
        return []
    allowed = ["serving"]
    # Realization upward is how a lower layer implements a higher-layer concept.
    if src.kind in ("behaviour", "service", "passive", "active"):
        allowed.append("realization")
    # Assignment across one step up is the deployment/allocation pairing:
    # a node is assigned to an application component, an application component
    # is assigned to a business process.
    if src.kind == "active" and tgt.kind in ("active", "behaviour") and tgt_rank - src_rank == 1:
        allowed.append("assignment")
    return allowed


def rule_motivation_to_motivation(src, tgt):
    """Motivation to motivation: influence, realization, specialization."""
    if src.kind == "motivation" and tgt.kind == "motivation":
        return ["aggregation", "realization", "influence", "specialization"]
    return []


def rule_core_realizes_motivation(src, tgt):
    """Any core or implementation element can realize or influence a motivation element."""
    if src.kind != "motivation" and tgt.kind == "motivation":
        return ["realization", "influence"]
    return []


def rule_implementation(src, tgt):
    """Work package -> deliverable -> plateau, and plateau sequencing."""
    out = []
    if src.key == "WorkPackage" and tgt.key == "Deliverable":
        out.append("realization")
    if src.key == "Deliverable" and tgt.key == "Plateau":
        out.append("realization")
    if src.key == "Deliverable" and tgt.layer in et.CORE_LADDER:
        out.append("realization")
    if src.key == "Plateau" and tgt.key == "Plateau":
        out.append("triggering")
    if src.key == "Plateau" and tgt.layer in et.CORE_LADDER:
        out.extend(["composition", "aggregation"])
    if src.key == "WorkPackage" and tgt.key in ("WorkPackage", "ImplementationEvent"):
        out.extend(["triggering", "flow"])
    # A gap is associated with the plateaus either side of it, not composed by
    # them: ArchiMate has no structural relationship for the pairing.
    if "Gap" in (src.key, tgt.key) and "Plateau" in (src.key, tgt.key):
        out.append("association")
    return out


RULES = (
    rule_structure_to_behaviour,
    rule_structure_to_interface,
    rule_same_layer_structure,
    rule_node_to_infrastructure,
    rule_behaviour_sequence,
    rule_behaviour_realizes_service,
    rule_service_serves,
    rule_interface_serves,
    rule_node_deploys_artifact,
    rule_product_bundles,
    rule_accesses_passive,
    rule_passive_structure,
    rule_up_the_ladder,
    rule_motivation_to_motivation,
    rule_core_realizes_motivation,
    rule_implementation,
)


def _build_table():
    table = {}
    keys = sorted(et.ELEMENT_TYPES)
    for src_key in keys:
        src = et.ELEMENT_TYPES[src_key]
        for tgt_key in keys:
            tgt = et.ELEMENT_TYPES[tgt_key]
            allowed = []
            for rule in RULES:
                allowed.extend(rule(src, tgt))
            if not allowed:
                continue
            allowed.append("association")
            table[(src_key, tgt_key)] = _sorted_unique(allowed)
    return table


LEGALITY = _build_table()  # type: Dict[Tuple[str, str], List[str]]


def allowed_relationships(source_type, target_type):
    """Ordered list of legal relationship types, strongest first.

    Returns ["association"] for any pair the table does not cover. The caller
    can tell the two apart with is_exact_pair().
    """
    et.get(source_type)
    et.get(target_type)
    found = LEGALITY.get((source_type, target_type))
    if found is None:
        log.info(
            "no legality rule for (%s, %s); falling back to association",
            source_type,
            target_type,
        )
        return ["association"]
    return list(found)


def is_exact_pair(source_type, target_type):
    return (source_type, target_type) in LEGALITY


def is_legal(source_type, target_type, relationship_type):
    return relationship_type in allowed_relationships(source_type, target_type)


def strongest(source_type, target_type):
    return allowed_relationships(source_type, target_type)[0]


def resolve(source_type, target_type, requested=None):
    """Decide the relationship type and its legality marker.

    Returns (relationship_type, legality) where legality is "exact" or
    "fallback-association". Never invents a relationship: a requested type that
    is not legal for the pair is downgraded to association.
    """
    allowed = allowed_relationships(source_type, target_type)
    exact_pair = is_exact_pair(source_type, target_type)
    if requested is None:
        chosen = allowed[0]
    elif requested in allowed:
        chosen = requested
    else:
        log.info(
            "requested relationship %r is not legal for (%s, %s); using association",
            requested,
            source_type,
            target_type,
        )
        return "association", LEGALITY_FALLBACK
    if not exact_pair:
        return "association", LEGALITY_FALLBACK
    return chosen, LEGALITY_EXACT


def table_size():
    return len(LEGALITY)
