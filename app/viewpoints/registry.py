"""Viewpoint definitions.

Adding a viewpoint means adding a record here and nothing else.

SPEC.md section 10 shows `required` as a flat {type: count} mapping. Several of
the viewpoints it then asks for cannot be expressed that way - "one driver or
goal", "layers_present", "one relationship between two
application components". So `required` is a list of clauses instead. A clause is
satisfied independently of the others; a viewpoint is generated when every
clause is satisfied. See docs/decisions.md.
"""

from ..model import element_types as et

MOTIVATION_TYPES = et.types_in_layer("motivation")
CORE_LAYERS = ("strategy", "business", "application", "technology")


# A clause names the thing it is missing with a `noun` key. The selector looks
# up noun.<key>.one / noun.<key>.many in the message catalogue and builds a
# grammatical sentence around it, in whichever language is running.


def elements_clause(count, noun, types=None, layers=None):
    return {
        "kind": "elements",
        "types": list(types or []),
        "layers": list(layers or []),
        "count": count,
        "noun": noun,
    }


def layers_clause(count, noun):
    return {"kind": "layers", "count": count, "noun": noun}


def relationships_clause(count, noun, source_types=None, target_types=None, types=None):
    return {
        "kind": "relationships",
        "source_types": list(source_types or []),
        "target_types": list(target_types or []),
        "types": list(types or []),
        "count": count,
        "noun": noun,
    }


VIEWPOINTS = [
    {
        "id": "stakeholder",
        "required": [
            elements_clause(1, "stakeholder", types=["Stakeholder"]),
            elements_clause(1, "driver_or_goal", types=["Driver", "Goal"]),
        ],
        "optional": ["Assessment", "Outcome"],
        "include_types": ["Stakeholder", "Driver", "Assessment", "Goal", "Outcome"],
        "relationships": ["association", "influence", "realization", "aggregation"],
        "layout": "banded",
    },
    {
        "id": "goal_realization",
        "required": [
            elements_clause(1, "goal", types=["Goal"]),
            elements_clause(
                1, "principle_requirement_or_outcome",
                types=["Principle", "Requirement", "Outcome"],
            ),
        ],
        "optional": ["Driver", "Constraint"],
        "include_types": [
            "Driver", "Goal", "Outcome", "Principle", "Requirement", "Constraint",
        ],
        "relationships": ["realization", "influence", "aggregation", "specialization", "association"],
        "layout": "banded",
    },
    {
        "id": "requirements_realization",
        "required": [
            elements_clause(1, "requirement", types=["Requirement"]),
            elements_clause(
                1, "core_element",
                layers=list(CORE_LAYERS),
            ),
        ],
        "optional": ["Constraint", "Principle", "Goal"],
        "include_types": ["Requirement", "Constraint", "Principle", "Goal"],
        "include_layers": list(CORE_LAYERS),
        "relationships": ["realization", "influence", "association"],
        "layout": "banded",
        # Without a focus, this page would drag in every business, application and
        # technology element whether or not it satisfies anything.
        "focus_types": ["Requirement", "Constraint", "Principle", "Goal"],
    },
    {
        "id": "motivation",
        "required": [
            elements_clause(3, "motivation_element", layers=["motivation"]),
        ],
        "optional": [],
        "include_layers": ["motivation"],
        "relationships": [
            "realization", "influence", "aggregation", "composition", "specialization", "association",
        ],
        "layout": "banded",
    },
    {
        "id": "capability_map",
        "required": [elements_clause(2, "capability", types=["Capability"])],
        "optional": [
            "Resource", "ValueStream", "CourseOfAction", "ApplicationComponent",
            "BusinessProcess", "BusinessService", "BusinessFunction",
        ],
        "include_types": [
            "Capability", "Resource", "ValueStream", "CourseOfAction",
            "ApplicationComponent", "BusinessProcess", "BusinessService", "BusinessFunction",
        ],
        # Strategy elements always show; a system or process only shows when it is
        # actually attached to one, so the page stays free of technology detail.
        "focus_types": ["Capability", "Resource", "ValueStream", "CourseOfAction"],
        "relationships": [
            "composition", "aggregation", "realization", "serving", "assignment", "association",
        ],
        "layout": "banded",
    },
    {
        "id": "value_stream",
        "required": [elements_clause(2, "value_stream_stage", types=["ValueStream"])],
        "optional": ["Capability", "Resource", "BusinessActor", "BusinessRole"],
        "include_types": [
            "ValueStream", "Capability", "Resource", "BusinessActor", "BusinessRole",
        ],
        "relationships": [
            "triggering", "flow", "serving", "realization", "assignment", "association",
        ],
        "layout": "chain",
        "chain_types": ["ValueStream"],
    },
    {
        "id": "business_process_cooperation",
        "required": [elements_clause(2, "business_process", types=["BusinessProcess"])],
        "optional": [
            "BusinessFunction", "BusinessEvent", "BusinessActor", "BusinessRole",
            "BusinessService", "BusinessObject", "ApplicationService",
        ],
        "include_types": [
            "BusinessProcess", "BusinessFunction", "BusinessEvent", "BusinessActor",
            "BusinessRole", "BusinessService", "BusinessObject", "ApplicationService",
        ],
        "relationships": [
            "triggering", "flow", "assignment", "serving", "access", "realization", "association",
        ],
        "layout": "chain",
        "chain_types": ["BusinessProcess", "BusinessFunction", "BusinessEvent"],
    },
    {
        "id": "product",
        "required": [
            elements_clause(1, "product", types=["Product"]),
            elements_clause(1, "business_service", types=["BusinessService"]),
        ],
        "optional": [
            "Contract", "BusinessInterface", "BusinessActor", "BusinessRole",
            "BusinessProcess", "ApplicationService",
        ],
        "include_types": [
            "Product", "BusinessService", "Contract", "BusinessInterface",
            "BusinessActor", "BusinessRole", "BusinessProcess", "ApplicationService",
        ],
        "relationships": [
            "composition", "aggregation", "serving", "assignment", "realization", "access", "association",
        ],
        "layout": "banded",
    },
    {
        "id": "application_structure",
        "required": [
            elements_clause(2, "application_component", types=["ApplicationComponent"]),
        ],
        "optional": [
            "ApplicationCollaboration", "ApplicationInterface", "ApplicationService", "DataObject",
        ],
        "include_types": [
            "ApplicationComponent", "ApplicationCollaboration", "ApplicationInterface",
            "ApplicationService", "DataObject",
        ],
        "relationships": [
            "composition", "aggregation", "assignment", "realization", "access", "serving", "association",
        ],
        "layout": "banded",
    },
    {
        "id": "application_cooperation",
        "required": [
            elements_clause(2, "application_component", types=["ApplicationComponent"]),
            relationships_clause(
                1,
                "app_connection",
                source_types=["ApplicationComponent", "ApplicationService", "ApplicationInterface"],
                target_types=["ApplicationComponent"],
            ),
        ],
        "optional": ["ApplicationCollaboration", "ApplicationInterface", "ApplicationService", "DataObject"],
        "include_types": [
            "ApplicationComponent", "ApplicationCollaboration", "ApplicationInterface",
            "ApplicationService", "DataObject",
        ],
        "relationships": [
            "serving", "flow", "triggering", "access", "composition", "aggregation",
            "assignment", "realization", "association",
        ],
        "layout": "banded",
    },
    {
        "id": "application_usage",
        "required": [
            elements_clause(1, "application_component", types=["ApplicationComponent"]),
            elements_clause(1, "business_process", types=["BusinessProcess"]),
        ],
        "optional": [
            "ApplicationService", "ApplicationInterface", "DataObject", "BusinessActor",
            "BusinessRole", "BusinessFunction", "BusinessService", "BusinessObject",
        ],
        "include_types": [
            "ApplicationComponent", "ApplicationService", "ApplicationInterface", "DataObject",
            "BusinessProcess", "BusinessFunction", "BusinessActor", "BusinessRole",
            "BusinessService", "BusinessObject",
        ],
        "relationships": ["serving", "assignment", "access", "realization", "triggering", "association"],
        "layout": "banded",
    },
    {
        "id": "technology",
        "required": [elements_clause(2, "technology_element", layers=["technology"])],
        "optional": [],
        "include_layers": ["technology"],
        "relationships": [
            "composition", "aggregation", "assignment", "realization", "serving", "access", "association",
        ],
        "layout": "banded",
    },
    {
        "id": "deployment",
        "required": [
            elements_clause(1, "node", types=["Node"]),
            elements_clause(1, "application_component", types=["ApplicationComponent"]),
        ],
        "optional": ["Device", "SystemSoftware", "Artifact", "TechnologyService", "CommunicationNetwork", "ApplicationService", "DataObject"],
        "include_types": [
            "Node", "Device", "SystemSoftware", "Artifact", "TechnologyService",
            "CommunicationNetwork", "ApplicationComponent", "ApplicationService", "DataObject",
        ],
        "relationships": [
            "assignment", "composition", "aggregation", "serving", "realization", "access", "association",
        ],
        "layout": "banded",
    },
    {
        "id": "information_structure",
        "required": [
            elements_clause(
                2, "data_or_business_object", types=["DataObject", "BusinessObject"]
            ),
        ],
        "optional": ["Artifact", "Contract", "Representation", "Product", "Meaning"],
        "include_types": [
            "BusinessObject", "DataObject", "Artifact", "Contract", "Representation",
            "Product", "Meaning",
        ],
        "relationships": [
            "realization", "composition", "aggregation", "specialization", "access", "association",
        ],
        "layout": "banded",
    },
    {
        "id": "layered",
        "required": [layers_clause(3, "layers_present")],
        "optional": [],
        "relationships": [
            "composition", "aggregation", "assignment", "realization", "serving", "access",
            "influence", "triggering", "flow", "specialization", "association",
        ],
        "layout": "banded",
    },
    {
        "id": "implementation_and_migration",
        "required": [
            elements_clause(1, "work_package_or_plateau", types=["WorkPackage", "Plateau"]),
        ],
        "optional": ["Deliverable", "ImplementationEvent", "Gap"],
        "include_layers": ["implementation"],
        "relationships": [
            "realization", "triggering", "flow", "assignment", "composition", "aggregation", "association",
        ],
        "layout": "banded",
    },
    {
        "id": "migration",
        "required": [elements_clause(2, "plateau", types=["Plateau"])],
        "optional": ["Gap"],
        "include_types": ["Plateau", "Gap"],
        "relationships": ["triggering", "composition", "aggregation", "association"],
        "layout": "chain",
        "chain_types": ["Plateau"],
    },
]

BY_ID = dict((viewpoint["id"], viewpoint) for viewpoint in VIEWPOINTS)


def get(viewpoint_id):
    try:
        return BY_ID[viewpoint_id]
    except KeyError:
        raise KeyError(
            "Unknown viewpoint %r. Known viewpoints: %s"
            % (viewpoint_id, ", ".join(sorted(BY_ID)))
        )


def all_viewpoints():
    return list(VIEWPOINTS)


def validate_registry():
    """Sanity-check the registry at import time; returns a list of problems."""
    problems = []
    seen = set()
    for viewpoint in VIEWPOINTS:
        where = "viewpoint %r" % viewpoint.get("id")
        if viewpoint["id"] in seen:
            problems.append("%s: duplicate id" % where)
        seen.add(viewpoint["id"])
        if not viewpoint.get("layout"):
            problems.append("%s: missing layout" % where)
        if viewpoint["layout"] not in ("banded", "chain"):
            problems.append("%s: unknown layout %r" % (where, viewpoint["layout"]))
        if not viewpoint.get("required"):
            problems.append("%s: no required clauses" % where)
        for type_key in viewpoint.get("include_types", []) + viewpoint.get("optional", []):
            if not et.exists(type_key):
                problems.append("%s: unknown element type %r" % (where, type_key))
        for layer in viewpoint.get("include_layers", []):
            if layer not in et.LAYERS:
                problems.append("%s: unknown layer %r" % (where, layer))
        for clause in viewpoint["required"]:
            if not clause.get("noun"):
                problems.append("%s: a clause has no noun key" % where)
            for type_key in clause.get("types", []) + clause.get("source_types", []) + clause.get("target_types", []):
                if not et.exists(type_key):
                    problems.append("%s: clause names unknown type %r" % (where, type_key))
            for layer in clause.get("layers", []):
                if layer not in et.LAYERS:
                    problems.append("%s: clause names unknown layer %r" % (where, layer))
    return problems


_REGISTRY_PROBLEMS = validate_registry()
if _REGISTRY_PROBLEMS:
    raise RuntimeError("viewpoint registry is broken: " + "; ".join(_REGISTRY_PROBLEMS))


def localized(viewpoint, messages):
    """The viewpoint record with its human text filled in for one locale."""
    merged = dict(viewpoint)
    merged["name"] = messages.t("viewpoint.%s.name" % viewpoint["id"])
    merged["purpose"] = messages.t("viewpoint.%s.purpose" % viewpoint["id"])
    merged["prose"] = messages.t("viewpoint.%s.prose" % viewpoint["id"])
    merged["stakeholders"] = messages.list("viewpoint.%s.stakeholders" % viewpoint["id"])
    return merged
