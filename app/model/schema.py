"""The session document: dataclasses, serialisation and identifier minting."""

import uuid
from dataclasses import dataclass, field
from typing import Any, Dict, List, Optional

from ..config import SCHEMA_VERSION
from . import element_types as et
from . import relationships as rel


class SchemaVersionError(RuntimeError):
    """Raised when a stored session was written by an incompatible version."""


def _new_suffix():
    return uuid.uuid4().hex[:8]


def mint_id(prefix, taken):
    """Mint an id like "el-1a2b3c4d" that is not already in `taken`.

    SPEC.md section 7 asks for an 8-hex-character suffix. Eight hex characters
    is 32 bits, so collisions are unlikely but not impossible within a long
    session; retrying until the id is free costs nothing and removes the risk.
    """
    for _ in range(1000):
        candidate = "%s-%s" % (prefix, _new_suffix())
        if candidate not in taken:
            return candidate
    raise RuntimeError("could not mint a free %s id after 1000 attempts" % prefix)


def new_session_id():
    return uuid.uuid4().hex


@dataclass
class Element:
    id: str
    type: str
    layer: str
    name: str
    description: str = ""
    status: str = "as-is"
    owner: str = ""
    criticality: str = "unknown"
    cost_build: str = ""
    cost_run: str = ""
    source: str = ""
    confidence: str = "stated"

    @staticmethod
    def create(type_key, name, taken_ids, **kwargs):
        element_type = et.get(type_key)
        return Element(
            id=mint_id("el", taken_ids),
            type=type_key,
            layer=element_type.layer,
            name=name,
            **kwargs
        )

    def as_dict(self):
        return {
            "id": self.id,
            "type": self.type,
            "layer": self.layer,
            "name": self.name,
            "description": self.description,
            "status": self.status,
            "owner": self.owner,
            "criticality": self.criticality,
            "cost_build": self.cost_build,
            "cost_run": self.cost_run,
            "source": self.source,
            "confidence": self.confidence,
        }

    @staticmethod
    def from_dict(data):
        return Element(
            id=data["id"],
            type=data["type"],
            layer=data.get("layer") or et.layer_of(data["type"]),
            name=data.get("name", ""),
            description=data.get("description", ""),
            status=data.get("status", "as-is"),
            owner=data.get("owner", ""),
            criticality=data.get("criticality", "unknown"),
            cost_build=data.get("cost_build", ""),
            cost_run=data.get("cost_run", ""),
            source=data.get("source", ""),
            confidence=data.get("confidence", "stated"),
        )


@dataclass
class Relationship:
    id: str
    type: str
    source: str
    target: str
    label: str = ""
    derived_from: str = "question"
    legality: str = rel.LEGALITY_EXACT

    @staticmethod
    def create(type_key, source, target, taken_ids, **kwargs):
        return Relationship(
            id=mint_id("rel", taken_ids),
            type=type_key,
            source=source,
            target=target,
            **kwargs
        )

    def as_dict(self):
        return {
            "id": self.id,
            "type": self.type,
            "source": self.source,
            "target": self.target,
            "label": self.label,
            "derived_from": self.derived_from,
            "legality": self.legality,
        }

    @staticmethod
    def from_dict(data):
        return Relationship(
            id=data["id"],
            type=data["type"],
            source=data["source"],
            target=data["target"],
            label=data.get("label", ""),
            derived_from=data.get("derived_from", "question"),
            legality=data.get("legality", rel.LEGALITY_EXACT),
        )


@dataclass
class Assumption:
    text: str
    owner: str = ""
    verify_by: str = ""

    def as_dict(self):
        return {"text": self.text, "owner": self.owner, "verify_by": self.verify_by}

    @staticmethod
    def from_dict(data):
        return Assumption(
            text=data.get("text", ""),
            owner=data.get("owner", ""),
            verify_by=data.get("verify_by", ""),
        )


@dataclass
class Answer:
    """One stored answer. `value` is the raw payload the question type defines."""

    question_id: str
    value: Any

    def as_dict(self):
        return {"question_id": self.question_id, "value": self.value}


@dataclass
class ProjectMeta:
    name: str = ""
    purpose: str = ""
    decision: str = ""
    audience: List[str] = field(default_factory=list)
    scope_in: str = ""
    scope_out: str = ""
    horizon: str = ""
    created: str = ""
    updated: str = ""

    def as_dict(self):
        return {
            "name": self.name,
            "purpose": self.purpose,
            "decision": self.decision,
            "audience": list(self.audience),
            "scope_in": self.scope_in,
            "scope_out": self.scope_out,
            "horizon": self.horizon,
            "created": self.created,
            "updated": self.updated,
        }

    @staticmethod
    def from_dict(data):
        data = data or {}
        audience = data.get("audience") or []
        if isinstance(audience, str):
            audience = [audience]
        return ProjectMeta(
            name=data.get("name", ""),
            purpose=data.get("purpose", ""),
            decision=data.get("decision", ""),
            audience=list(audience),
            scope_in=data.get("scope_in", ""),
            scope_out=data.get("scope_out", ""),
            horizon=data.get("horizon", ""),
            created=data.get("created", ""),
            updated=data.get("updated", ""),
        )


@dataclass
class ProjectModel:
    session_id: str
    schema_version: str = SCHEMA_VERSION
    project: ProjectMeta = field(default_factory=ProjectMeta)
    layers_in_scope: List[str] = field(default_factory=lambda: list(et.LAYERS))
    answers: Dict[str, Any] = field(default_factory=dict)
    elements: List[Element] = field(default_factory=list)
    relationships: List[Relationship] = field(default_factory=list)
    assumptions: List[Assumption] = field(default_factory=list)
    generated: Dict[str, Any] = field(
        default_factory=lambda: {"viewpoints": [], "skipped": []}
    )

    # -- identity helpers --------------------------------------------------

    def taken_ids(self):
        taken = set(e.id for e in self.elements)
        taken.update(r.id for r in self.relationships)
        return taken

    def element_by_id(self, element_id):
        for element in self.elements:
            if element.id == element_id:
                return element
        return None

    def elements_of_type(self, *type_keys):
        wanted = set(type_keys)
        return [e for e in self.elements if e.type in wanted]

    def elements_in_layer(self, layer):
        return [e for e in self.elements if e.layer == layer]

    def elements_from_answer(self, question_id):
        marker = "answer:%s" % question_id
        return [e for e in self.elements if e.source == marker]

    def layers_present(self):
        return [layer for layer in et.LAYERS if self.elements_in_layer(layer)]

    def relationship_exists(self, source, target, type_key):
        for relationship in self.relationships:
            if (
                relationship.source == source
                and relationship.target == target
                and relationship.type == type_key
            ):
                return True
        return False

    def prune_dangling_relationships(self):
        """Drop relationships whose endpoints no longer exist. Returns the count."""
        live = set(e.id for e in self.elements)
        before = len(self.relationships)
        self.relationships = [
            r for r in self.relationships if r.source in live and r.target in live
        ]
        return before - len(self.relationships)

    # -- serialisation -----------------------------------------------------

    def as_dict(self):
        return {
            "schema_version": self.schema_version,
            "session_id": self.session_id,
            "project": self.project.as_dict(),
            "layers_in_scope": list(self.layers_in_scope),
            "answers": dict(self.answers),
            "elements": [e.as_dict() for e in self.elements],
            "relationships": [r.as_dict() for r in self.relationships],
            "assumptions": [a.as_dict() for a in self.assumptions],
            "generated": {
                "viewpoints": list(self.generated.get("viewpoints", [])),
                "skipped": list(self.generated.get("skipped", [])),
            },
        }

    @staticmethod
    def from_dict(data):
        if not isinstance(data, dict):
            raise SchemaVersionError("session document is not a JSON object")
        stored = data.get("schema_version")
        if stored != SCHEMA_VERSION:
            raise SchemaVersionError(
                "This session was written with schema_version %r but this build "
                "reads %r. Refusing to guess. Export the session elsewhere or "
                "start a new one." % (stored, SCHEMA_VERSION)
            )
        model = ProjectModel(session_id=data["session_id"])
        model.schema_version = stored
        model.project = ProjectMeta.from_dict(data.get("project"))
        layers = data.get("layers_in_scope") or list(et.LAYERS)
        model.layers_in_scope = [layer for layer in layers if layer in et.LAYERS]
        model.answers = dict(data.get("answers") or {})
        model.elements = [Element.from_dict(d) for d in data.get("elements") or []]
        model.relationships = [
            Relationship.from_dict(d) for d in data.get("relationships") or []
        ]
        model.assumptions = [Assumption.from_dict(d) for d in data.get("assumptions") or []]
        generated = data.get("generated") or {}
        model.generated = {
            "viewpoints": list(generated.get("viewpoints") or []),
            "skipped": list(generated.get("skipped") or []),
        }
        return model

    @staticmethod
    def create(session_id, created_iso):
        model = ProjectModel(session_id=session_id)
        model.project.created = created_iso
        model.project.updated = created_iso
        return model
