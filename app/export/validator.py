"""Post-generation self-check. Nothing is handed to the user without passing this.

The seven checks are SPEC.md section 12, in order. Every failure names the page
and the cell so it can be found, never "export failed".
"""

import xml.etree.ElementTree as ElementTree

from ..model import element_types as et
from ..model import relationships as rel
from ..viewpoints import layout as layout_module

GUILLEMET_OPEN = "«"
GUILLEMET_CLOSE = "»"


class ValidationError(RuntimeError):
    """One or more checks failed. str() lists every failure, one per line."""

    def __init__(self, failures):
        if isinstance(failures, str):
            failures = [failures]
        self.failures = list(failures)
        RuntimeError.__init__(
            self,
            "The generated draw.io file failed %d check%s:\n  - %s"
            % (
                len(self.failures),
                "" if len(self.failures) == 1 else "s",
                "\n  - ".join(self.failures),
            ),
        )


class _Cell(object):
    def __init__(self, cell_id, label, attributes, geometry, is_edge, source, target):
        self.id = cell_id
        self.label = label
        self.attributes = attributes
        self.geometry = geometry  # (x, y, w, h) or None
        self.is_edge = is_edge
        self.source = source
        self.target = target

    @property
    def archimate_type(self):
        return self.attributes.get("archimateType")

    @property
    def relationship_type(self):
        return self.attributes.get("archimateRelationship")


def _geometry_of(mxcell):
    geometry = mxcell.find("mxGeometry")
    if geometry is None:
        return None
    try:
        return (
            float(geometry.get("x", 0)),
            float(geometry.get("y", 0)),
            float(geometry.get("width", 0)),
            float(geometry.get("height", 0)),
        )
    except (TypeError, ValueError):
        return None


def _collect_cells(root):
    """Flatten <object><mxCell/></object> and bare <mxCell> into one list."""
    cells = []
    for child in root:
        if child.tag == "object":
            mxcell = child.find("mxCell")
            if mxcell is None:
                continue
            cells.append(
                _Cell(
                    child.get("id"),
                    child.get("label", ""),
                    dict(child.attrib),
                    _geometry_of(mxcell),
                    mxcell.get("edge") == "1",
                    mxcell.get("source"),
                    mxcell.get("target"),
                )
            )
        elif child.tag == "mxCell":
            cells.append(
                _Cell(
                    child.get("id"),
                    child.get("value", ""),
                    dict(child.attrib),
                    _geometry_of(child),
                    child.get("edge") == "1",
                    child.get("source"),
                    child.get("target"),
                )
            )
    return cells


def _boxes_overlap(a, b):
    ax, ay, aw, ah = a
    bx, by, bw, bh = b
    return not (ax + aw <= bx or bx + bw <= ax or ay + ah <= by or by + bh <= ay)


def validate_drawio(xml_text, pages=None, model=None):
    """Run all seven checks. Raises ValidationError, returns None on success."""
    failures = []

    # 1. The XML parses.
    try:
        tree = ElementTree.fromstring(xml_text)
    except ElementTree.ParseError as exc:
        raise ValidationError("check 1 (parses): the file is not well-formed XML: %s" % exc)

    element_types_by_model_id = {}
    if model is not None:
        element_types_by_model_id = dict((e.id, e.type) for e in model.elements)

    diagrams = list(tree.findall("diagram"))
    if not diagrams:
        raise ValidationError("check 1 (parses): the mxfile contains no <diagram> page")

    seen_page_names = set()
    for diagram in diagrams:
        page_name = diagram.get("name") or diagram.get("id") or "(unnamed page)"
        if page_name in seen_page_names:
            failures.append(
                "page %r: two pages share this name; draw.io tab names must be unique"
                % page_name
            )
        seen_page_names.add(page_name)

        graph_model = diagram.find("mxGraphModel")
        if graph_model is None:
            failures.append("page %r: no <mxGraphModel>" % page_name)
            continue
        root = graph_model.find("root")
        if root is None:
            failures.append("page %r: no <root>" % page_name)
            continue

        try:
            page_width = float(graph_model.get("pageWidth", layout_module.PAGE_WIDTH))
        except (TypeError, ValueError):
            page_width = float(layout_module.PAGE_WIDTH)

        cells = _collect_cells(root)

        # 2. No duplicate cell ids within a page.
        seen = set()
        for cell in cells:
            if cell.id is None:
                failures.append("page %r: a cell has no id" % page_name)
                continue
            if cell.id in seen:
                failures.append(
                    "page %r, cell %r: check 2 (duplicate ids): this id appears twice"
                    % (page_name, cell.id)
                )
            seen.add(cell.id)

        # 3. Every edge resolves to cells on this page.
        for cell in cells:
            if not cell.is_edge:
                continue
            if not cell.source or not cell.target:
                failures.append(
                    "page %r, cell %r: check 3 (edge endpoints): edge has no %s"
                    % (page_name, cell.id, "source" if not cell.source else "target")
                )
                continue
            if cell.source not in seen:
                failures.append(
                    "page %r, cell %r: check 3 (edge endpoints): source %r is not a "
                    "cell on this page" % (page_name, cell.id, cell.source)
                )
            if cell.target not in seen:
                failures.append(
                    "page %r, cell %r: check 3 (edge endpoints): target %r is not a "
                    "cell on this page" % (page_name, cell.id, cell.target)
                )

        element_cells = [
            cell for cell in cells if cell.archimate_type and not cell.is_edge
        ]

        # 4. No two element boxes overlap.
        for index, cell in enumerate(element_cells):
            if cell.geometry is None:
                failures.append(
                    "page %r, cell %r: check 4 (overlap): element has no geometry"
                    % (page_name, cell.id)
                )
                continue
            for other in element_cells[index + 1 :]:
                if other.geometry is None:
                    continue
                if _boxes_overlap(cell.geometry, other.geometry):
                    failures.append(
                        "page %r, cells %r and %r: check 4 (overlap): boxes %s and %s "
                        "overlap" % (page_name, cell.id, other.id, cell.geometry, other.geometry)
                    )

        # 5. No element outside the page bounds.
        for cell in element_cells:
            if cell.geometry is None:
                continue
            x, y, width, height = cell.geometry
            if x < 0 or y < 0:
                failures.append(
                    "page %r, cell %r: check 5 (bounds): negative coordinate (%s, %s)"
                    % (page_name, cell.id, x, y)
                )
            if x + width > page_width:
                failures.append(
                    "page %r, cell %r: check 5 (bounds): right edge %s is past the "
                    "page width %s" % (page_name, cell.id, x + width, page_width)
                )
            if y + height > layout_module.MAX_CANVAS_HEIGHT:
                failures.append(
                    "page %r, cell %r: check 5 (bounds): bottom edge %s is past the "
                    "%s canvas limit"
                    % (page_name, cell.id, y + height, layout_module.MAX_CANVAS_HEIGHT)
                )

        # 6. Every element cell carries a type tag in its label.
        for cell in element_cells:
            tag = "%s%s%s" % (GUILLEMET_OPEN, cell.archimate_type, GUILLEMET_CLOSE)
            if tag not in (cell.label or ""):
                failures.append(
                    "page %r, cell %r: check 6 (type tag): label does not start with "
                    "%s" % (page_name, cell.id, tag)
                )

        # 7. Every relationship is legal for its pair, or marked as a fallback.
        by_cell_id = dict((cell.id, cell) for cell in cells)
        for cell in cells:
            if not cell.relationship_type:
                continue
            source_cell = by_cell_id.get(cell.source)
            target_cell = by_cell_id.get(cell.target)
            source_type = cell.attributes.get("archimateSourceType") or (
                source_cell.archimate_type if source_cell else None
            )
            target_type = cell.attributes.get("archimateTargetType") or (
                target_cell.archimate_type if target_cell else None
            )
            if not source_type or not target_type:
                failures.append(
                    "page %r, cell %r: check 7 (legality): cannot tell what this "
                    "relationship connects" % (page_name, cell.id)
                )
                continue
            if not et.exists(source_type) or not et.exists(target_type):
                failures.append(
                    "page %r, cell %r: check 7 (legality): unknown element type in "
                    "(%s, %s)" % (page_name, cell.id, source_type, target_type)
                )
                continue
            legality = cell.attributes.get("archimateLegality")
            allowed = rel.allowed_relationships(source_type, target_type)
            exact_pair = rel.is_exact_pair(source_type, target_type)
            if legality == rel.LEGALITY_FALLBACK:
                if cell.relationship_type != "association":
                    failures.append(
                        "page %r, cell %r: check 7 (legality): marked as a fallback "
                        "but drawn as %s rather than an association"
                        % (page_name, cell.id, cell.relationship_type)
                    )
                continue
            if not exact_pair:
                failures.append(
                    "page %r, cell %r: check 7 (legality): (%s, %s) is not in the "
                    "legality table, so this must be marked %r"
                    % (page_name, cell.id, source_type, target_type, rel.LEGALITY_FALLBACK)
                )
                continue
            if cell.relationship_type not in allowed:
                failures.append(
                    "page %r, cell %r: check 7 (legality): %s is not legal from %s to "
                    "%s; legal here: %s"
                    % (
                        page_name,
                        cell.id,
                        cell.relationship_type,
                        source_type,
                        target_type,
                        ", ".join(allowed),
                    )
                )

    if failures:
        raise ValidationError(failures)
