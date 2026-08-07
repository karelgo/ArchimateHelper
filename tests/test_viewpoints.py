"""Viewpoint selection, skip reasons, the split rule and both layouts."""

import pytest

from app.interview import engine
from app.model import element_types as et
from app.model.schema import Element
from app.viewpoints import layout, registry, selector


def test_registry_is_internally_consistent():
    assert registry.validate_registry() == []
    assert len(registry.all_viewpoints()) >= 17


def test_every_viewpoint_in_the_spec_table_exists():
    expected = {
        "stakeholder", "goal_realization", "requirements_realization", "motivation",
        "capability_map", "value_stream", "business_process_cooperation", "product",
        "application_structure", "application_cooperation", "application_usage",
        "technology", "deployment", "information_structure", "layered",
        "implementation_and_migration", "migration",
    }
    assert expected <= set(registry.BY_ID)


def test_the_sample_project_generates_every_viewpoint(sample_model, questionnaire):
    pages, generated, skipped = selector.select(sample_model, questionnaire)
    assert skipped == [], [entry["reason"] for entry in skipped]
    assert set(generated) == set(registry.BY_ID)
    assert pages


def test_an_empty_model_generates_nothing_and_explains_every_gap(empty_model, questionnaire):
    pages, generated, skipped = selector.select(empty_model, questionnaire)
    assert pages == []
    assert generated == []
    assert len(skipped) == len(registry.all_viewpoints())
    from app.i18n import load as load_messages

    messages = load_messages("en")
    for entry in skipped:
        name = messages.t("viewpoint.%s.name" % entry["viewpoint"])
        assert entry["reason"].startswith(name)
        assert "was not generated" in entry["reason"]


def test_skip_reasons_name_the_missing_input_and_the_step(empty_model, questionnaire, config):
    engine.apply_answer(
        empty_model, questionnaire, "app_components", [{"name": "Claims platform"}], config
    )
    _, _, skipped = selector.select(empty_model, questionnaire)
    reasons = dict((entry["viewpoint"], entry["reason"]) for entry in skipped)
    assert reasons["application_usage"] == (
        "Application Usage was not generated: no business process was captured. "
        "Answer the 'How the business works' step to enable it."
    )


def test_every_skip_reason_reads_as_a_sentence(empty_model, questionnaire, config):
    """No double articles, no doubled counts, no missing plurals."""
    engine.apply_answer(
        empty_model, questionnaire, "app_components", [{"name": "Claims platform"}], config
    )
    engine.apply_answer(
        empty_model, questionnaire, "str_capabilities", [{"name": "Claims assessment"}], config
    )
    _, _, skipped = selector.select(empty_model, questionnaire)
    assert skipped
    for entry in skipped:
        reason = entry["reason"]
        assert reason.endswith("."), reason
        assert "  " not in reason, reason
        for bad in ("no a ", "no an ", "the 2 two ", "componentss", "processs", " has content, and 3"):
            assert bad not in reason, (bad, reason)
        assert reason.count("was not generated") == 1, reason


def test_a_viewpoint_needing_two_of_something_is_not_generated_with_one(
    empty_model, questionnaire, config
):
    engine.apply_answer(
        empty_model, questionnaire, "str_capabilities", [{"name": "Claims assessment"}], config
    )
    _, generated, skipped = selector.select(empty_model, questionnaire)
    assert "capability_map" not in generated
    reason = [entry for entry in skipped if entry["viewpoint"] == "capability_map"][0]["reason"]
    assert "only 1 of the 2 capabilities needed were captured" in reason

    engine.apply_answer(
        empty_model, questionnaire, "str_capabilities",
        [{"name": "Claims assessment"}, {"name": "Payment execution"}], config,
    )
    _, generated, _ = selector.select(empty_model, questionnaire)
    assert "capability_map" in generated


def test_a_relationship_clause_is_checked(empty_model, questionnaire, config):
    engine.apply_answer(
        empty_model, questionnaire, "app_components",
        [{"name": "Claims platform"}, {"name": "Payment hub"}], config,
    )
    _, generated, _ = selector.select(empty_model, questionnaire)
    assert "application_structure" in generated
    assert "application_cooperation" not in generated

    first, second = empty_model.elements_of_type("ApplicationComponent")
    engine.apply_answer(
        empty_model, questionnaire, "rel_app_to_app",
        [{"source": first.id, "target": second.id}], config,
    )
    _, generated, _ = selector.select(empty_model, questionnaire)
    assert "application_cooperation" in generated


def test_layered_needs_three_layers(empty_model, questionnaire, config):
    engine.apply_answer(empty_model, questionnaire, "app_components", [{"name": "A"}], config)
    engine.apply_answer(empty_model, questionnaire, "bus_processes", [{"name": "B"}], config)
    _, generated, _ = selector.select(empty_model, questionnaire)
    assert "layered" not in generated
    engine.apply_answer(empty_model, questionnaire, "tech_nodes", [{"name": "C"}], config)
    _, generated, _ = selector.select(empty_model, questionnaire)
    assert "layered" in generated


def test_a_focused_viewpoint_drops_unconnected_elements(sample_model, questionnaire):
    viewpoint = registry.get("requirements_realization")
    elements, _ = selector.build_content(sample_model, viewpoint)
    on_page = set(element.type for element in elements)
    # Nothing from technology unless it satisfies a requirement.
    assert "Artifact" not in on_page
    assert "Requirement" in on_page


# --- the split rule --------------------------------------------------------


def _many_elements(model, count, type_key="ApplicationComponent"):
    taken = model.taken_ids()
    for index in range(count):
        element = Element.create(type_key, "Item %02d" % index, taken, source="answer:test")
        taken.add(element.id)
        model.elements.append(element)
    return model


def test_a_page_under_the_limit_is_not_split(empty_model):
    _many_elements(empty_model, 10)
    viewpoint = registry.get("application_structure")
    elements, relationships = selector.build_content(empty_model, viewpoint)
    pages = selector.split_pages(viewpoint, elements, relationships)
    assert len(pages) == 1
    assert pages[0].kind == "single"
    assert pages[0].note == ""


def test_a_page_over_the_limit_becomes_a_summary_plus_details(empty_model):
    _many_elements(empty_model, 60)
    viewpoint = registry.get("application_structure")
    elements, relationships = selector.build_content(empty_model, viewpoint)
    pages = selector.split_pages(viewpoint, elements, relationships)
    assert len(pages) > 1
    assert pages[0].kind == "summary"
    assert len(pages[0].elements) == selector.MAX_ELEMENTS_PER_PAGE
    assert "more than the 25 that fit" in pages[0].note
    for page in pages[1:]:
        assert page.kind == "detail"
        assert len(page.elements) <= selector.MAX_ELEMENTS_PER_PAGE
        assert "Detail page" in page.note
    covered = set()
    for page in pages[1:]:
        covered.update(element.id for element in page.elements)
    assert covered == set(element.id for element in elements)


def test_page_names_are_unique_after_a_split(empty_model):
    _many_elements(empty_model, 60)
    viewpoint = registry.get("application_structure")
    elements, relationships = selector.build_content(empty_model, viewpoint)
    pages = selector.split_pages(viewpoint, elements, relationships)
    names = [page.name for page in pages]
    assert len(names) == len(set(names))


def test_the_split_is_deterministic(empty_model):
    _many_elements(empty_model, 60)
    viewpoint = registry.get("application_structure")
    elements, relationships = selector.build_content(empty_model, viewpoint)
    first = [[e.id for e in page.elements] for page in selector.split_pages(viewpoint, elements, relationships)]
    second = [[e.id for e in page.elements] for page in selector.split_pages(viewpoint, elements, relationships)]
    assert first == second


# --- layout ----------------------------------------------------------------


def _all_pages(model, questionnaire):
    pages, _, _ = selector.select(model, questionnaire)
    return pages


def test_layout_places_every_element_without_overlap(sample_model, questionnaire):
    for page in _all_pages(sample_model, questionnaire):
        placement = layout.lay_out(page)
        assert len(placement.positions) == len(page.elements)
        boxes = list(placement.positions.values())
        for index, box in enumerate(boxes):
            for other in boxes[index + 1 :]:
                assert not box.overlaps(other), page.name


def test_layout_keeps_everything_on_the_canvas(sample_model, questionnaire):
    for page in _all_pages(sample_model, questionnaire):
        placement = layout.lay_out(page)
        for box in placement.positions.values():
            assert box.x >= 0 and box.y >= 0
            assert box.right <= layout.PAGE_WIDTH
            assert box.bottom <= layout.MAX_CANVAS_HEIGHT


def test_layout_keeps_at_least_forty_pixels_between_elements(sample_model, questionnaire):
    for page in _all_pages(sample_model, questionnaire):
        placement = layout.lay_out(page)
        boxes = list(placement.positions.values())
        for index, box in enumerate(boxes):
            for other in boxes[index + 1 :]:
                horizontal = max(box.x - other.right, other.x - box.right)
                vertical = max(box.y - other.bottom, other.y - box.bottom)
                assert max(horizontal, vertical) >= 40, (page.name, box.as_tuple(), other.as_tuple())


def test_layout_is_deterministic(sample_model, questionnaire):
    for page in _all_pages(sample_model, questionnaire):
        first = dict((key, box.as_tuple()) for key, box in layout.lay_out(page).positions.items())
        second = dict((key, box.as_tuple()) for key, box in layout.lay_out(page).positions.items())
        assert first == second


def test_banded_layout_puts_layers_in_the_fixed_order(sample_model, questionnaire):
    page = [p for p in _all_pages(sample_model, questionnaire) if p.viewpoint_id == "layered"][0]
    placement = layout.lay_out(page)
    tops = {}
    for element in page.elements:
        box = placement.box_for(element.id)
        tops.setdefault(element.layer, box.y)
        tops[element.layer] = min(tops[element.layer], box.y)
    ordered = [layer for layer in layout.BAND_ORDER if layer in tops]
    values = [tops[layer] for layer in ordered]
    assert values == sorted(values)


def test_chain_layout_lays_the_sequence_left_to_right(sample_model, questionnaire):
    page = [p for p in _all_pages(sample_model, questionnaire) if p.viewpoint_id == "migration"][0]
    assert page.layout == "chain"
    placement = layout.lay_out(page)
    plateaus = [e for e in page.elements if e.type == "Plateau"]
    xs = [placement.box_for(element.id).x for element in plateaus]
    assert xs == sorted(xs)
    ys = set(placement.box_for(element.id).y for element in plateaus)
    assert len(ys) == 1  # three plateaus fit on one row


def test_chain_layout_falls_back_to_bands_with_nothing_to_chain(empty_model):
    _many_elements(empty_model, 3, "ValueStream")
    viewpoint = dict(registry.get("value_stream"))
    viewpoint["chain_types"] = []
    elements, relationships = selector.build_content(empty_model, viewpoint)
    page = selector.split_pages(viewpoint, elements, relationships)[0]
    placement = layout.lay_out(page)
    assert len(placement.positions) == 3


def test_an_unknown_layout_is_rejected(empty_model):
    _many_elements(empty_model, 2)
    viewpoint = dict(registry.get("application_structure"))
    viewpoint["layout"] = "spiral"
    elements, relationships = selector.build_content(empty_model, viewpoint)
    page = selector.split_pages(viewpoint, elements, relationships)[0]
    with pytest.raises(ValueError) as excinfo:
        layout.lay_out(page)
    assert "spiral" in str(excinfo.value)


def test_seven_columns_fit_across_the_page():
    assert layout.COLUMNS == 7
    right_edge = layout.MARGIN_X + (layout.COLUMNS - 1) * layout.PITCH_X + layout.BOX_WIDTH
    assert right_edge <= layout.PAGE_WIDTH
