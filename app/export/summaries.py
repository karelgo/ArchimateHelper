"""The Markdown summary. Deterministic, generated from the model, no language model."""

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


def _heading(model, generated_at, config):
    project = model.project
    lines = [
        "# %s" % (project.name or "(unnamed project)"),
        "",
        "*ArchiMate viewpoint summary, generated %s from session `%s` (schema %s).*"
        % (generated_at, model.session_id, config.schema_version),
        "",
    ]
    rows = [
        ("Purpose", project.purpose),
        ("Decision this supports", project.decision),
        ("Audience", ", ".join(project.audience)),
        ("In scope", project.scope_in),
        ("Out of scope", project.scope_out),
        ("Time horizon", project.horizon),
        (
            "Parts of the architecture described",
            ", ".join(et.LAYER_LABELS[layer] for layer in model.layers_in_scope),
        ),
    ]
    lines.append("| | |")
    lines.append("|---|---|")
    for label, value in rows:
        lines.append("| **%s** | %s |" % (label, _cell(value)))
    lines.append("")
    return lines


def _model_overview(model):
    lines = ["## What was captured", ""]
    if not model.elements:
        lines.append(
            "Nothing was captured beyond the project details, so no diagram page "
            "could be generated. The list further down names every viewpoint and "
            "the interview step that would enable it."
        )
        lines.append("")
        return lines
    lines.append("| Layer | Elements | Types |")
    lines.append("|---|---:|---|")
    for layer in et.LAYERS:
        elements = model.elements_in_layer(layer)
        if not elements:
            continue
        counts = {}
        for element in elements:
            counts[element.type] = counts.get(element.type, 0) + 1
        detail = ", ".join(
            "%s (%d)" % (et.get(key).label, counts[key]) for key in sorted(counts)
        )
        lines.append("| %s | %d | %s |" % (et.LAYER_LABELS[layer], len(elements), detail))
    lines.append(
        "| **Total** | **%d** | %d relationship%s |"
        % (
            len(model.elements),
            len(model.relationships),
            "" if len(model.relationships) == 1 else "s",
        )
    )
    lines.append("")
    return lines


def _page_section(page, model):
    viewpoint = page.viewpoint
    lines = ["## %s" % page.name, ""]
    lines.append("**Purpose.** %s" % viewpoint["purpose"])
    lines.append("")
    lines.append("**Intended for.** %s." % ", ".join(viewpoint["stakeholders"]))
    lines.append("")
    lines.append("**What this view shows.** %s" % viewpoint["prose"])
    lines.append("")
    if page.note:
        lines.append("> %s" % page.note)
        lines.append("")

    lines.append("### Elements on this page")
    lines.append("")
    if page.elements:
        lines.append("| Type | Name | Status | Owner |")
        lines.append("|---|---|---|---|")
        for element in page.elements:
            lines.append(
                "| %s | %s | %s | %s |"
                % (
                    _cell(et.get(element.type).label),
                    _cell(element.name),
                    _cell(element.status),
                    _cell(element.owner),
                )
            )
    else:
        lines.append("*No elements.*")
    lines.append("")

    lines.append("### Relationships on this page")
    lines.append("")
    if page.relationships:
        by_id = dict((e.id, e) for e in model.elements)
        lines.append("| From | Relationship | To | Note |")
        lines.append("|---|---|---|---|")
        for relationship in page.relationships:
            source = by_id.get(relationship.source)
            target = by_id.get(relationship.target)
            note = relationship.label
            if relationship.legality == rel.LEGALITY_FALLBACK:
                note = (note + " " if note else "") + "(weaker association used)"
            lines.append(
                "| %s | %s | %s | %s |"
                % (
                    _cell(source.name if source else relationship.source),
                    _cell(rel.RELATIONSHIP_LABELS.get(relationship.type, relationship.type)),
                    _cell(target.name if target else relationship.target),
                    _cell(note),
                )
            )
    else:
        lines.append(
            "*No relationships. The elements are shown side by side; answer the "
            "'How it connects' step to draw the links between them.*"
        )
    lines.append("")

    fallbacks = [r for r in page.relationships if r.legality == rel.LEGALITY_FALLBACK]
    if fallbacks:
        by_id = dict((e.id, e) for e in model.elements)
        lines.append("### Weaker relationships used on this page")
        lines.append("")
        lines.append(
            "ArchiMate has no structural relationship for the pairs below in this "
            "direction, so a plain association was drawn instead. That is valid, but "
            "it carries no meaning: check whether you meant the other direction, or a "
            "different pair of elements."
        )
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


def _skipped_section(skipped, questionnaire):
    lines = ["## Viewpoints that were not generated", ""]
    if not skipped:
        lines.append("Every viewpoint in the registry had enough input to be generated.")
        lines.append("")
        return lines
    lines.append(
        "Each of these is missing something. The reason names the input that is "
        "missing and the interview step that would supply it."
    )
    lines.append("")
    for entry in skipped:
        lines.append("- **%s** — %s" % (entry.get("name", entry["viewpoint"]), entry["reason"]))
    lines.append("")
    return lines


def _provenance_section(model):
    """Which element names a person typed, and which a model proposed.

    A reviewer of a UWV architecture artefact needs to be able to tell the
    difference, so it is stated rather than left implicit.
    """
    suggested = [e for e in model.elements if e.confidence == "suggested"]
    if not suggested:
        return []
    lines = ["## Elements accepted from a model suggestion", ""]
    lines.append(
        "A person ticked each of these, but nobody has confirmed them yet. They "
        "were proposed by a language model reading a project brief. Check them "
        "before this goes to review; confirming one in the interview moves it "
        "out of this list."
    )
    lines.append("")
    lines.append("| Type | Name | Layer |")
    lines.append("|---|---|---|")
    for element in suggested:
        lines.append(
            "| %s | %s | %s |"
            % (
                _cell(et.get(element.type).label),
                _cell(element.name),
                _cell(et.LAYER_LABELS[element.layer]),
            )
        )
    lines.append("")
    return lines


def _assumptions_section(model):
    lines = ["## Assumption register", ""]
    assumed = [e for e in model.elements if e.confidence == "assumed"]
    if not model.assumptions and not assumed:
        lines.append(
            "No assumptions were recorded. If that is not true, add them in the "
            "'Your project' step so reviewers can see what has not been confirmed."
        )
        lines.append("")
        return lines
    if model.assumptions:
        lines.append("| Assumption | Who can confirm it | How and by when |")
        lines.append("|---|---|---|")
        for assumption in model.assumptions:
            lines.append(
                "| %s | %s | %s |"
                % (_cell(assumption.text), _cell(assumption.owner), _cell(assumption.verify_by))
            )
        lines.append("")
    if assumed:
        lines.append("Elements the interview marked as assumed rather than stated:")
        lines.append("")
        for element in assumed:
            lines.append("- %s (%s)" % (element.name, et.get(element.type).label))
        lines.append("")
    return lines


def _open_questions_section(model, questionnaire):
    lines = ["## Open questions", ""]
    questions = engine.open_questions(model, questionnaire)
    if not questions:
        lines.append("Every question that applied to this project was answered.")
        lines.append("")
        return lines
    lines.append(
        "These questions were shown but left unanswered. Each one, if answered, "
        "adds detail or unlocks a viewpoint."
    )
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
    lines = []
    lines.extend(_heading(model, generated_at, config))
    lines.extend(_model_overview(model))

    lines.append("## Viewpoints that were generated")
    lines.append("")
    if pages:
        lines.append("| Page | Viewpoint | Elements | Relationships |")
        lines.append("|---|---|---:|---:|")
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
        lines.append(
            "Each page below is one tab in the accompanying `.drawio` file, in the "
            "same order."
        )
        lines.append("")
    else:
        lines.append(
            "No viewpoint could be generated from this session yet. The next "
            "section explains what each one is waiting for."
        )
        lines.append("")

    for page in pages:
        lines.extend(_page_section(page, model))

    lines.extend(_skipped_section(skipped, questionnaire))
    lines.extend(_provenance_section(model))
    lines.extend(_assumptions_section(model))
    lines.extend(_open_questions_section(model, questionnaire))

    lines.append("---")
    lines.append("")
    suggested = len([e for e in model.elements if e.confidence == "suggested"])
    footer = (
        "*Generated by the ArchiMate Viewpoint Interviewer. Every element and "
        "relationship above was entered or accepted by a person during the "
        "interview. The choice of viewpoints, the diagram structure and this "
        "summary are derived from those answers by fixed rules, with no language "
        "model involved."
    )
    if suggested:
        footer += (
            " %d element name%s originally proposed by a language model and "
            "accepted by a person; they are listed above under 'Elements accepted "
            "from a model suggestion'.*"
            % (suggested, " was" if suggested == 1 else "s were")
        )
    else:
        footer += " No language model was used at any point.*"
    lines.append(footer)
    lines.append("")
    return "\n".join(lines)
