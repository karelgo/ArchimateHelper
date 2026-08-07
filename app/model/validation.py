"""Model-level validation. Runs before export and before a session is saved."""

from typing import List

from . import element_types as et
from . import relationships as rel


class ModelProblem(object):
    def __init__(self, severity, message, where=""):
        self.severity = severity  # "error" or "warning"
        self.message = message
        self.where = where

    def as_dict(self):
        return {"severity": self.severity, "message": self.message, "where": self.where}

    def __repr__(self):
        return "<%s %s %s>" % (self.severity, self.where, self.message)


def _error(message, where=""):
    return ModelProblem("error", message, where)


def _warning(message, where=""):
    return ModelProblem("warning", message, where)


def validate_model(model, config):
    """Return a list of ModelProblem. An empty list means the model is clean."""
    problems = []  # type: List[ModelProblem]

    seen_ids = set()
    for element in model.elements:
        where = "element %s" % element.id
        if element.id in seen_ids:
            problems.append(_error("duplicate element id", where))
        seen_ids.add(element.id)
        if not et.exists(element.type):
            problems.append(_error("unknown element type %r" % element.type, where))
            continue
        expected_layer = et.layer_of(element.type)
        if element.layer != expected_layer:
            problems.append(
                _error(
                    "layer %r does not match type %s (expected %r)"
                    % (element.layer, element.type, expected_layer),
                    where,
                )
            )
        if not element.name.strip():
            problems.append(_error("element has no name", where))
        if element.status not in et.STATUSES:
            problems.append(
                _error(
                    "status %r is not one of %s" % (element.status, ", ".join(et.STATUSES)),
                    where,
                )
            )
        if element.criticality not in et.CRITICALITIES:
            problems.append(
                _warning("criticality %r is not recognised" % element.criticality, where)
            )
        if element.confidence not in et.CONFIDENCES:
            problems.append(
                _warning("confidence %r is not recognised" % element.confidence, where)
            )

    for layer in et.LAYERS:
        count = len(model.elements_in_layer(layer))
        if count > config.max_elements_per_layer:
            problems.append(
                _error(
                    "%d elements in the %s layer exceeds max_elements_per_layer (%d)"
                    % (count, et.LAYER_LABELS[layer], config.max_elements_per_layer),
                    "layer %s" % layer,
                )
            )

    by_id = dict((e.id, e) for e in model.elements)
    for relationship in model.relationships:
        where = "relationship %s" % relationship.id
        if relationship.id in seen_ids:
            problems.append(_error("duplicate id", where))
        seen_ids.add(relationship.id)
        source = by_id.get(relationship.source)
        target = by_id.get(relationship.target)
        if source is None:
            problems.append(
                _error("source %s does not exist" % relationship.source, where)
            )
        if target is None:
            problems.append(
                _error("target %s does not exist" % relationship.target, where)
            )
        if source is None or target is None:
            continue
        if relationship.type not in rel.RELATIONSHIP_STRENGTH:
            problems.append(
                _error("unknown relationship type %r" % relationship.type, where)
            )
            continue
        legal = rel.allowed_relationships(source.type, target.type)
        if relationship.type not in legal:
            problems.append(
                _error(
                    "%s is not legal from %s to %s; legal here: %s"
                    % (relationship.type, source.type, target.type, ", ".join(legal)),
                    where,
                )
            )
        exact = rel.is_exact_pair(source.type, target.type)
        if not exact and relationship.legality != rel.LEGALITY_FALLBACK:
            problems.append(
                _error(
                    "(%s, %s) has no legality rule so this must be marked %r"
                    % (source.type, target.type, rel.LEGALITY_FALLBACK),
                    where,
                )
            )

    for layer in model.layers_in_scope:
        if layer not in et.LAYERS:
            problems.append(_error("unknown layer in scope: %r" % layer, "layers_in_scope"))

    return problems


def errors_only(problems):
    return [p for p in problems if p.severity == "error"]


def describe(problems):
    return "; ".join(
        "%s: %s" % (p.where, p.message) if p.where else p.message for p in problems
    )
