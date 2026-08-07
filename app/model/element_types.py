"""ArchiMate 3.2 element catalogue with draw.io shape metadata.

The `app_type` and `archi_type` values are not guesses. They were read out of
the draw.io ArchiMate 3.2 sidebar definition
(jgraph/drawio: src/main/webapp/js/diagramly/sidebar/Sidebar-ArchiMate3.js) and
cross-checked against the enum in shapes/mxArchiMate3.js. Two values differ from
the ones sketched in SPEC.md section 11 and the spec values would render wrongly:

  * archiType is "oct", not "octa". mxArchiMate3.js compares against 'oct' and
    silently falls back to a plain rectangle for anything else, so every
    motivation element would have lost its octagon.
  * appType for interfaces is "interface", not "iface".

Elements whose draw.io template carries no archiType at all (Device, Deliverable,
Plateau, Gap) keep archi_type = None and the writer omits the key, exactly as the
draw.io palette does.
"""

from typing import Optional

# Canonical layer keys. SPEC.md section 7 uses these slugs in layers_in_scope;
# section 9 uses longer display names for the same layers. The slug wins as the
# identity, the long name is display only. See docs/decisions.md.
LAYERS = ("motivation", "strategy", "business", "application", "technology", "implementation")

LAYER_LABELS = {
    "motivation": "Motivation",
    "strategy": "Strategy",
    "business": "Business",
    "application": "Application",
    "technology": "Technology and Physical",
    "implementation": "Implementation and Migration",
}

LAYER_COLOURS = {
    "motivation": {"fill": "#ccccff", "stroke": "#3333ff"},
    "strategy": {"fill": "#f5deaa", "stroke": "#b0873b"},
    "business": {"fill": "#ffffb5", "stroke": "#b3b300"},
    "application": {"fill": "#b5ffff", "stroke": "#008fcc"},
    "technology": {"fill": "#c9e7b7", "stroke": "#2d7600"},
    "implementation": {"fill": "#ffe0e0", "stroke": "#cc3333"},
}

# Element "kind" drives the relationship legality rules in relationships.py.
#   active     internal active structure (actors, components, nodes)
#   interface  external active structure
#   behaviour  internal behaviour (processes, functions, capabilities, work packages)
#   service    external behaviour
#   passive    passive structure (objects, artifacts, deliverables)
#   motivation motivation elements
#   plateau    implementation state elements (Plateau, Gap)
KINDS = ("active", "interface", "behaviour", "service", "passive", "motivation", "plateau")

STATUSES = ("as-is", "to-be", "new", "changed", "removed")
CRITICALITIES = ("high", "medium", "low", "unknown")
# "suggested" means a model proposed it and a person ticked it, but nobody has
# checked it yet. Added as an extra enum value rather than a new field so an
# older build still loads the session: validation reports an unknown confidence
# as a warning, not an error. The summary lists these separately, because a
# reviewer needs to know which names came from a model.
CONFIDENCES = ("stated", "assumed", "suggested")


class ElementType(object):
    """One row of the catalogue."""

    def __init__(self, key, layer, label, kind, app_type, archi_type, plain_name):
        self.key = key
        self.layer = layer
        self.label = label
        self.kind = kind
        self.app_type = app_type
        self.archi_type = archi_type  # Optional[str]
        self.plain_name = plain_name  # jargon-free wording used in the front end

    @property
    def fill(self):
        return LAYER_COLOURS[self.layer]["fill"]

    @property
    def stroke(self):
        return LAYER_COLOURS[self.layer]["stroke"]

    def as_dict(self):
        return {
            "key": self.key,
            "layer": self.layer,
            "label": self.label,
            "kind": self.kind,
            "app_type": self.app_type,
            "archi_type": self.archi_type,
            "plain_name": self.plain_name,
            "fill": self.fill,
            "stroke": self.stroke,
        }


def _t(key, layer, label, kind, app_type, archi_type, plain_name):
    return ElementType(key, layer, label, kind, app_type, archi_type, plain_name)


_CATALOGUE = [
    # -- motivation ---------------------------------------------------------
    _t("Stakeholder", "motivation", "Stakeholder", "motivation", "role", "oct", "person or group that cares"),
    _t("Driver", "motivation", "Driver", "motivation", "driver", "oct", "reason for change"),
    _t("Assessment", "motivation", "Assessment", "motivation", "assess", "oct", "finding about a driver"),
    _t("Goal", "motivation", "Goal", "motivation", "goal", "oct", "goal"),
    _t("Outcome", "motivation", "Outcome", "motivation", "outcome", "oct", "measurable result"),
    _t("Principle", "motivation", "Principle", "motivation", "principle", "oct", "design principle"),
    _t("Requirement", "motivation", "Requirement", "motivation", "requirement", "oct", "requirement"),
    _t("Constraint", "motivation", "Constraint", "motivation", "constraint", "oct", "constraint"),
    _t("Meaning", "motivation", "Meaning", "motivation", "meaning", "oct", "meaning"),
    _t("Value", "motivation", "Value", "motivation", "amValue", "oct", "value"),
    # -- strategy -----------------------------------------------------------
    _t("Resource", "strategy", "Resource", "active", "resource", "square", "asset the organisation owns"),
    _t("Capability", "strategy", "Capability", "behaviour", "capability", "rounded", "ability the organisation has"),
    _t("ValueStream", "strategy", "Value Stream", "behaviour", "valueStream", "rounded", "value stream stage"),
    _t("CourseOfAction", "strategy", "Course of Action", "behaviour", "course", "rounded", "chosen approach"),
    # -- business -----------------------------------------------------------
    _t("BusinessActor", "business", "Business Actor", "active", "actor", "square", "person, team or organisation"),
    _t("BusinessRole", "business", "Business Role", "active", "role", "square", "role someone plays"),
    _t("BusinessCollaboration", "business", "Business Collaboration", "active", "collab", "square", "group working together"),
    _t("BusinessInterface", "business", "Business Interface", "interface", "interface", "square", "business contact point"),
    _t("BusinessProcess", "business", "Business Process", "behaviour", "proc", "rounded", "business process"),
    _t("BusinessFunction", "business", "Business Function", "behaviour", "func", "rounded", "business function"),
    _t("BusinessInteraction", "business", "Business Interaction", "behaviour", "interaction", "rounded", "joint business activity"),
    _t("BusinessEvent", "business", "Business Event", "behaviour", "event", "rounded", "business event"),
    _t("BusinessService", "business", "Business Service", "service", "serv", "rounded", "service offered to customers"),
    _t("BusinessObject", "business", "Business Object", "passive", "passive", "square", "business information"),
    _t("Contract", "business", "Contract", "passive", "contract", "square", "contract or agreement"),
    _t("Representation", "business", "Representation", "passive", "representation", "square", "document or form"),
    _t("Product", "business", "Product", "passive", "product", "square", "product"),
    # -- application --------------------------------------------------------
    _t("ApplicationComponent", "application", "Application Component", "active", "comp", "square", "application or system"),
    _t("ApplicationCollaboration", "application", "Application Collaboration", "active", "collab", "square", "applications working together"),
    _t("ApplicationInterface", "application", "Application Interface", "interface", "interface", "square", "API or integration point"),
    _t("ApplicationFunction", "application", "Application Function", "behaviour", "func", "rounded", "what an application does"),
    _t("ApplicationInteraction", "application", "Application Interaction", "behaviour", "interaction", "rounded", "joint application activity"),
    _t("ApplicationProcess", "application", "Application Process", "behaviour", "proc", "rounded", "automated process"),
    _t("ApplicationEvent", "application", "Application Event", "behaviour", "event", "rounded", "application event"),
    _t("ApplicationService", "application", "Application Service", "service", "serv", "rounded", "service an application offers"),
    _t("DataObject", "application", "Data Object", "passive", "passive", "square", "data the application holds"),
    # -- technology and physical -------------------------------------------
    _t("Node", "technology", "Node", "active", "node", "square", "server or platform"),
    _t("Device", "technology", "Device", "active", "device", None, "physical device"),
    _t("SystemSoftware", "technology", "System Software", "active", "sysSw", "square", "operating system or middleware"),
    _t("TechnologyCollaboration", "technology", "Technology Collaboration", "active", "collab", "square", "nodes working together"),
    _t("TechnologyInterface", "technology", "Technology Interface", "interface", "interface", "square", "technical access point"),
    _t("Path", "technology", "Path", "active", "path", "square", "connection between nodes"),
    _t("CommunicationNetwork", "technology", "Communication Network", "active", "netw", "square", "network"),
    _t("TechnologyFunction", "technology", "Technology Function", "behaviour", "func", "rounded", "what the platform does"),
    _t("TechnologyProcess", "technology", "Technology Process", "behaviour", "proc", "rounded", "technical process"),
    _t("TechnologyInteraction", "technology", "Technology Interaction", "behaviour", "interaction", "rounded", "joint technical activity"),
    _t("TechnologyEvent", "technology", "Technology Event", "behaviour", "event", "rounded", "technical event"),
    _t("TechnologyService", "technology", "Technology Service", "service", "serv", "rounded", "platform service"),
    _t("Artifact", "technology", "Artifact", "passive", "artifact", "square", "file, package or deployable"),
    _t("Equipment", "technology", "Equipment", "active", "equipment", "square", "machine or equipment"),
    _t("Facility", "technology", "Facility", "active", "facility", "square", "building or site"),
    _t("DistributionNetwork", "technology", "Distribution Network", "active", "distribution", "square", "physical distribution network"),
    _t("Material", "technology", "Material", "passive", "material", "square", "physical material"),
    # -- implementation and migration --------------------------------------
    _t("WorkPackage", "implementation", "Work Package", "behaviour", "workPackage", "rounded", "piece of work"),
    _t("Deliverable", "implementation", "Deliverable", "passive", "deliverable", None, "deliverable"),
    _t("ImplementationEvent", "implementation", "Implementation Event", "behaviour", "event", "rounded", "milestone event"),
    _t("Plateau", "implementation", "Plateau", "plateau", "plateau", None, "stable intermediate state"),
    _t("Gap", "implementation", "Gap", "plateau", "gap", None, "gap between states"),
]

ELEMENT_TYPES = {}
for _entry in _CATALOGUE:
    if _entry.key in ELEMENT_TYPES:
        raise RuntimeError("duplicate element type key: %s" % _entry.key)
    ELEMENT_TYPES[_entry.key] = _entry
del _entry


def get(type_key):
    """Return the ElementType or raise a message that names the bad key."""
    try:
        return ELEMENT_TYPES[type_key]
    except KeyError:
        raise KeyError(
            "Unknown ArchiMate element type %r. Known types: %s"
            % (type_key, ", ".join(sorted(ELEMENT_TYPES)))
        )


def exists(type_key):
    return type_key in ELEMENT_TYPES


def layer_of(type_key):
    return get(type_key).layer


def kind_of(type_key):
    return get(type_key).kind


def types_in_layer(layer):
    return [t.key for t in _CATALOGUE if t.layer == layer]


def catalogue_as_dicts():
    return [t.as_dict() for t in _CATALOGUE]


# Layers that form the ArchiMate "core" concreteness ladder, most concrete first.
# Realization and serving run upward along this ladder. Motivation and
# implementation sit outside it and are handled by their own rules.
CORE_LADDER = {"technology": 0, "application": 1, "business": 2, "strategy": 3}
