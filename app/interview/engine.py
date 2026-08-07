"""Step sequencing, skip logic and the mapping from answers to model content.

Two design rules keep this boring:

  * Elements and relationships derived from the questionnaire are a pure
    function of the stored answers. Applying an answer rebuilds them rather
    than patching them, so there is no way for the model to drift away from
    what the user typed.
  * Element and relationship identifiers are reused whenever the same item is
    still present, so relationships survive a rename or a reorder.
"""

from typing import Any, Dict, List, Optional

from .. import i18n
from ..model import element_types as et
from ..model import relationships as rel
from ..model.schema import Assumption, Element, Relationship
from . import questionnaire as qn


class EngineError(ValueError):
    """A rejected answer. The message is shown to the user as-is."""


# --------------------------------------------------------------------------
# Visibility
# --------------------------------------------------------------------------


def step_is_visible(model, step):
    if step.layer is None:
        return True
    return step.layer in model.layers_in_scope


def _answer_item_count(model, question_id):
    value = model.answers.get(question_id)
    if isinstance(value, list):
        return len([item for item in value if _item_name(item)])
    return 0


def _item_name(item):
    if not isinstance(item, dict):
        return ""
    return (item.get("name") or "").strip()


def grid_candidates(model, question):
    """The elements a relationship grid can offer on each side."""
    source_types = set(question.resolved_source_types())
    target_types = set(question.resolved_target_types())
    sources = [e for e in model.elements if e.type in source_types]
    targets = [e for e in model.elements if e.type in target_types]
    return sources, targets


def question_is_visible(model, questionnaire, question):
    step = questionnaire.step(question.step_id)
    if not step_is_visible(model, step):
        return False
    if question.depends_on:
        if _answer_item_count(model, question.depends_on) == 0:
            return False
    if question.type == "relationship_grid":
        sources, targets = grid_candidates(model, question)
        if not sources or not targets:
            return False
        same_side = set(question.resolved_source_types()) == set(
            question.resolved_target_types()
        )
        if same_side and len(sources) < 2:
            return False
        # A grid whose only possible pairing is an element with itself is useless.
        if len(sources) == 1 and len(targets) == 1 and sources[0].id == targets[0].id:
            return False
    return True


def visible_questions(model, questionnaire, step):
    return [q for q in step.questions if question_is_visible(model, questionnaire, q)]


# --------------------------------------------------------------------------
# Progress
# --------------------------------------------------------------------------


def _is_answered(model, question):
    if question.id not in model.answers:
        return False
    value = model.answers[question.id]
    if value is None:
        return False
    if isinstance(value, (list, dict, str)):
        return len(value) > 0
    return True


def step_state(model, questionnaire, step, messages=None):
    messages = messages or i18n.load()
    visible = step_is_visible(model, step)
    questions = visible_questions(model, questionnaire, step) if visible else []
    answered = [q for q in questions if _is_answered(model, q)]
    required_missing = [q.id for q in questions if q.required and not _is_answered(model, q)]
    return {
        "id": step.id,
        "index": step.index,
        "title": step.title,
        "layer": step.layer,
        "layer_label": messages.t("layer.%s" % step.layer) if step.layer else None,
        "blurb": step.blurb,
        "visible": visible,
        "skipped_reason": (
            None
            if visible
            else messages.t(
                "engine.step_out_of_scope", layer=messages.t("layer.%s" % step.layer)
            )
        ),
        "question_ids": [q.id for q in questions],
        "total": len(questions),
        "answered": len(answered),
        "required_missing": required_missing,
        "complete": visible and not required_missing,
        "element_count": len(model.elements_in_layer(step.layer)) if step.layer else 0,
    }


def all_step_states(model, questionnaire, messages=None):
    messages = messages or i18n.load()
    return [step_state(model, questionnaire, step, messages) for step in questionnaire.steps]


def visible_question_payload(model, questionnaire, step, messages=None):
    """Questions for one step, each with the extra data the front end needs."""
    messages = messages or i18n.load()
    payload = []
    for question in visible_questions(model, questionnaire, step):
        item = question.as_dict(messages)
        item["value"] = model.answers.get(question.id)
        if question.type == "relationship_grid":
            sources, targets = grid_candidates(model, question)
            item["sources"] = [_element_option(e, messages) for e in sources]
            item["targets"] = [_element_option(e, messages) for e in targets]
            item["pair_options"] = _pair_options(sources, targets, question)
        payload.append(item)
    return payload


def _element_option(element, messages):
    return {
        "id": element.id,
        "name": element.name,
        "type": element.type,
        "type_label": messages.t("element.%s.label" % element.type),
        "layer": element.layer,
    }


def grid_default(question, source_type, target_type):
    """The relationship a grid means for one pair.

    A grid covers several type pairings and names one default. Where that
    default is not legal for a particular pair - a Resource pointing at a
    Capability is an assignment, not a realization - the strongest legal
    relationship for that pair is used instead. The front end and the engine
    both call this, so what the user sees is what gets written.
    """
    allowed = rel.allowed_relationships(source_type, target_type)
    if question.default_relationship in allowed:
        return question.default_relationship
    return allowed[0]


def connect_subjects(model, questionnaire, messages=None):
    """The relationship step pivoted from grids to source elements.

    The stored answers do not change shape at all: they stay keyed by grid
    question id, exactly as the matrix wrote them. This only reorganises the
    same information so the front end can ask about one element at a time,
    which turns "consider 753 cells" into "answer a handful of questions about
    this thing, then move on".
    """
    messages = messages or i18n.load()
    grids = [
        grid
        for grid in questionnaire.relationship_grids()
        if question_is_visible(model, questionnaire, grid)
    ]

    chosen = {}
    for grid in grids:
        for entry in model.answers.get(grid.id) or []:
            chosen[(grid.id, entry.get("source"), entry.get("target"))] = entry

    subjects = []
    for element in model.elements:
        groups = []
        for grid in grids:
            if element.type not in set(grid.resolved_source_types()):
                continue
            _, targets = grid_candidates(model, grid)
            rows = []
            for target in targets:
                if target.id == element.id:
                    continue
                allowed = rel.allowed_relationships(element.type, target.type)
                picked = chosen.get((grid.id, element.id, target.id))
                rows.append(
                    {
                        "id": target.id,
                        "name": target.name,
                        "type": target.type,
                        "type_label": messages.t("element.%s.label" % target.type),
                        "allowed": allowed,
                        "exact": rel.is_exact_pair(element.type, target.type),
                        "default": grid_default(grid, element.type, target.type),
                        "selected": bool(picked),
                        "selected_type": (picked or {}).get("type"),
                        "access_mode": (picked or {}).get("access_mode"),
                    }
                )
            if rows:
                groups.append(
                    {
                        "question_id": grid.id,
                        "prompt": grid.subject_prompt or grid.prompt,
                        "hint": grid.hint,
                        "why": grid.why,
                        "access_modes": grid.access_modes,
                        "targets": rows,
                        "chosen": len([r for r in rows if r["selected"]]),
                    }
                )
        if not groups:
            continue
        subjects.append(
            {
                "element": _element_option(element, messages),
                "groups": groups,
                "chosen": sum(group["chosen"] for group in groups),
                "options": sum(len(group["targets"]) for group in groups),
            }
        )
    return subjects


def _pair_options(sources, targets, question):
    """For every source/target type pair on this grid, the legal relationships."""
    out = {}
    for source_type in sorted(set(e.type for e in sources)):
        for target_type in sorted(set(e.type for e in targets)):
            key = "%s>%s" % (source_type, target_type)
            out[key] = {
                "allowed": rel.allowed_relationships(source_type, target_type),
                "exact": rel.is_exact_pair(source_type, target_type),
                "default": grid_default(question, source_type, target_type),
            }
    return out


# --------------------------------------------------------------------------
# Applying an answer
# --------------------------------------------------------------------------


def apply_answer(model, questionnaire, question_id, value, config):
    """Store one answer and rebuild everything derived from it.

    Raises EngineError with a user-readable message on a payload that does not
    match the question type.
    """
    question = questionnaire.question(question_id)
    value = _coerce(question, value, config)
    model.answers[question_id] = value

    if question.type in ("text", "textarea", "single_select", "multi_select"):
        _apply_project_field(model, question, value)
    elif question.type == "item_list":
        collection = question.maps_to.get("collection")
        if collection == "assumptions":
            _apply_assumptions(model, value)
        else:
            _sync_elements(model, question, value, config)
    elif question.type == "relationship_grid":
        pass  # handled wholesale by the rebuild below

    _reorder_elements(model, questionnaire)
    _rebuild_question_relationships(model, questionnaire)
    model.prune_dangling_relationships()
    model.project.updated = config.now_iso()
    return model


def _coerce(question, value, config):
    """Check the payload shape and normalise it. Rejects rather than guesses."""
    if question.type in ("text", "textarea"):
        if value is None:
            return ""
        if not isinstance(value, str):
            raise EngineError(config.messages.t("engine.error.text", question=question.id))
        return value.strip()

    if question.type == "single_select":
        if value in (None, ""):
            return ""
        if not isinstance(value, str):
            raise EngineError(config.messages.t("engine.error.single", question=question.id))
        allowed = [o["value"] for o in question.normalised_options()]
        if value not in allowed:
            raise EngineError(
                config.messages.t("engine.error.not_option", value=value, question=question.id)
            )
        return value

    if question.type == "multi_select":
        if value is None:
            return []
        if not isinstance(value, list):
            raise EngineError(config.messages.t("engine.error.multi", question=question.id))
        allowed = [o["value"] for o in question.normalised_options()]
        out = []
        for item in value:
            if item not in allowed:
                raise EngineError(
                    config.messages.t("engine.error.not_option", value=item, question=question.id)
                )
            if item not in out:
                out.append(item)
        return out

    if question.type == "item_list":
        if value is None:
            return []
        if not isinstance(value, list):
            raise EngineError(config.messages.t("engine.error.items", question=question.id))
        out = []
        for raw in value:
            if not isinstance(raw, dict):
                raise EngineError(
                    config.messages.t("engine.error.item_object", question=question.id)
                )
            name = (raw.get("name") or "").strip()
            if not name:
                continue  # a blank row is how the front end represents "not filled in"
            item = {"name": _truncate(name, config.max_label_chars)}
            for field_name in qn.ITEM_FIELDS:
                if field_name == "name" or field_name not in question.fields:
                    continue
                item[field_name] = _clean_field(field_name, raw.get(field_name), config)
            confidence = raw.get("confidence")
            item["confidence"] = confidence if confidence in et.CONFIDENCES else "stated"
            out.append(item)
        return out

    if question.type == "relationship_grid":
        if value is None:
            return []
        if not isinstance(value, list):
            raise EngineError(config.messages.t("engine.error.grid", question=question.id))
        out = []
        for raw in value:
            if not isinstance(raw, dict):
                raise EngineError(
                    config.messages.t("engine.error.grid_object", question=question.id)
                )
            source = raw.get("source")
            target = raw.get("target")
            if not source or not target:
                continue
            if source == target:
                raise EngineError(
                    config.messages.t("engine.error.self_link", element=source)
                )
            entry = {"source": source, "target": target}
            if raw.get("type"):
                entry["type"] = raw["type"]
            mode = raw.get("access_mode")
            if question.access_modes and mode in rel.ACCESS_MODES:
                entry["access_mode"] = mode
            if raw.get("label"):
                entry["label"] = _truncate(str(raw["label"]), config.max_label_chars)
            if entry not in out:
                out.append(entry)
        return out

    raise EngineError(config.messages.t("engine.error.unsupported", type=question.type))


def _clean_field(field_name, raw, config):
    if raw is None:
        raw = ""
    if not isinstance(raw, str):
        raw = str(raw)
    raw = raw.strip()
    if field_name == "status":
        return raw if raw in et.STATUSES else "as-is"
    if field_name == "criticality":
        return raw if raw in et.CRITICALITIES else "unknown"
    return _truncate(raw, config.max_label_chars * 4)


def _truncate(text, limit):
    if len(text) <= limit:
        return text
    return text[: limit - 1].rstrip() + "…"


def _apply_project_field(model, question, value):
    field = question.maps_to.get("field")
    if not field:
        return
    if field == "layers_in_scope":
        chosen = [layer for layer in et.LAYERS if layer in (value or [])]
        model.layers_in_scope = chosen
        return
    if field == "project.audience":
        model.project.audience = list(value or [])
        return
    attribute = field.split(".", 1)[1]
    setattr(model.project, attribute, value or "")


def _apply_assumptions(model, items):
    model.assumptions = [
        Assumption(
            text=item.get("name", ""),
            owner=item.get("owner", ""),
            verify_by=item.get("description", ""),
        )
        for item in items
    ]


def _sync_elements(model, question, items, config):
    """Replace the elements sourced from this question, reusing ids by name."""
    marker = "answer:%s" % question.id
    existing = model.elements_from_answer(question.id)
    by_name = {}
    for element in existing:
        by_name.setdefault(element.name.strip().lower(), []).append(element)

    taken = model.taken_ids()
    rebuilt = []
    for item in items:
        name = item["name"]
        reuse = None
        bucket = by_name.get(name.strip().lower())
        if bucket:
            reuse = bucket.pop(0)
        if reuse is None:
            element = Element.create(question.element_type, name, taken, source=marker)
            taken.add(element.id)
        else:
            element = reuse
        element.name = name
        element.type = question.element_type
        element.layer = et.layer_of(question.element_type)
        element.source = marker
        element.confidence = item.get("confidence", "stated")
        for field_name in qn.ITEM_FIELDS:
            if field_name == "name":
                continue
            if field_name in question.fields:
                setattr(element, field_name, item.get(field_name, ""))
        # Fields this question does not collect keep their dataclass default.
        if "status" not in question.fields:
            element.status = element.status or "as-is"
        if "criticality" not in question.fields:
            element.criticality = element.criticality or "unknown"
        rebuilt.append(element)

    kept = [e for e in model.elements if e.source != marker]
    model.elements = kept + rebuilt


def _reorder_elements(model, questionnaire):
    """Canonical element order: bank order, then the order the user typed them.

    Deterministic ordering is what makes the exported files stable.
    """
    order = {}
    for index, question in enumerate(questionnaire.item_list_questions()):
        order["answer:%s" % question.id] = index

    def sort_key(pair):
        position, element = pair
        return (order.get(element.source, len(order)), position)

    indexed = list(enumerate(model.elements))
    grouped = {}
    for position, element in indexed:
        grouped.setdefault(element.source, []).append((position, element))

    result = []
    for source in sorted(grouped, key=lambda s: order.get(s, len(order))):
        for _, element in grouped[source]:
            result.append(element)
    model.elements = result


ACCESS_LABELS = {"read": "read", "write": "write", "readwrite": "read/write"}


def _rebuild_question_relationships(model, questionnaire):
    """Regenerate every relationship the grids imply, keeping manual ones."""
    manual = [r for r in model.relationships if r.derived_from != "question"]
    previous = {}
    for relationship in model.relationships:
        if relationship.derived_from == "question":
            previous[(relationship.source, relationship.target, relationship.type)] = relationship

    by_id = dict((e.id, e) for e in model.elements)
    taken = set(r.id for r in manual)
    rebuilt = []
    seen_pairs = set()

    for question in questionnaire.relationship_grids():
        for entry in model.answers.get(question.id) or []:
            source = by_id.get(entry.get("source"))
            target = by_id.get(entry.get("target"))
            if source is None or target is None:
                continue
            requested = entry.get("type") or grid_default(question, source.type, target.type)
            type_key, legality = rel.resolve(source.type, target.type, requested)
            key = (source.id, target.id, type_key)
            if key in seen_pairs:
                continue
            seen_pairs.add(key)
            label = entry.get("label", "")
            if type_key == "access" and entry.get("access_mode"):
                label = ACCESS_LABELS[entry["access_mode"]]
            reuse = previous.get(key)
            if reuse is not None:
                relationship = reuse
            else:
                relationship = Relationship.create(type_key, source.id, target.id, taken)
                taken.add(relationship.id)
            relationship.type = type_key
            relationship.source = source.id
            relationship.target = target.id
            relationship.label = label
            relationship.derived_from = "question"
            relationship.legality = legality
            rebuilt.append(relationship)

    model.relationships = manual + rebuilt


# --------------------------------------------------------------------------
# Reporting
# --------------------------------------------------------------------------


def model_overview(model, questionnaire, messages=None):
    messages = messages or i18n.load()
    """Counts the review screen and the results screen both need."""
    per_layer = []
    for layer in et.LAYERS:
        elements = model.elements_in_layer(layer)
        if not elements and layer not in model.layers_in_scope:
            continue
        per_type = {}
        for element in elements:
            per_type[element.type] = per_type.get(element.type, 0) + 1
        per_layer.append(
            {
                "layer": layer,
                "label": messages.t("layer.%s" % layer),
                "in_scope": layer in model.layers_in_scope,
                "count": len(elements),
                "by_type": [
                    {"type": key, "label": messages.t("element.%s.label" % key), "count": per_type[key]}
                    for key in sorted(per_type)
                ],
            }
        )
    fallbacks = [r for r in model.relationships if r.legality == rel.LEGALITY_FALLBACK]
    return {
        "elements": len(model.elements),
        "relationships": len(model.relationships),
        "fallback_associations": len(fallbacks),
        "layers": per_layer,
        "assumptions": len(model.assumptions),
    }


def open_questions(model, questionnaire):
    """Visible optional questions the user never answered, in step order."""
    out = []
    for step in questionnaire.steps:
        if not step_is_visible(model, step):
            continue
        for question in visible_questions(model, questionnaire, step):
            if question.required or _is_answered(model, question):
                continue
            out.append(
                {
                    "question_id": question.id,
                    "step_id": step.id,
                    "step_title": step.title,
                    "prompt": question.prompt,
                    "why": question.why,
                }
            )
    return out


def element_edits(model, edits, config):
    """Apply the corrections made on the review screen.

    Only name, status, owner, criticality, description and the two cost fields
    can be corrected here. Type and layer are not editable: changing them would
    invalidate relationships that were legal when they were created.
    """
    editable = ("name", "description", "status", "owner", "criticality", "cost_build", "cost_run")
    by_id = dict((e.id, e) for e in model.elements)
    changed = 0
    for edit in edits or []:
        if not isinstance(edit, dict):
            raise EngineError(config.messages.t("engine.error.edit_object"))
        element = by_id.get(edit.get("id"))
        if element is None:
            raise EngineError(config.messages.t("engine.error.unknown_element", id=edit.get("id")))
        for field_name in editable:
            if field_name not in edit:
                continue
            value = _clean_field(field_name, edit.get(field_name), config)
            if field_name == "name":
                value = _truncate((edit.get("name") or "").strip(), config.max_label_chars)
                if not value:
                    raise EngineError(config.messages.t("engine.error.empty_name"))
            if getattr(element, field_name) != value:
                setattr(element, field_name, value)
                _write_edit_back_to_answer(model, element, field_name, value)
                changed += 1
    if changed:
        model.project.updated = config.now_iso()
    return changed


def _write_edit_back_to_answer(model, element, field_name, value):
    """Keep the stored answer in step with a correction made on the review screen.

    Answers are the source of truth: _sync_elements rebuilds elements from them.
    Without this write-back, re-answering the originating question would quietly
    undo the correction.
    """
    if not element.source.startswith("answer:"):
        return
    question_id = element.source.split(":", 1)[1]
    items = model.answers.get(question_id)
    if not isinstance(items, list):
        return
    siblings = model.elements_from_answer(question_id)
    try:
        position = siblings.index(element)
    except ValueError:
        return
    if position >= len(items):
        return
    if isinstance(items[position], dict):
        items[position][field_name] = value
