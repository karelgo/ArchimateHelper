"""The mxfile writer.

Everything is built by explicit string concatenation with explicit escaping, as
SPEC.md section 3 requires. Nothing leaves this module without passing through
app/export/validator.py first - see build_drawio().

Element and relationship cells are written as <object> wrappers around their
<mxCell>. draw.io supports this natively (it is how "Edit Data" round-trips),
and it means the ArchiMate type, the model id and the legality marker survive
into the file as real attributes. The validator reads them back rather than
guessing from the label text.
"""

from typing import List

from ..model import element_types as et
from ..model import relationships as rel
from ..viewpoints import layout as layout_module
from . import styles
from .validator import ValidationError, validate_drawio

GUILLEMET_OPEN = "«"
GUILLEMET_CLOSE = "»"


def escape_attr(text):
    """Escape a value for use inside a double-quoted XML attribute."""
    if text is None:
        text = ""
    if not isinstance(text, str):
        text = str(text)
    out = text.replace("&", "&amp;")
    out = out.replace("<", "&lt;").replace(">", "&gt;")
    out = out.replace('"', "&quot;")
    out = out.replace("\r\n", "\n").replace("\r", "\n")
    out = out.replace("\n", "&#10;")
    return out


def truncate(text, limit):
    if text is None:
        return ""
    if len(text) <= limit:
        return text
    return text[: max(1, limit - 1)].rstrip() + "…"


def _note_parts(element, messages):
    """The optional third line of an element label."""
    parts = []
    if element.status and element.status != "as-is":
        parts.append(messages.t("status.%s" % element.status))
    if element.owner:
        parts.append("%s: %s" % (messages.t("ui.field.owner"), element.owner))
    if element.criticality and element.criticality != "unknown":
        parts.append(
            "%s: %s"
            % (messages.t("ui.field.criticality"), messages.t("criticality.%s" % element.criticality))
        )
    if element.cost_build:
        parts.append("%s: %s" % (messages.t("ui.field.cost_build"), element.cost_build))
    if element.cost_run:
        parts.append("%s: %s" % (messages.t("ui.field.cost_run"), element.cost_run))
    if element.confidence != "stated":
        parts.append(messages.t("confidence.%s" % element.confidence))
    return parts


def element_label(element, max_label_chars, messages):
    """The icon-fallback label: type in guillemets, name, then an optional note."""
    type_label = "%s%s%s" % (GUILLEMET_OPEN, element.type, GUILLEMET_CLOSE)
    name = truncate(element.name, max_label_chars)
    html = (
        '<span style="font-size:8px;color:#555555">%s</span><br><b>%s</b>'
        % (_html_text(type_label), _html_text(name))
    )
    note = " · ".join(_note_parts(element, messages))
    if note:
        html += '<br><span style="font-size:8px">%s</span>' % _html_text(
            truncate(note, max_label_chars)
        )
    return html


def element_tooltip(element, messages):
    lines = ["%s: %s" % (messages.t("element.%s.label" % element.type), element.name)]
    if element.description:
        lines.append(element.description)
    detail = ", ".join(
        [
            "%s: %s" % (messages.t("ui.field.status"), messages.t("status.%s" % element.status)),
            "%s: %s" % (messages.t("ui.field.criticality"), messages.t("criticality.%s" % element.criticality)),
            messages.t("confidence.%s" % element.confidence),
        ]
    )
    if element.owner:
        detail += ", %s: %s" % (messages.t("ui.field.owner"), element.owner)
    lines.append(detail)
    if element.cost_build:
        lines.append("%s: %s" % (messages.t("ui.field.cost_build"), element.cost_build))
    if element.cost_run:
        lines.append("%s: %s" % (messages.t("ui.field.cost_run"), element.cost_run))
    return "\n".join(lines)


def _html_text(text):
    """Escape text that will sit inside an HTML label, before attribute escaping."""
    return text.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")


# --------------------------------------------------------------------------
# Decoration
# --------------------------------------------------------------------------


def _title_html(page, model, config, generated_at):
    messages = config.messages
    viewpoint = page.viewpoint
    subtitle = _html_text(
        messages.t(
            "page.subtitle",
            project=model.project.name or messages.t("page.unnamed_project"),
            session=model.session_id,
            generated=generated_at,
            schema=config.schema_version,
        )
    )
    return (
        "<b>%s</b><br><span style=\"font-size:10px;color:#555555\">%s</span>"
        "<br><span style=\"font-size:10px;color:#555555\">%s</span>"
        % (_html_text(page.name), _html_text(viewpoint["purpose"]), subtitle)
    )


def _scope_html(model, messages, intake_step):
    bits = []
    pairs = [
        ("page.scope.purpose", model.project.purpose),
        ("page.scope.in", model.project.scope_in),
        ("page.scope.out", model.project.scope_out),
        ("page.scope.horizon", model.project.horizon),
    ]
    for key, value in pairs:
        if value:
            bits.append("<b>%s</b> %s" % (_html_text(messages.t(key)), _html_text(value)))
    if not bits:
        bits.append(
            "<i>%s</i>" % _html_text(messages.t("page.scope.none", step=intake_step))
        )
    return " &#183; ".join(bits)


def _legend_html(page, messages):
    swatches = []
    layers_on_page = []
    for element in page.elements:
        if element.layer not in layers_on_page:
            layers_on_page.append(element.layer)
    for layer in et.LAYERS:
        if layer not in layers_on_page:
            continue
        colours = et.LAYER_COLOURS[layer]
        swatches.append(
            '<span style="background-color:%s;border:1px solid %s;padding:0px 8px;">'
            "&#160;</span> %s"
            % (colours["fill"], colours["stroke"], _html_text(messages.t("layer.%s" % layer)))
        )
    status_bits = [
        "%s: %s"
        % (
            _html_text(messages.t("page.status.stable")),
            _html_text(messages.t("page.status.stable_desc")),
        )
    ]
    for status in ("new", "changed", "removed"):
        status_bits.append(
            '<span style="color:%s;">&#9632;</span> %s: %s'
            % (
                styles.STATUS_STROKE[status],
                _html_text(messages.t("status.%s" % status)),
                _html_text(messages.t("page.status.%s_desc" % status)),
            )
        )
    relationship_bits = []
    for name in rel.RELATIONSHIP_STRENGTH:
        if any(r.type == name for r in page.relationships):
            relationship_bits.append(
                "%s (%s)" % (_html_text(name), _html_text(messages.t("relationship.%s" % name)))
            )
    html = "<b>%s</b><br><b>%s</b> %s" % (
        _html_text(messages.t("page.legend.title")),
        _html_text(messages.t("page.legend.layers")),
        " &#160; ".join(swatches or [_html_text(messages.t("page.legend.none"))]),
    )
    html += "<br><b>%s</b> %s" % (
        _html_text(messages.t("page.legend.status")),
        " &#160; ".join(status_bits),
    )
    if relationship_bits:
        html += "<br><b>%s</b> %s" % (
            _html_text(messages.t("page.legend.relationships")),
            ", ".join(relationship_bits),
        )
    return html


def _note_html(page, model, messages):
    bits = []
    if page.note:
        bits.append(_html_text(page.note))
    if model.assumptions:
        first = model.assumptions[0]
        extra = (
            messages.t("page.note.assumption_more", count=len(model.assumptions) - 1)
            if len(model.assumptions) > 1
            else ""
        )
        bits.append(
            "<b>%s</b> %s%s"
            % (
                _html_text(messages.t("page.note.assumption")),
                _html_text(first.text),
                _html_text(extra),
            )
        )
    fallbacks = [r for r in page.relationships if r.legality == rel.LEGALITY_FALLBACK]
    if fallbacks:
        bits.append(_html_text(messages.t("page.note.fallback", count=len(fallbacks))))
    return "<br>".join(bits)


# --------------------------------------------------------------------------
# Cells
# --------------------------------------------------------------------------


def _decoration_cell(cell_id, value, style, box):
    return (
        '        <mxCell id="%s" value="%s" style="%s" vertex="1" parent="1">\n'
        '          <mxGeometry x="%d" y="%d" width="%d" height="%d" as="geometry" />\n'
        "        </mxCell>\n"
        % (
            escape_attr(cell_id),
            escape_attr(value),
            escape_attr(style),
            box.x,
            box.y,
            box.width,
            box.height,
        )
    )


def _element_cell(cell_id, element, box, config):
    element_type = et.get(element.type)
    return (
        '        <object id="%s" label="%s" tooltip="%s" archimateType="%s" '
        'archimateLayer="%s" archimateStatus="%s" archimateConfidence="%s" '
        'elementId="%s" elementName="%s">\n'
        '          <mxCell style="%s" vertex="1" parent="1">\n'
        '            <mxGeometry x="%d" y="%d" width="%d" height="%d" as="geometry" />\n'
        "          </mxCell>\n"
        "        </object>\n"
        % (
            escape_attr(cell_id),
            escape_attr(element_label(element, config.max_label_chars, config.messages)),
            escape_attr(element_tooltip(element, config.messages)),
            escape_attr(element.type),
            escape_attr(element.layer),
            escape_attr(element.status),
            escape_attr(element.confidence),
            escape_attr(element.id),
            escape_attr(element.name),
            escape_attr(styles.element_style(element)),
            box.x,
            box.y,
            box.width,
            box.height,
        )
    )


def _edge_cell(cell_id, relationship, source_cell, target_cell, source_type, target_type):
    return (
        '        <object id="%s" label="%s" archimateRelationship="%s" '
        'archimateLegality="%s" archimateSourceType="%s" archimateTargetType="%s" '
        'relationshipId="%s">\n'
        '          <mxCell style="%s" edge="1" parent="1" source="%s" target="%s">\n'
        '            <mxGeometry relative="1" as="geometry" />\n'
        "          </mxCell>\n"
        "        </object>\n"
        % (
            escape_attr(cell_id),
            escape_attr(relationship.label or ""),
            escape_attr(relationship.type),
            escape_attr(relationship.legality),
            escape_attr(source_type),
            escape_attr(target_type),
            escape_attr(relationship.id),
            escape_attr(styles.edge_style(relationship)),
            escape_attr(source_cell),
            escape_attr(target_cell),
        )
    )


# --------------------------------------------------------------------------
# Pages and file
# --------------------------------------------------------------------------


def render_page(page, model, config, generated_at, page_index, intake_step):
    messages = config.messages
    note_html = _note_html(page, model, messages)
    page.note_html = note_html
    placement = layout_module.lay_out(page)

    cell_ids = {}
    body = []
    body.append(_decoration_cell("title", _title_html(page, model, config, generated_at), styles.TITLE_STYLE, placement.title))
    body.append(
        _decoration_cell(
            "scope",
            _scope_html(model, messages, intake_step),
            styles.SCOPE_STYLE,
            placement.scope,
        )
    )
    for index, (label, box) in enumerate(placement.band_labels):
        body.append(_decoration_cell("band%d" % index, label, styles.BAND_LABEL_STYLE, box))

    for index, element in enumerate(page.elements):
        cell_id = "n%d" % index
        cell_ids[element.id] = cell_id
        body.append(_element_cell(cell_id, element, placement.box_for(element.id), config))

    by_id = dict((e.id, e) for e in model.elements)
    for index, relationship in enumerate(page.relationships):
        source_cell = cell_ids.get(relationship.source)
        target_cell = cell_ids.get(relationship.target)
        if source_cell is None or target_cell is None:
            # selector.build_content already guarantees both ends are present;
            # skipping here would hide a bug, so fail loudly instead.
            raise ValidationError(
                "page %r references relationship %s whose endpoints are not on the page"
                % (page.name, relationship.id)
            )
        body.append(
            _edge_cell(
                "e%d" % index,
                relationship,
                source_cell,
                target_cell,
                by_id[relationship.source].type,
                by_id[relationship.target].type,
            )
        )

    if placement.note is not None and note_html:
        body.append(_decoration_cell("note", note_html, styles.NOTE_STYLE, placement.note))
    body.append(
        _decoration_cell("legend", _legend_html(page, messages), styles.LEGEND_STYLE, placement.legend)
    )

    header = (
        '  <diagram id="page-%d" name="%s">\n'
        '    <mxGraphModel dx="1422" dy="798" grid="1" gridSize="10" guides="1" '
        'tooltips="1" connect="1" arrows="1" fold="1" page="1" pageScale="1" '
        'pageWidth="%d" pageHeight="%d" math="0" shadow="0">\n'
        "      <root>\n"
        '        <mxCell id="0" />\n'
        '        <mxCell id="1" parent="0" />\n'
        % (
            page_index,
            escape_attr(_page_tab_name(page)),
            layout_module.PAGE_WIDTH,
            layout_module.PAGE_HEIGHT,
        )
    )
    footer = "      </root>\n    </mxGraphModel>\n  </diagram>\n"
    return header + "".join(body) + footer


def _page_tab_name(page):
    """draw.io tab names must be unique; the split rule already makes them so."""
    return page.name


def build_drawio(pages, model, config, generated_at=None, intake_step=None):
    """Render every page into one mxfile string, validated before it is returned."""
    generated_at = generated_at or config.now_iso()
    intake_step = intake_step or ""
    parts = [
        '<?xml version="1.0" encoding="UTF-8"?>\n',
        '<mxfile host="archimate-interviewer" modified="%s" agent="archimate-interviewer" '
        'version="21.6.5" type="device">\n' % escape_attr(generated_at),
    ]
    for index, page in enumerate(pages):
        parts.append(render_page(page, model, config, generated_at, index + 1, intake_step))
    parts.append("</mxfile>\n")
    xml = "".join(parts)
    validate_drawio(xml, pages, model)
    return xml


def empty_drawio(model, config, generated_at=None):
    """The file produced when nothing could be generated. Still a valid mxfile."""
    generated_at = generated_at or config.now_iso()
    messages = config.messages
    message = "<b>%s</b><br>%s" % (
        _html_text(messages.t("page.empty.title")),
        _html_text(messages.t("page.empty.body")),
    )
    body = (
        '        <mxCell id="empty" value="%s" style="%s" vertex="1" parent="1">\n'
        '          <mxGeometry x="40" y="40" width="720" height="120" as="geometry" />\n'
        "        </mxCell>\n" % (escape_attr(message), escape_attr(styles.NOTE_STYLE))
    )
    return (
        '<?xml version="1.0" encoding="UTF-8"?>\n'
        '<mxfile host="archimate-interviewer" modified="%s" agent="archimate-interviewer" '
        'version="21.6.5" type="device">\n'
        '  <diagram id="page-1" name="%s">\n'
        '    <mxGraphModel dx="1422" dy="798" grid="1" gridSize="10" guides="1" '
        'tooltips="1" connect="1" arrows="1" fold="1" page="1" pageScale="1" '
        'pageWidth="%d" pageHeight="%d" math="0" shadow="0">\n'
        "      <root>\n"
        '        <mxCell id="0" />\n'
        '        <mxCell id="1" parent="0" />\n'
        "%s"
        "      </root>\n"
        "    </mxGraphModel>\n"
        "  </diagram>\n"
        "</mxfile>\n"
        % (
            escape_attr(generated_at),
            escape_attr(messages.t("page.empty.tab")),
            layout_module.PAGE_WIDTH,
            layout_module.PAGE_HEIGHT,
            body,
        )
    )
