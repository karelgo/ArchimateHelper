"""The Markdown summary. Deterministic, generated from the model, no language model.

Every sentence comes from the message catalogue, so this file has the same shape
in every locale and the two can never drift apart structurally.
"""

from ..interview import engine
from ..model import element_types as et
from ..model import relationships as rel


def _cell(text):
    """Make a value safe inside a Markdown table cell."""
    if text is None:
        text = ""
    if not isinstance(text, str):
        text = str(text)
    return text.replace("|", "\\|").replace("\n", " ").strip() or "—"


def _header(messages, key):
    """A pipe-separated header string from the catalogue, as Markdown table rows."""
    columns = [part.strip() for part in messages.t(key).split("|")]
    return ["| %s |" % " | ".join(columns), "|%s|" % "|".join(["---"] * len(columns))]


def _heading(model, generated_at, config, messages):
    project = model.project
    lines = [
        "# %s" % (project.name or messages.t("page.unnamed_project")),
        "",
        messages.t(
            "summary.subtitle",
            generated=generated_at,
            session=model.session_id,
            schema=config.schema_version,
        ),
        "",
    ]
    rows = [
        ("summary.row.purpose", project.purpose),
        ("summary.row.decision", project.decision),
        ("summary.row.audience", ", ".join(project.audience)),
        ("summary.row.scope_in", project.scope_in),
        ("summary.row.scope_out", project.scope_out),
        ("summary.row.horizon", project.horizon),
        (
            "summary.row.layers",
            ", ".join(messages.t("layer.%s" % layer) for layer in model.layers_in_scope),
        ),
    ]
    lines.append("| | |")
    lines.append("|---|---|")
    for key, value in rows:
        lines.append("| **%s** | %s |" % (messages.t(key), _cell(value)))
    lines.append("")
    return lines


def _model_overview(model, messages):
    lines = ["## %s" % messages.t("summary.captured.title"), ""]
    if not model.elements:
        lines.append(messages.t("summary.captured.empty"))
        lines.append("")
        return lines
    lines.extend(_header(messages, "summary.captured.header"))
    for layer in et.LAYERS:
        elements = model.elements_in_layer(layer)
        if not elements:
            continue
        counts = {}
        for element in elements:
            counts[element.type] = counts.get(element.type, 0) + 1
        detail = ", ".join(
            "%s (%d)" % (messages.t("element.%s.label" % key), counts[key])
            for key in sorted(counts)
        )
        lines.append(
            "| %s | %d | %s |" % (messages.t("layer.%s" % layer), len(elements), detail)
        )
    count = len(model.relationships)
    lines.append(
        "| **%s** | **%d** | %s |"
        % (
            messages.t("summary.captured.total"),
            len(model.elements),
            messages.t(
                "summary.captured.relationships_one"
                if count == 1
                else "summary.captured.relationships_many",
                count=count,
            ),
        )
    )
    lines.append("")
    return lines


def _page_section(page, model, messages, relationship_step):
    viewpoint = page.viewpoint
    lines = ["## %s" % page.name, ""]
    lines.append("%s %s" % (messages.t("summary.page.purpose"), viewpoint["purpose"]))
    lines.append("")
    lines.append(
        "%s %s." % (messages.t("summary.page.audience"), ", ".join(viewpoint["stakeholders"]))
    )
    lines.append("")
    lines.append("%s %s" % (messages.t("summary.page.shows"), viewpoint["prose"]))
    lines.append("")
    if page.note:
        lines.append("> %s" % page.note)
        lines.append("")

    lines.append("### %s" % messages.t("summary.page.elements"))
    lines.append("")
    if page.elements:
        lines.extend(_header(messages, "summary.page.elements_header"))
        for element in page.elements:
            lines.append(
                "| %s | %s | %s | %s |"
                % (
                    _cell(messages.t("element.%s.label" % element.type)),
                    _cell(element.name),
                    _cell(messages.t("status.%s" % element.status)),
                    _cell(element.owner),
                )
            )
    else:
        lines.append(messages.t("summary.page.no_elements"))
    lines.append("")

    lines.append("### %s" % messages.t("summary.page.relationships"))
    lines.append("")
    if page.relationships:
        by_id = dict((e.id, e) for e in model.elements)
        lines.extend(_header(messages, "summary.page.relationships_header"))
        for relationship in page.relationships:
            source = by_id.get(relationship.source)
            target = by_id.get(relationship.target)
            note = relationship.label
            if relationship.legality == rel.LEGALITY_FALLBACK:
                note = (note + " " if note else "") + messages.t("summary.fallback_note")
            lines.append(
                "| %s | %s | %s | %s |"
                % (
                    _cell(source.name if source else relationship.source),
                    _cell(messages.t("relationship.%s" % relationship.type)),
                    _cell(target.name if target else relationship.target),
                    _cell(note),
                )
            )
    else:
        lines.append(
            messages.t("summary.page.no_relationships", step=relationship_step)
        )
    lines.append("")

    fallbacks = [r for r in page.relationships if r.legality == rel.LEGALITY_FALLBACK]
    if fallbacks:
        by_id = dict((e.id, e) for e in model.elements)
        lines.append("### %s" % messages.t("summary.page.fallback_title"))
        lines.append("")
        lines.append(messages.t("summary.page.fallback_intro"))
        lines.append("")
        for relationship in fallbacks:
            source = by_id.get(relationship.source)
            target = by_id.get(relationship.target)
            lines.append(
                "- %s (%s) → %s (%s)"
                % (
                    source.name if source else relationship.source,
                    source.type if source else "?",
                    target.name if target else relationship.target,
                    target.type if target else "?",
                )
            )
        lines.append("")
    return lines


def _skipped_section(skipped, messages):
    lines = ["## %s" % messages.t("summary.skipped.title"), ""]
    if not skipped:
        lines.append(messages.t("summary.skipped.none"))
        lines.append("")
        return lines
    lines.append(messages.t("summary.skipped.intro"))
    lines.append("")
    for entry in skipped:
        lines.append("- **%s** — %s" % (entry.get("name", entry["viewpoint"]), entry["reason"]))
    lines.append("")
    return lines


def _provenance_section(model, messages):
    """Which element names a person typed, and which a model proposed."""
    suggested = [e for e in model.elements if e.confidence == "suggested"]
    if not suggested:
        return []
    lines = ["## %s" % messages.t("summary.suggested.title"), ""]
    lines.append(messages.t("summary.suggested.intro"))
    lines.append("")
    lines.extend(_header(messages, "summary.suggested.header"))
    for element in suggested:
        lines.append(
            "| %s | %s | %s |"
            % (
                _cell(messages.t("element.%s.label" % element.type)),
                _cell(element.name),
                _cell(messages.t("layer.%s" % element.layer)),
            )
        )
    lines.append("")
    return lines


def _assumptions_section(model, messages, intake_step):
    lines = ["## %s" % messages.t("summary.assumptions.title"), ""]
    assumed = [e for e in model.elements if e.confidence == "assumed"]
    if not model.assumptions and not assumed:
        lines.append(messages.t("summary.assumptions.none", step=intake_step))
        lines.append("")
        return lines
    if model.assumptions:
        lines.extend(_header(messages, "summary.assumptions.header"))
        for assumption in model.assumptions:
            lines.append(
                "| %s | %s | %s |"
                % (_cell(assumption.text), _cell(assumption.owner), _cell(assumption.verify_by))
            )
        lines.append("")
    if assumed:
        lines.append(messages.t("summary.assumptions.assumed"))
        lines.append("")
        for element in assumed:
            lines.append(
                "- %s (%s)" % (element.name, messages.t("element.%s.label" % element.type))
            )
        lines.append("")
    return lines


def _open_questions_section(model, questionnaire, messages):
    lines = ["## %s" % messages.t("summary.open.title"), ""]
    questions = engine.open_questions(model, questionnaire)
    if not questions:
        lines.append(messages.t("summary.open.none"))
        lines.append("")
        return lines
    lines.append(messages.t("summary.open.intro"))
    lines.append("")
    current_step = None
    for question in questions:
        if question["step_title"] != current_step:
            current_step = question["step_title"]
            lines.append("**%s**" % current_step)
            lines.append("")
        lines.append("- %s *(%s)*" % (question["prompt"], question["why"]))
    lines.append("")
    return lines


def build_summary(pages, skipped, model, questionnaire, config, generated_at=None):
    generated_at = generated_at or config.now_iso()
    messages = config.messages
    relationship_step = questionnaire.step("relationships").title
    intake_step = questionnaire.step("intake").title

    lines = []
    lines.extend(_heading(model, generated_at, config, messages))
    lines.extend(_model_overview(model, messages))

    lines.append("## %s" % messages.t("summary.generated.title"))
    lines.append("")
    if pages:
        lines.extend(_header(messages, "summary.generated.header"))
        for page in pages:
            lines.append(
                "| %s | %s | %d | %d |"
                % (
                    _cell(page.name),
                    _cell(page.viewpoint["name"]),
                    len(page.elements),
                    len(page.relationships),
                )
            )
        lines.append("")
        lines.append(messages.t("summary.generated.tabs"))
        lines.append("")
    else:
        lines.append(messages.t("summary.generated.none"))
        lines.append("")

    for page in pages:
        lines.extend(_page_section(page, model, messages, relationship_step))

    lines.extend(_skipped_section(skipped, messages))
    lines.extend(_provenance_section(model, messages))
    lines.extend(_assumptions_section(model, messages, intake_step))
    lines.extend(_open_questions_section(model, questionnaire, messages))

    lines.append("---")
    lines.append("")
    suggested = len([e for e in model.elements if e.confidence == "suggested"])
    footer = messages.t("summary.footer.base")
    if suggested:
        footer += messages.t(
            "summary.footer.suggested_one" if suggested == 1 else "summary.footer.suggested_many",
            count=suggested,
            section=messages.t("summary.suggested.title"),
        )
    else:
        footer += messages.t("summary.footer.none")
    lines.append(footer)
    lines.append("")
    return "\n".join(lines)
