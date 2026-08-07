"""draw.io style strings for ArchiMate elements and relationships.

The element template is SPEC.md section 11 verbatim, with two corrections that
were read out of the draw.io source rather than guessed - see the module
docstring of app/model/element_types.py. Elements whose draw.io palette entry
carries no archiType (Device, Deliverable, Plateau, Gap) omit the key entirely.
"""

from ..model import element_types as et
from ..model import relationships as rel

# Status overlay on the stroke. as-is and to-be keep the layer stroke.
STATUS_STROKE = {
    "new": "#00994d",
    "changed": "#d79b00",
    "removed": "#cc0000",
}
STATUS_DASHED = ("removed",)

STATUS_LEGEND = (
    ("as-is / to-be", None, "layer colour"),
    ("new", STATUS_STROKE["new"], "green outline"),
    ("changed", STATUS_STROKE["changed"], "orange outline"),
    ("removed", STATUS_STROKE["removed"], "red dashed outline"),
)

COMMON_EDGE_STYLE = (
    "edgeStyle=orthogonalEdgeStyle;rounded=0;html=1;jettySize=auto;"
    "orthogonalLoop=1;fontSize=9;labelBackgroundColor=#ffffff;strokeColor=#555555;"
)

EDGE_SUFFIX = {
    "composition": "endArrow=diamondThin;endFill=1;endSize=12;",
    "aggregation": "endArrow=diamondThin;endFill=0;endSize=12;",
    "assignment": "startArrow=oval;startFill=1;startSize=6;endArrow=block;endFill=1;endSize=8;",
    "realization": "endArrow=block;endFill=0;endSize=12;dashed=1;dashPattern=4 4;",
    "serving": "endArrow=open;endFill=0;endSize=12;",
    "access": "endArrow=open;endFill=0;endSize=8;dashed=1;dashPattern=1 4;",
    "influence": "endArrow=open;endFill=0;endSize=8;dashed=1;dashPattern=8 4;",
    "triggering": "endArrow=block;endFill=1;endSize=8;",
    "flow": "endArrow=block;endFill=1;endSize=8;dashed=1;dashPattern=8 4;",
    "specialization": "endArrow=block;endFill=0;endSize=12;",
    "association": "endArrow=none;",
}

# Access carries a direction in ArchiMate: read points back at the behaviour,
# write points at the object, read/write points both ways. The plain "access"
# suffix above is the write form, which is what SPEC.md tabulates.
ACCESS_SUFFIX = {
    "write": EDGE_SUFFIX["access"],
    "read": "startArrow=open;startFill=0;startSize=8;endArrow=none;dashed=1;dashPattern=1 4;",
    "readwrite": (
        "startArrow=open;startFill=0;startSize=8;endArrow=open;endFill=0;endSize=8;"
        "dashed=1;dashPattern=1 4;"
    ),
}

DECORATION_STYLE = (
    "text;html=1;whiteSpace=wrap;strokeColor=none;fillColor=none;align=left;"
    "verticalAlign=top;fontSize=11;spacing=2;"
)

TITLE_STYLE = (
    "text;html=1;whiteSpace=wrap;strokeColor=#cccccc;fillColor=#f8f8f8;align=left;"
    "verticalAlign=middle;fontSize=13;spacing=6;"
)

SCOPE_STYLE = (
    "text;html=1;whiteSpace=wrap;strokeColor=none;fillColor=none;align=left;"
    "verticalAlign=middle;fontSize=10;fontColor=#444444;spacing=6;"
)

BAND_LABEL_STYLE = (
    "text;html=1;whiteSpace=wrap;strokeColor=none;fillColor=none;align=left;"
    "verticalAlign=middle;fontSize=11;fontStyle=1;fontColor=#666666;spacing=2;"
)

LEGEND_STYLE = (
    "text;html=1;whiteSpace=wrap;strokeColor=#cccccc;fillColor=#fbfbfb;align=left;"
    "verticalAlign=top;fontSize=10;fontColor=#333333;spacing=6;"
)

NOTE_STYLE = (
    "text;html=1;whiteSpace=wrap;strokeColor=#cc9900;fillColor=#fff8e1;align=left;"
    "verticalAlign=middle;fontSize=10;fontColor=#664d00;spacing=6;"
)


def element_style(element):
    element_type = et.get(element.type)
    stroke = STATUS_STROKE.get(element.status, element_type.stroke)
    parts = [
        "html=1;whiteSpace=wrap;",
        "fillColor=%s;strokeColor=%s;" % (element_type.fill, stroke),
        "shape=mxgraph.archimate3.application;appType=%s;" % element_type.app_type,
    ]
    if element_type.archi_type:
        parts.append("archiType=%s;" % element_type.archi_type)
    parts.append(
        "fontSize=10;spacing=1;spacingRight=14;align=center;verticalAlign=middle;"
    )
    if element.status in STATUS_DASHED:
        parts.append("dashed=1;")
    return "".join(parts)


def edge_style(relationship):
    if relationship.type == "access":
        mode = {"read": "read", "write": "write", "read/write": "readwrite"}.get(
            relationship.label, "write"
        )
        suffix = ACCESS_SUFFIX[mode]
    else:
        suffix = EDGE_SUFFIX.get(relationship.type)
        if suffix is None:
            raise KeyError(
                "No draw.io style for relationship type %r. Known types: %s"
                % (relationship.type, ", ".join(sorted(EDGE_SUFFIX)))
            )
    return COMMON_EDGE_STYLE + suffix


def layer_legend_rows():
    return [
        (et.LAYER_LABELS[layer], et.LAYER_COLOURS[layer]["fill"], et.LAYER_COLOURS[layer]["stroke"])
        for layer in et.LAYERS
    ]
