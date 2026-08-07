"""Step sequencing, skip logic and the answer-to-model mapping."""

import pytest

from app.interview import engine
from app.model import element_types as et
from app.model import relationships as rel


def answer(model, questionnaire, config, question_id, value):
    return engine.apply_answer(model, questionnaire, question_id, value, config)


# --- project intake --------------------------------------------------------


def test_intake_writes_into_the_project_block(empty_model, questionnaire, config):
    answer(empty_model, questionnaire, config, "project_name", "  Claims renewal  ")
    assert empty_model.project.name == "Claims renewal"

    answer(empty_model, questionnaire, config, "project_audience", ["business owner", "supplier"])
    assert empty_model.project.audience == ["business owner", "supplier"]


def test_layers_in_scope_is_normalised_to_catalogue_order(empty_model, questionnaire, config):
    answer(
        empty_model, questionnaire, config, "layers_in_scope",
        ["technology", "motivation"],
    )
    assert empty_model.layers_in_scope == ["motivation", "technology"]


def test_assumptions_become_the_assumption_register(empty_model, questionnaire, config):
    answer(
        empty_model, questionnaire, config, "project_assumptions",
        [{"name": "Support ends in December", "owner": "Vendor", "description": "Confirm in writing"}],
    )
    assert len(empty_model.assumptions) == 1
    assert empty_model.assumptions[0].text == "Support ends in December"
    assert empty_model.assumptions[0].verify_by == "Confirm in writing"


def test_a_choice_outside_the_options_is_rejected(empty_model, questionnaire, config):
    with pytest.raises(engine.EngineError):
        answer(empty_model, questionnaire, config, "project_horizon", "whenever")
    with pytest.raises(engine.EngineError):
        answer(empty_model, questionnaire, config, "project_audience", ["the moon"])


def test_wrong_payload_shape_is_rejected(empty_model, questionnaire, config):
    with pytest.raises(engine.EngineError):
        answer(empty_model, questionnaire, config, "project_name", ["a list"])
    with pytest.raises(engine.EngineError):
        answer(empty_model, questionnaire, config, "mot_goals", "not a list")
    with pytest.raises(engine.EngineError):
        answer(empty_model, questionnaire, config, "mot_goals", ["not an object"])


# --- item lists ------------------------------------------------------------


def test_item_list_creates_elements_of_the_right_type(empty_model, questionnaire, config):
    answer(
        empty_model, questionnaire, config, "app_components",
        [
            {"name": "Claims platform", "status": "new", "owner": "IT"},
            {"name": "Payment hub", "status": "as-is"},
        ],
    )
    assert [e.name for e in empty_model.elements] == ["Claims platform", "Payment hub"]
    assert all(e.type == "ApplicationComponent" for e in empty_model.elements)
    assert all(e.layer == "application" for e in empty_model.elements)
    assert empty_model.elements[0].status == "new"
    assert empty_model.elements[0].source == "answer:app_components"


def test_blank_rows_are_dropped_not_stored(empty_model, questionnaire, config):
    answer(
        empty_model, questionnaire, config, "mot_goals",
        [{"name": "Real goal"}, {"name": "   "}, {"name": ""}],
    )
    assert len(empty_model.elements) == 1


def test_re_answering_reuses_ids_so_relationships_survive(empty_model, questionnaire, config):
    answer(empty_model, questionnaire, config, "app_components", [{"name": "Claims platform"}])
    answer(empty_model, questionnaire, config, "bus_processes", [{"name": "Assess claim"}])
    component = empty_model.elements_of_type("ApplicationComponent")[0]
    process = empty_model.elements_of_type("BusinessProcess")[0]
    answer(
        empty_model, questionnaire, config, "rel_app_supports_process",
        [{"source": component.id, "target": process.id}],
    )
    assert len(empty_model.relationships) == 1

    # Add a second component; the first keeps its id and the link survives.
    answer(
        empty_model, questionnaire, config, "app_components",
        [{"name": "Claims platform"}, {"name": "Payment hub"}],
    )
    assert empty_model.elements_of_type("ApplicationComponent")[0].id == component.id
    assert len(empty_model.relationships) == 1


def test_removing_an_item_prunes_its_relationships(empty_model, questionnaire, config):
    answer(empty_model, questionnaire, config, "app_components", [{"name": "Claims platform"}])
    answer(empty_model, questionnaire, config, "bus_processes", [{"name": "Assess claim"}])
    component = empty_model.elements_of_type("ApplicationComponent")[0]
    process = empty_model.elements_of_type("BusinessProcess")[0]
    answer(
        empty_model, questionnaire, config, "rel_app_supports_process",
        [{"source": component.id, "target": process.id}],
    )
    answer(empty_model, questionnaire, config, "app_components", [])
    assert empty_model.elements_of_type("ApplicationComponent") == []
    assert empty_model.relationships == []


def test_long_names_are_truncated_to_the_configured_limit(empty_model, questionnaire, config):
    long_name = "x" * (config.max_label_chars + 50)
    answer(empty_model, questionnaire, config, "mot_goals", [{"name": long_name}])
    assert len(empty_model.elements[0].name) == config.max_label_chars
    assert empty_model.elements[0].name.endswith("…")


def test_element_order_follows_the_question_bank(sample_model, questionnaire):
    order = [
        "answer:%s" % question.id for question in questionnaire.item_list_questions()
    ]
    seen = [element.source for element in sample_model.elements]
    positions = [order.index(source) for source in seen if source in order]
    assert positions == sorted(positions)


# --- skip logic ------------------------------------------------------------


def test_a_layer_out_of_scope_hides_its_whole_step(empty_model, questionnaire, config):
    answer(empty_model, questionnaire, config, "layers_in_scope", ["motivation"])
    states = dict(
        (state["id"], state) for state in engine.all_step_states(empty_model, questionnaire)
    )
    assert states["motivation"]["visible"] is True
    assert states["application"]["visible"] is False
    assert "out of scope" in states["application"]["skipped_reason"]
    assert states["intake"]["visible"] is True
    assert states["review"]["visible"] is True


def test_a_follow_up_appears_only_after_its_parent_has_items(empty_model, questionnaire, config):
    follow_up = questionnaire.question("mot_outcomes")
    assert engine.question_is_visible(empty_model, questionnaire, follow_up) is False
    answer(empty_model, questionnaire, config, "mot_goals", [{"name": "A goal"}])
    assert engine.question_is_visible(empty_model, questionnaire, follow_up) is True
    answer(empty_model, questionnaire, config, "mot_goals", [])
    assert engine.question_is_visible(empty_model, questionnaire, follow_up) is False


def test_a_grid_appears_only_when_both_sides_have_elements(empty_model, questionnaire, config):
    grid = questionnaire.question("rel_app_supports_process")
    assert engine.question_is_visible(empty_model, questionnaire, grid) is False
    answer(empty_model, questionnaire, config, "app_components", [{"name": "Claims platform"}])
    assert engine.question_is_visible(empty_model, questionnaire, grid) is False
    answer(empty_model, questionnaire, config, "bus_processes", [{"name": "Assess claim"}])
    assert engine.question_is_visible(empty_model, questionnaire, grid) is True


def test_a_self_referential_grid_needs_two_elements(empty_model, questionnaire, config):
    grid = questionnaire.question("rel_plateau_sequence")
    answer(empty_model, questionnaire, config, "impl_plateaus", [{"name": "Today"}])
    assert engine.question_is_visible(empty_model, questionnaire, grid) is False
    answer(
        empty_model, questionnaire, config, "impl_plateaus",
        [{"name": "Today"}, {"name": "Target"}],
    )
    assert engine.question_is_visible(empty_model, questionnaire, grid) is True


def test_an_empty_layer_is_a_valid_answer(empty_model, questionnaire, config):
    for question in questionnaire.step("application").questions:
        if question.type == "item_list":
            answer(empty_model, questionnaire, config, question.id, [])
    states = engine.all_step_states(empty_model, questionnaire)
    application = [state for state in states if state["id"] == "application"][0]
    assert application["visible"] is True
    assert application["element_count"] == 0
    assert application["complete"] is True  # nothing in this step is required


# --- relationship grids ----------------------------------------------------


def test_a_grid_writes_the_strongest_legal_relationship(empty_model, questionnaire, config):
    answer(empty_model, questionnaire, config, "str_capabilities", [{"name": "Claims assessment"}])
    answer(empty_model, questionnaire, config, "str_resources", [{"name": "Assessor team"}])
    capability = empty_model.elements_of_type("Capability")[0]
    resource = empty_model.elements_of_type("Resource")[0]
    answer(
        empty_model, questionnaire, config, "rel_capability_realized",
        [{"source": resource.id, "target": capability.id}],
    )
    written = empty_model.relationships[0]
    # The grid says "realization", but a resource is assigned to a capability.
    assert written.type == "assignment"
    assert written.legality == rel.LEGALITY_EXACT


def test_an_illegal_forced_relationship_becomes_a_flagged_association(
    empty_model, questionnaire, config
):
    answer(empty_model, questionnaire, config, "app_components", [{"name": "Claims platform"}])
    answer(empty_model, questionnaire, config, "bus_processes", [{"name": "Assess claim"}])
    component = empty_model.elements_of_type("ApplicationComponent")[0]
    process = empty_model.elements_of_type("BusinessProcess")[0]
    answer(
        empty_model, questionnaire, config, "rel_app_supports_process",
        [{"source": component.id, "target": process.id, "type": "composition"}],
    )
    written = empty_model.relationships[0]
    assert written.type == "association"
    assert written.legality == rel.LEGALITY_FALLBACK


def test_access_mode_is_recorded_as_the_edge_label(empty_model, questionnaire, config):
    answer(empty_model, questionnaire, config, "app_components", [{"name": "Claims platform"}])
    answer(empty_model, questionnaire, config, "app_data_objects", [{"name": "Claim record"}])
    component = empty_model.elements_of_type("ApplicationComponent")[0]
    data = empty_model.elements_of_type("DataObject")[0]
    answer(
        empty_model, questionnaire, config, "rel_app_accesses_data",
        [{"source": component.id, "target": data.id, "access_mode": "readwrite"}],
    )
    written = empty_model.relationships[0]
    assert written.type == "access"
    assert written.label == "read/write"


def test_a_self_link_is_rejected(empty_model, questionnaire, config):
    answer(empty_model, questionnaire, config, "impl_plateaus", [{"name": "Today"}])
    plateau = empty_model.elements_of_type("Plateau")[0]
    with pytest.raises(engine.EngineError):
        answer(
            empty_model, questionnaire, config, "rel_plateau_sequence",
            [{"source": plateau.id, "target": plateau.id}],
        )


def test_grid_answers_naming_unknown_elements_are_ignored(empty_model, questionnaire, config):
    answer(empty_model, questionnaire, config, "impl_plateaus", [{"name": "Today"}, {"name": "Target"}])
    plateau = empty_model.elements_of_type("Plateau")[0]
    answer(
        empty_model, questionnaire, config, "rel_plateau_sequence",
        [{"source": plateau.id, "target": "el-notreal"}],
    )
    assert empty_model.relationships == []


def test_pair_options_only_offer_legal_relationships(sample_model, questionnaire):
    step = questionnaire.step("relationships")
    payload = engine.visible_question_payload(sample_model, questionnaire, step)
    assert payload
    for question in payload:
        for key, options in question["pair_options"].items():
            source_type, target_type = key.split(">")
            legal = rel.allowed_relationships(source_type, target_type)
            assert options["allowed"] == legal
            assert options["default"] in legal


# --- review edits ----------------------------------------------------------


def test_review_edits_survive_re_answering_the_question(empty_model, questionnaire, config):
    answer(empty_model, questionnaire, config, "app_components", [{"name": "Claims platfrom"}])
    element = empty_model.elements[0]
    engine.element_edits(empty_model, [{"id": element.id, "name": "Claims platform"}], config)
    assert empty_model.elements[0].name == "Claims platform"
    assert empty_model.answers["app_components"][0]["name"] == "Claims platform"

    # Re-running the sync must not resurrect the typo.
    engine.apply_answer(
        empty_model, questionnaire, "app_components",
        empty_model.answers["app_components"], config,
    )
    assert empty_model.elements[0].name == "Claims platform"


def test_review_edits_reject_an_empty_name(empty_model, questionnaire, config):
    answer(empty_model, questionnaire, config, "app_components", [{"name": "Claims platform"}])
    element = empty_model.elements[0]
    with pytest.raises(engine.EngineError):
        engine.element_edits(empty_model, [{"id": element.id, "name": "   "}], config)


def test_review_edits_reject_an_unknown_element(empty_model, config):
    with pytest.raises(engine.EngineError):
        engine.element_edits(empty_model, [{"id": "el-nope", "name": "x"}], config)


# --- reporting -------------------------------------------------------------


def test_model_overview_counts_by_layer(sample_model, questionnaire):
    overview = engine.model_overview(sample_model, questionnaire)
    assert overview["elements"] == len(sample_model.elements)
    assert overview["relationships"] == len(sample_model.relationships)
    layers = dict((row["layer"], row["count"]) for row in overview["layers"])
    for layer in et.LAYERS:
        assert layers[layer] == len(sample_model.elements_in_layer(layer))


def test_open_questions_lists_only_unanswered_visible_optional_questions(
    empty_model, questionnaire, config
):
    answer(empty_model, questionnaire, config, "project_name", "Test")
    open_ids = [item["question_id"] for item in engine.open_questions(empty_model, questionnaire)]
    assert "project_name" not in open_ids
    assert "mot_goals" in open_ids
    # mot_outcomes depends on mot_goals and is not visible yet.
    assert "mot_outcomes" not in open_ids
