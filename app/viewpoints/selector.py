"""Decides which viewpoints can be generated, and what goes on each page.

A viewpoint that cannot be generated is never emitted as an empty page. It is
recorded with a reason that names the missing input and the interview step that
would supply it, because telling the user what is missing is half the product.
"""

from typing import Dict, List, Optional

from .. import i18n
from ..model import element_types as et
from ..model import relationships as rel
from . import registry

MAX_ELEMENTS_PER_PAGE = 25


class Page(object):
    """One diagram page: a viewpoint, possibly one part of a split viewpoint."""

    def __init__(self, viewpoint, elements, relationships, name, note="", part=1, of=1, kind="single"):
        self.viewpoint = viewpoint
        self.elements = elements
        self.relationships = relationships
        self.name = name
        self.note = note
        self.part = part
        self.of = of
        self.kind = kind  # "single", "summary" or "detail"

    @property
    def viewpoint_id(self):
        return self.viewpoint["id"]

    @property
    def layout(self):
        return self.viewpoint["layout"]

    def as_dict(self):
        return {
            "viewpoint_id": self.viewpoint_id,
            "name": self.name,
            "note": self.note,
            "part": self.part,
            "of": self.of,
            "kind": self.kind,
            "elements": len(self.elements),
            "relationships": len(self.relationships),
        }


# --------------------------------------------------------------------------
# Requirement clauses
# --------------------------------------------------------------------------


def _clause_matches(model, clause):
    if clause["kind"] == "elements":
        matched = _elements_matching(model, clause.get("types"), clause.get("layers"))
        return len(matched) >= clause["count"], len(matched)
    if clause["kind"] == "layers":
        present = model.layers_present()
        return len(present) >= clause["count"], len(present)
    if clause["kind"] == "relationships":
        matched = _relationships_matching(model, clause)
        return len(matched) >= clause["count"], len(matched)
    raise ValueError("unknown clause kind %r" % clause["kind"])


def _elements_matching(model, types, layers):
    types = set(types or [])
    layers = set(layers or [])
    out = []
    for element in model.elements:
        if types and element.type in types:
            out.append(element)
        elif layers and element.layer in layers:
            out.append(element)
    return out


def _relationships_matching(model, clause):
    by_id = dict((e.id, e) for e in model.elements)
    source_types = set(clause.get("source_types") or [])
    target_types = set(clause.get("target_types") or [])
    types = set(clause.get("types") or [])
    out = []
    for relationship in model.relationships:
        source = by_id.get(relationship.source)
        target = by_id.get(relationship.target)
        if source is None or target is None:
            continue
        if source_types and source.type not in source_types:
            continue
        if target_types and target.type not in target_types:
            continue
        if types and relationship.type not in types:
            continue
        out.append(relationship)
    return out


def _step_that_supplies(clause, questionnaire):
    """The interview step whose answers would satisfy this clause."""
    wanted_types = set(clause.get("types") or [])
    wanted_types.update(clause.get("source_types") or [])
    wanted_types.update(clause.get("target_types") or [])
    wanted_layers = set(clause.get("layers") or [])
    for type_key in wanted_types:
        wanted_layers.add(et.layer_of(type_key))

    if clause["kind"] == "relationships":
        return questionnaire.step("relationships")
    if clause["kind"] == "layers":
        return None
    for step in questionnaire.steps:
        if step.layer and step.layer in wanted_layers:
            return step
    return None


def _clause_reason(clause, model, messages):
    _, found = _clause_matches(model, clause)
    if clause["kind"] == "layers":
        return messages.t(
            "selector.reason.layers",
            found=found,
            layer_word=messages.t(
                "selector.layers.one" if found == 1 else "selector.layers.many"
            ),
            count=clause["count"],
        )
    one = messages.t("noun.%s.one" % clause["noun"])
    many = messages.t("noun.%s.many" % clause["noun"])
    if found == 0:
        if clause["count"] == 1:
            return messages.t("selector.reason.none_one", noun=one)
        return messages.t("selector.reason.none_many", noun=many)
    return messages.t(
        "selector.reason.partial",
        found=found,
        count=clause["count"],
        noun=many,
        verb=messages.t(
            "selector.reason.partial_verb_one"
            if found == 1
            else "selector.reason.partial_verb_many"
        ),
    )


def evaluate(model, questionnaire, viewpoint, messages=None):
    """Return (can_generate, reason). reason is "" when it can be generated."""
    messages = messages or i18n.load()
    unmet = []
    for clause in viewpoint["required"]:
        ok, _ = _clause_matches(model, clause)
        if not ok:
            unmet.append(clause)
    if not unmet:
        return True, ""

    parts = [_clause_reason(clause, model, messages) for clause in unmet]
    steps = []
    for clause in unmet:
        step = _step_that_supplies(clause, questionnaire)
        if step is not None and step.title not in steps:
            steps.append(step.title)
    reason = messages.t(
        "selector.not_generated",
        name=messages.t("viewpoint.%s.name" % viewpoint["id"]),
        reasons=messages.t("selector.and").join(parts),
    )
    if steps:
        reason += messages.t(
            "selector.answer_step.one" if len(steps) == 1 else "selector.answer_step.many",
            steps=messages.t("selector.step_join").join(steps),
        )
    elif any(clause["kind"] == "layers" for clause in unmet):
        reason += messages.t("selector.more_layers")
    return False, reason


# --------------------------------------------------------------------------
# Page content
# --------------------------------------------------------------------------


def _page_elements(model, viewpoint):
    include_types = set(viewpoint.get("include_types") or [])
    include_layers = set(viewpoint.get("include_layers") or [])
    if not include_types and not include_layers:
        return list(model.elements)
    return [
        element
        for element in model.elements
        if element.type in include_types or element.layer in include_layers
    ]


def _page_relationships(model, viewpoint, elements):
    allowed = set(viewpoint["relationships"])
    on_page = set(element.id for element in elements)
    return [
        relationship
        for relationship in model.relationships
        if relationship.type in allowed
        and relationship.source in on_page
        and relationship.target in on_page
    ]


def _apply_focus(viewpoint, elements, relationships):
    """Keep focus-type elements plus whatever is actually connected to them."""
    focus_types = set(viewpoint.get("focus_types") or [])
    if not focus_types:
        return elements, relationships
    focus_ids = set(e.id for e in elements if e.type in focus_types)
    connected = set(focus_ids)
    for relationship in relationships:
        if relationship.source in focus_ids:
            connected.add(relationship.target)
        if relationship.target in focus_ids:
            connected.add(relationship.source)
    kept = [e for e in elements if e.id in connected]
    kept_ids = set(e.id for e in kept)
    kept_relationships = [
        r for r in relationships if r.source in kept_ids and r.target in kept_ids
    ]
    return kept, kept_relationships


def build_content(model, viewpoint):
    elements = _page_elements(model, viewpoint)
    relationships = _page_relationships(model, viewpoint, elements)
    return _apply_focus(viewpoint, elements, relationships)


# --------------------------------------------------------------------------
# The 25-element split rule
# --------------------------------------------------------------------------


def _dominant_relationship(relationships):
    counts = {}
    for relationship in relationships:
        counts[relationship.type] = counts.get(relationship.type, 0) + 1
    if not counts:
        return None
    best = max(counts.values())
    tied = [name for name, count in counts.items() if count == best]
    # Ties break towards the stronger relationship, so the split is deterministic.
    for name in rel.RELATIONSHIP_STRENGTH:
        if name in tied:
            return name
    return tied[0]


def _degree(elements, relationships):
    counts = dict((element.id, 0) for element in elements)
    for relationship in relationships:
        if relationship.source in counts:
            counts[relationship.source] += 1
        if relationship.target in counts:
            counts[relationship.target] += 1
    return counts


def _groups_by_relationship(elements, relationships, relationship_type):
    """Connected components of the subgraph made only of one relationship type."""
    order = dict((element.id, index) for index, element in enumerate(elements))
    parent = dict((element.id, element.id) for element in elements)

    def find(node):
        while parent[node] != node:
            parent[node] = parent[parent[node]]
            node = parent[node]
        return node

    def union(a, b):
        root_a, root_b = find(a), find(b)
        if root_a == root_b:
            return
        # Point at the element that appears first, so components are stable.
        if order[root_a] <= order[root_b]:
            parent[root_b] = root_a
        else:
            parent[root_a] = root_b

    for relationship in relationships:
        if relationship.type != relationship_type:
            continue
        if relationship.source in parent and relationship.target in parent:
            union(relationship.source, relationship.target)

    buckets = {}
    for element in elements:
        buckets.setdefault(find(element.id), []).append(element)
    return [buckets[key] for key in sorted(buckets, key=lambda k: order[k])]


def _pack(groups, limit):
    """Greedily pack groups into pages of at most `limit` elements."""
    pages = []
    current = []
    for group in groups:
        if len(group) > limit:
            # A single component too big to fit: give it pages of its own.
            if current:
                pages.append(current)
                current = []
            for start in range(0, len(group), limit):
                pages.append(group[start : start + limit])
            continue
        if len(current) + len(group) > limit:
            pages.append(current)
            current = []
        current.extend(group)
    if current:
        pages.append(current)
    return pages


def split_pages(viewpoint, elements, relationships, messages=None, limit=MAX_ELEMENTS_PER_PAGE):
    """One Page when it fits, otherwise a summary page plus detail pages."""
    messages = messages or i18n.load()
    viewpoint = registry.localized(viewpoint, messages)
    if len(elements) <= limit:
        return [
            Page(
                viewpoint,
                elements,
                relationships,
                name=viewpoint["name"],
                kind="single",
            )
        ]

    dominant = _dominant_relationship(relationships) or "association"
    degrees = _degree(elements, relationships)
    order = dict((element.id, index) for index, element in enumerate(elements))
    ranked = sorted(elements, key=lambda e: (-degrees[e.id], order[e.id]))
    summary_elements = ranked[:limit]
    summary_ids = set(e.id for e in summary_elements)
    # Keep the model's element order on the page itself; only the choice is ranked.
    summary_elements = [e for e in elements if e.id in summary_ids]
    summary_relationships = [
        r for r in relationships if r.source in summary_ids and r.target in summary_ids
    ]

    groups = _groups_by_relationship(elements, relationships, dominant)
    chunks = _pack(groups, limit)

    pages = [
        Page(
            viewpoint,
            summary_elements,
            summary_relationships,
            name=messages.t("selector.page.summary_suffix", name=viewpoint["name"]),
            note=messages.t(
                "selector.split.summary",
                total=len(elements),
                limit=limit,
                shown=len(summary_elements),
                parts=len(chunks),
                relationship=dominant,
            ),
            part=1,
            of=len(chunks) + 1,
            kind="summary",
        )
    ]
    for index, chunk in enumerate(chunks):
        chunk_ids = set(e.id for e in chunk)
        pages.append(
            Page(
                viewpoint,
                chunk,
                [r for r in relationships if r.source in chunk_ids and r.target in chunk_ids],
                name=messages.t(
                    "selector.page.detail_suffix",
                    name=viewpoint["name"],
                    index=index + 1,
                    parts=len(chunks),
                ),
                note=messages.t(
                    "selector.split.detail",
                    index=index + 1,
                    parts=len(chunks),
                    relationship=dominant,
                ),
                part=index + 2,
                of=len(chunks) + 1,
                kind="detail",
            )
        )
    return pages


# --------------------------------------------------------------------------
# Entry point
# --------------------------------------------------------------------------


def select(model, questionnaire, messages=None, limit=MAX_ELEMENTS_PER_PAGE):
    """Return (pages, generated_ids, skipped) for the whole model."""
    messages = messages or i18n.load()
    pages = []
    generated = []
    skipped = []
    relationship_step = questionnaire.step("relationships").title

    for viewpoint in registry.all_viewpoints():
        name = messages.t("viewpoint.%s.name" % viewpoint["id"])
        can_generate, reason = evaluate(model, questionnaire, viewpoint, messages)
        if not can_generate:
            skipped.append({"viewpoint": viewpoint["id"], "name": name, "reason": reason})
            continue
        elements, relationships = build_content(model, viewpoint)
        if not elements:
            skipped.append(
                {
                    "viewpoint": viewpoint["id"],
                    "name": name,
                    "reason": messages.t(
                        "selector.no_elements", name=name, step=relationship_step
                    ),
                }
            )
            continue
        pages.extend(
            split_pages(viewpoint, elements, relationships, messages, limit=limit)
        )
        generated.append(viewpoint["id"])

    return pages, generated, skipped
