"""Viewpoint definitions.

Adding a viewpoint means adding a record here and nothing else.

SPEC.md section 10 shows `required` as a flat {type: count} mapping. Several of
the viewpoints it then asks for cannot be expressed that way - "one driver or
goal", "elements in at least three layers", "one relationship between two
application components". So `required` is a list of clauses instead. A clause is
satisfied independently of the others; a viewpoint is generated when every
clause is satisfied. See docs/decisions.md.
"""

from ..model import element_types as et

MOTIVATION_TYPES = et.types_in_layer("motivation")
CORE_LAYERS = ("strategy", "business", "application", "technology")


# Clause labels are bare singular noun phrases with no article, so the selector
# can build a grammatical sentence around them in either number. `plural` is
# only needed where adding "s" would be wrong.


def elements_clause(count, label, types=None, layers=None, plural=None):
    return {
        "kind": "elements",
        "types": list(types or []),
        "layers": list(layers or []),
        "count": count,
        "label": label,
        "plural": plural or (label + "s"),
    }


def layers_clause(count, label):
    return {"kind": "layers", "count": count, "label": label, "plural": label}


def relationships_clause(count, label, source_types=None, target_types=None, types=None, plural=None):
    return {
        "kind": "relationships",
        "source_types": list(source_types or []),
        "target_types": list(target_types or []),
        "types": list(types or []),
        "count": count,
        "label": label,
        "plural": plural or (label + "s"),
    }


VIEWPOINTS = [
    {
        "id": "stakeholder",
        "name": "Stakeholder",
        "purpose": "Shows who cares about this project and what is pushing them.",
        "stakeholders": ["executive sponsor", "business owner", "enterprise architect"],
        "prose": (
            "Every person or group with a stake in the outcome, and the pressures and "
            "goals each of them is attached to. Read it to check that nobody important "
            "is missing and that every stated driver has somebody behind it."
        ),
        "required": [
            elements_clause(1, "stakeholder", types=["Stakeholder"]),
            elements_clause(1, "driver or goal", types=["Driver", "Goal"]),
        ],
        "optional": ["Assessment", "Outcome"],
        "include_types": ["Stakeholder", "Driver", "Assessment", "Goal", "Outcome"],
        "relationships": ["association", "influence", "realization", "aggregation"],
        "layout": "banded",
    },
    {
        "id": "goal_realization",
        "name": "Goal Realization",
        "purpose": "Shows how goals are broken down into things you can actually check.",
        "stakeholders": ["business owner", "enterprise architect", "product owner"],
        "prose": (
            "The chain from a goal down to the outcomes, principles and requirements "
            "that make it real. A goal with nothing under it is a goal nobody has "
            "worked out how to reach."
        ),
        "required": [
            elements_clause(1, "goal", types=["Goal"]),
            elements_clause(
                1, "principle, requirement or outcome",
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
        "name": "Requirements Realization",
        "purpose": "Shows which part of the architecture satisfies each requirement.",
        "stakeholders": ["solution architect", "product owner", "delivery manager"],
        "prose": (
            "Each requirement next to the system, process or platform that satisfies it. "
            "This is the fastest way to find requirements that nothing in the design "
            "actually answers."
        ),
        "required": [
            elements_clause(1, "requirement", types=["Requirement"]),
            elements_clause(
                1, "business, application, technology or strategy element",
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
        "name": "Motivation",
        "purpose": "Shows the whole reasoning behind the project in one picture.",
        "stakeholders": ["enterprise architect", "executive sponsor"],
        "prose": (
            "Stakeholders, drivers, assessments, goals, outcomes, principles, "
            "requirements and constraints together. Use it when somebody asks why "
            "the project exists at all."
        ),
        "required": [
            elements_clause(3, "motivation element", layers=["motivation"]),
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
        "name": "Capability Map",
        "purpose": "Shows what the organisation must be able to do.",
        "stakeholders": ["executive sponsor", "enterprise architect"],
        "prose": (
            "The abilities the organisation needs, with the resources behind them and "
            "the systems and processes that make them work. Deliberately free of "
            "technology detail."
        ),
        "required": [elements_clause(2, "capability", types=["Capability"], plural="capabilities")],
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
        "name": "Value Stream",
        "purpose": "Shows the stages of delivering value, in order.",
        "stakeholders": ["business owner", "product owner"],
        "prose": (
            "The path from a customer's first contact to the value they receive, drawn "
            "left to right. Gaps between stages are usually where the handover problems "
            "live."
        ),
        "required": [elements_clause(2, "value stream stage", types=["ValueStream"])],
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
        "name": "Business Process Cooperation",
        "purpose": "Shows how business processes hand work to each other.",
        "stakeholders": ["business owner", "delivery manager", "solution architect"],
        "prose": (
            "The processes in the order they run, with the people who carry them out "
            "and the information they touch. Read it to find the handovers where work "
            "waits."
        ),
        "required": [elements_clause(2, "business process", types=["BusinessProcess"], plural="business processes")],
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
        "name": "Product",
        "purpose": "Shows what the organisation offers and what sits behind each offer.",
        "stakeholders": ["business owner", "product owner", "supplier"],
        "prose": (
            "Each product with the services it bundles and the processes and systems "
            "that deliver them. Useful when a commercial decision has architectural "
            "consequences."
        ),
        "required": [
            elements_clause(1, "product", types=["Product"]),
            elements_clause(1, "business service", types=["BusinessService"]),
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
        "name": "Application Structure",
        "purpose": "Shows what the applications are made of.",
        "stakeholders": ["application architect", "solution architect"],
        "prose": (
            "The application components with their interfaces, the services they offer "
            "and the data they own. It answers 'what is in there', not 'who uses it'."
        ),
        "required": [
            elements_clause(2, "application component", types=["ApplicationComponent"]),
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
        "name": "Application Cooperation",
        "purpose": "Shows which applications depend on which.",
        "stakeholders": ["application architect", "infrastructure engineer", "security officer"],
        "prose": (
            "The dependencies between applications, and what flows across them. This is "
            "the page that tells you what breaks when one system is switched off."
        ),
        "required": [
            elements_clause(2, "application component", types=["ApplicationComponent"]),
            relationships_clause(
                1,
                "connection between two application components",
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
        "name": "Application Usage",
        "purpose": "Shows how applications support business processes.",
        "stakeholders": ["business owner", "application architect", "product owner"],
        "prose": (
            "Each business process with the applications and application services that "
            "support it, and the data involved. The page a business reader is most "
            "likely to recognise themselves in."
        ),
        "required": [
            elements_clause(1, "application component", types=["ApplicationComponent"]),
            elements_clause(1, "business process", types=["BusinessProcess"]),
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
        "name": "Technology",
        "purpose": "Shows the platforms, software and networks underneath everything.",
        "stakeholders": ["infrastructure engineer", "security officer", "solution architect"],
        "prose": (
            "Nodes, system software, devices, networks and the technology services they "
            "provide. Where questions about support, capacity and network exposure land."
        ),
        "required": [elements_clause(2, "technology element", layers=["technology"])],
        "optional": [],
        "include_layers": ["technology"],
        "relationships": [
            "composition", "aggregation", "assignment", "realization", "serving", "access", "association",
        ],
        "layout": "banded",
    },
    {
        "id": "deployment",
        "name": "Deployment",
        "purpose": "Shows what runs where.",
        "stakeholders": ["infrastructure engineer", "application architect"],
        "prose": (
            "Each application component with the node that runs it and the artifacts "
            "that are actually deployed. The page you need before a migration, a "
            "capacity discussion or an incident review."
        ),
        "required": [
            elements_clause(1, "node", types=["Node"]),
            elements_clause(1, "an application component", types=["ApplicationComponent"]),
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
        "name": "Information Structure",
        "purpose": "Shows the information the organisation works with and how it is held.",
        "stakeholders": ["data protection officer", "application architect", "business owner"],
        "prose": (
            "Business objects with the data objects and artifacts that represent them. "
            "Read it to check that every piece of business information has somewhere to "
            "live, and that nothing is stored twice under different names."
        ),
        "required": [
            elements_clause(
                2, "data object or business object", types=["DataObject", "BusinessObject"],
                plural="data objects or business objects"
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
        "name": "Layered",
        "purpose": "Shows the whole model in one picture, layer by layer.",
        "stakeholders": ["enterprise architect", "executive sponsor", "solution architect"],
        "prose": (
            "Everything captured, stacked from motivation at the top down to technology "
            "and the implementation plan. The overview page; the other pages are where "
            "the detail lives."
        ),
        "required": [layers_clause(3, "elements in at least three layers")],
        "optional": [],
        "relationships": [
            "composition", "aggregation", "assignment", "realization", "serving", "access",
            "influence", "triggering", "flow", "specialization", "association",
        ],
        "layout": "banded",
    },
    {
        "id": "implementation_and_migration",
        "name": "Implementation and Migration",
        "purpose": "Shows the work, what it produces and where it lands.",
        "stakeholders": ["delivery manager", "executive sponsor", "product owner"],
        "prose": (
            "Work packages with their deliverables and the plateaus those deliverables "
            "reach. The page a steering group can use without an architecture briefing."
        ),
        "required": [
            elements_clause(1, "work package or plateau", types=["WorkPackage", "Plateau"]),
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
        "name": "Migration",
        "purpose": "Shows the stable states you pass through, in order.",
        "stakeholders": ["delivery manager", "enterprise architect"],
        "prose": (
            "Today, the intermediate states and the target, drawn left to right, with "
            "the gaps that each step closes. Use it to argue about sequencing without "
            "arguing about design."
        ),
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
        for key in ("name", "purpose", "prose", "layout"):
            if not viewpoint.get(key):
                problems.append("%s: missing %s" % (where, key))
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
