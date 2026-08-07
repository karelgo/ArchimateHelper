"""Loads questions.json and refuses to start on a malformed bank.

The bank is data, not code: it can be edited without touching Python. That only
stays safe if a bad edit fails loudly at startup rather than half way through an
interview, which is what validate() is for.
"""

import json
import os
from typing import Dict, List, Optional

from ..model import element_types as et

BANK_DIR = os.path.dirname(os.path.abspath(__file__))


def bank_path(locale="en"):
    """One question bank per locale, same ids and structure in each."""
    return os.path.join(BANK_DIR, "questions.%s.json" % locale)


# Kept for callers that only want the default bank.
QUESTIONS_PATH = bank_path("en")

BANK_SCHEMA_VERSION = "1.0"

QUESTION_TYPES = (
    "text",
    "textarea",
    "single_select",
    "multi_select",
    "item_list",
    "relationship_grid",
)

# The sub-fields an item_list entry may collect. These map onto Element fields.
ITEM_FIELDS = (
    "name",
    "description",
    "status",
    "owner",
    "criticality",
    "cost_build",
    "cost_run",
)

# Intake questions may write into exactly these places on the model.
PROJECT_FIELDS = (
    "project.name",
    "project.purpose",
    "project.decision",
    "project.audience",
    "project.scope_in",
    "project.scope_out",
    "project.horizon",
    "layers_in_scope",
)

COLLECTIONS = ("assumptions",)

RELATIONSHIP_STEP_ID = "relationships"
REVIEW_STEP_ID = "review"
INTAKE_STEP_ID = "intake"


class QuestionnaireError(RuntimeError):
    """A malformed question bank. The message names the offending question."""


class Question(object):
    def __init__(self, raw, step_id):
        self.raw = raw
        self.step_id = step_id
        self.id = raw.get("id")
        self.type = raw.get("type")
        self.prompt = raw.get("prompt", "")
        self.hint = raw.get("hint", "")
        self.why = raw.get("why", "")
        self.required = bool(raw.get("required", False))
        self.element_type = raw.get("element_type")
        self.depends_on = raw.get("depends_on")
        self.options = raw.get("options") or []
        self.default = raw.get("default")
        self.placeholder = raw.get("placeholder", "")
        self.maps_to = raw.get("maps_to") or {}
        self.fields = raw.get("fields") or list(ITEM_FIELDS)
        self.field_labels = raw.get("field_labels") or {}
        self.add_label = raw.get("add_label", "Add an item")
        self.ordered = bool(raw.get("ordered", False))
        # relationship_grid only
        self.source_types = raw.get("source_types") or []
        self.target_types = raw.get("target_types") or []
        self.source_layers = raw.get("source_layers") or []
        self.target_layers = raw.get("target_layers") or []
        self.default_relationship = raw.get("default_relationship")
        # Matrix prompts read "which X connects to which Y"; the per-element
        # screen needs the same question asked of one subject at a time.
        self.subject_prompt = raw.get("subject_prompt", "")
        self.access_modes = bool(raw.get("access_modes", False))

    @property
    def is_optional(self):
        return not self.required

    def normalised_options(self):
        """Options as [{value, label}] whatever shape the bank used."""
        out = []
        for option in self.options:
            if isinstance(option, dict):
                out.append({"value": option["value"], "label": option.get("label", option["value"])})
            else:
                out.append({"value": option, "label": option})
        return out

    def as_dict(self, messages=None):
        payload = {
            "id": self.id,
            "type": self.type,
            "step_id": self.step_id,
            "prompt": self.prompt,
            "hint": self.hint,
            "why": self.why,
            "required": self.required,
            "element_type": self.element_type,
            "depends_on": self.depends_on,
            "options": self.normalised_options(),
            "default": self.default,
            "placeholder": self.placeholder,
            "maps_to": self.maps_to,
            "fields": list(self.fields),
            "field_labels": dict(self.field_labels),
            "add_label": self.add_label,
            "ordered": self.ordered,
        }
        if self.type == "relationship_grid":
            payload.update(
                {
                    "source_types": list(self.source_types),
                    "target_types": list(self.target_types),
                    "source_layers": list(self.source_layers),
                    "target_layers": list(self.target_layers),
                    "default_relationship": self.default_relationship,
                    "access_modes": self.access_modes,
                    "subject_prompt": self.subject_prompt,
                }
            )
        if self.element_type:
            payload["element_type_label"] = (
                messages.t("element.%s.label" % self.element_type)
                if messages is not None
                else et.get(self.element_type).label
            )
            payload["element_layer"] = et.get(self.element_type).layer
        return payload

    def resolved_source_types(self):
        return _resolve_types(self.source_types, self.source_layers)

    def resolved_target_types(self):
        return _resolve_types(self.target_types, self.target_layers)


def _resolve_types(explicit, layers):
    if explicit:
        return list(explicit)
    out = []
    for layer in layers:
        out.extend(et.types_in_layer(layer))
    return out


class Step(object):
    def __init__(self, raw):
        self.raw = raw
        self.id = raw.get("id")
        self.index = raw.get("index")
        self.title = raw.get("title", "")
        self.layer = raw.get("layer")
        self.blurb = raw.get("blurb", "")
        self.questions = [Question(q, self.id) for q in raw.get("questions") or []]

    def as_dict(self):
        return {
            "id": self.id,
            "index": self.index,
            "title": self.title,
            "layer": self.layer,
            "layer_label": et.LAYER_LABELS.get(self.layer) if self.layer else None,
            "blurb": self.blurb,
            "questions": [q.as_dict() for q in self.questions],
        }


class Questionnaire(object):
    def __init__(self, raw):
        self.raw = raw
        self.schema_version = raw.get("schema_version")
        self.steps = [Step(s) for s in raw.get("steps") or []]
        self.by_id = {}
        for step in self.steps:
            for question in step.questions:
                self.by_id[question.id] = question
        self.validate()

    # -- lookups -----------------------------------------------------------

    def question(self, question_id):
        try:
            return self.by_id[question_id]
        except KeyError:
            raise QuestionnaireError("No question with id %r" % (question_id,))

    def has_question(self, question_id):
        return question_id in self.by_id

    def step(self, step_id):
        for step in self.steps:
            if step.id == step_id:
                return step
        raise QuestionnaireError("No step with id %r" % (step_id,))

    def all_questions(self):
        return list(self.by_id.values())

    def item_list_questions(self):
        return [q for q in self.all_questions() if q.type == "item_list" and q.element_type]

    def relationship_grids(self):
        return [q for q in self.all_questions() if q.type == "relationship_grid"]

    def steps_for_layer(self, layer):
        return [s for s in self.steps if s.layer == layer]

    def as_dict(self):
        return {
            "schema_version": self.schema_version,
            "steps": [s.as_dict() for s in self.steps],
        }

    # -- validation --------------------------------------------------------

    def validate(self):
        problems = []
        if self.schema_version != BANK_SCHEMA_VERSION:
            problems.append(
                "question bank schema_version is %r, this build reads %r"
                % (self.schema_version, BANK_SCHEMA_VERSION)
            )
        if not self.steps:
            problems.append("the question bank has no steps")

        seen_step_ids = set()
        seen_indexes = set()
        seen_question_ids = set()

        for step in self.steps:
            where = "step %r" % (step.id,)
            if not step.id:
                problems.append("a step has no id")
                continue
            if step.id in seen_step_ids:
                problems.append("%s: duplicate step id" % where)
            seen_step_ids.add(step.id)
            if not isinstance(step.index, int):
                problems.append("%s: index must be an integer" % where)
            elif step.index in seen_indexes:
                problems.append("%s: duplicate step index %s" % (where, step.index))
            else:
                seen_indexes.add(step.index)
            if not step.title:
                problems.append("%s: no title" % where)
            if step.layer is not None and step.layer not in et.LAYERS:
                problems.append(
                    "%s: layer %r is not one of %s" % (where, step.layer, ", ".join(et.LAYERS))
                )

            for question in step.questions:
                problems.extend(self._validate_question(question, seen_question_ids))

        for step_id in (INTAKE_STEP_ID, RELATIONSHIP_STEP_ID, REVIEW_STEP_ID):
            if step_id not in seen_step_ids:
                problems.append("the question bank is missing the %r step" % step_id)

        # depends_on has to point at a real question, checked after all ids are known.
        for question in self.all_questions():
            if question.depends_on and question.depends_on not in seen_question_ids:
                problems.append(
                    "question %r depends_on %r which does not exist"
                    % (question.id, question.depends_on)
                )
            if question.depends_on == question.id:
                problems.append("question %r depends on itself" % (question.id,))

        if problems:
            raise QuestionnaireError(
                "the question bank is not usable:\n  - " + "\n  - ".join(problems)
            )

    def _validate_question(self, question, seen_question_ids):
        problems = []
        where = "question %r" % (question.id,)
        if not question.id:
            return ["a question in step %r has no id" % question.step_id]
        if question.id in seen_question_ids:
            problems.append("%s: duplicate question id" % where)
        seen_question_ids.add(question.id)

        if question.type not in QUESTION_TYPES:
            problems.append(
                "%s: type %r is not one of %s"
                % (where, question.type, ", ".join(QUESTION_TYPES))
            )
            return problems
        if not question.prompt:
            problems.append("%s: no prompt" % where)
        if not question.why:
            problems.append("%s: no 'why' string" % where)

        if question.type in ("single_select", "multi_select"):
            if not question.options:
                problems.append("%s: a select question needs options" % where)
            for option in question.normalised_options():
                if not option.get("value"):
                    problems.append("%s: an option has no value" % where)

        if question.type == "item_list":
            has_target = bool(question.element_type) or bool(question.maps_to.get("collection"))
            if not has_target:
                problems.append(
                    "%s: an item_list needs either an element_type or a maps_to.collection"
                    % where
                )
            if question.element_type and not et.exists(question.element_type):
                problems.append(
                    "%s: element_type %r is not in the ArchiMate catalogue"
                    % (where, question.element_type)
                )
            collection = question.maps_to.get("collection")
            if collection and collection not in COLLECTIONS:
                problems.append(
                    "%s: maps_to.collection %r is not one of %s"
                    % (where, collection, ", ".join(COLLECTIONS))
                )
            for field_name in question.fields:
                if field_name not in ITEM_FIELDS:
                    problems.append(
                        "%s: field %r is not one of %s"
                        % (where, field_name, ", ".join(ITEM_FIELDS))
                    )
            if "name" not in question.fields:
                problems.append("%s: an item_list must collect a name" % where)

        if question.type in ("text", "textarea", "single_select", "multi_select"):
            field = question.maps_to.get("field")
            if field and field not in PROJECT_FIELDS:
                problems.append(
                    "%s: maps_to.field %r is not one of %s"
                    % (where, field, ", ".join(PROJECT_FIELDS))
                )

        if question.type == "relationship_grid":
            if question.step_id != RELATIONSHIP_STEP_ID:
                problems.append(
                    "%s: relationship grids belong in the %r step"
                    % (where, RELATIONSHIP_STEP_ID)
                )
            if not (question.source_types or question.source_layers):
                problems.append("%s: needs source_types or source_layers" % where)
            if not (question.target_types or question.target_layers):
                problems.append("%s: needs target_types or target_layers" % where)
            for type_key in list(question.source_types) + list(question.target_types):
                if not et.exists(type_key):
                    problems.append(
                        "%s: %r is not in the ArchiMate catalogue" % (where, type_key)
                    )
            for layer in list(question.source_layers) + list(question.target_layers):
                if layer not in et.LAYERS:
                    problems.append("%s: layer %r is unknown" % (where, layer))
            if not question.default_relationship:
                problems.append("%s: needs a default_relationship" % where)
            if not question.subject_prompt:
                problems.append("%s: needs a subject_prompt" % where)

        return problems


_CACHE = {}


def load(locale=None, path=None):
    """Load and validate one locale's bank. Cached per path; read once."""
    path = path or bank_path(locale or "en")
    if path in _CACHE:
        return _CACHE[path]
    if not os.path.exists(path):
        raise QuestionnaireError("question bank not found at %s" % path)
    with open(path, "r", encoding="utf-8") as handle:
        try:
            raw = json.load(handle)
        except ValueError as exc:
            raise QuestionnaireError("%s is not valid JSON: %s" % (path, exc))
    questionnaire = Questionnaire(raw)
    _CACHE[path] = questionnaire
    return questionnaire


def clear_cache():
    _CACHE.clear()
