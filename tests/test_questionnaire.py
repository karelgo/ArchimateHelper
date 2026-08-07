"""Questionnaire integrity. SPEC.md section 15, first bullet."""

import copy
import json

import pytest

from app.interview import questionnaire as qn
from app.model import element_types as et


def test_bank_loads_and_validates(questionnaire):
    assert questionnaire.steps
    assert questionnaire.schema_version == qn.BANK_SCHEMA_VERSION


def test_every_question_id_is_unique(questionnaire):
    ids = [question.id for question in questionnaire.all_questions()]
    assert len(ids) == len(set(ids))


def test_every_question_has_a_valid_type_and_a_why(questionnaire):
    for question in questionnaire.all_questions():
        assert question.type in qn.QUESTION_TYPES, question.id
        assert question.why.strip(), question.id
        assert question.prompt.strip(), question.id


def test_every_item_list_targets_a_real_element_type_or_collection(questionnaire):
    for question in questionnaire.all_questions():
        if question.type != "item_list":
            continue
        collection = question.maps_to.get("collection")
        assert question.element_type or collection, question.id
        if question.element_type:
            assert et.exists(question.element_type), question.id
        if collection:
            assert collection in qn.COLLECTIONS, question.id


def test_every_depends_on_points_at_a_real_question(questionnaire):
    known = set(question.id for question in questionnaire.all_questions())
    for question in questionnaire.all_questions():
        if question.depends_on:
            assert question.depends_on in known, question.id
            assert question.depends_on != question.id


def test_every_step_has_a_unique_index_and_a_title(questionnaire):
    indexes = [step.index for step in questionnaire.steps]
    assert len(indexes) == len(set(indexes))
    assert indexes == sorted(indexes)
    for step in questionnaire.steps:
        assert step.title.strip()


def test_every_layer_is_covered_by_exactly_one_step(questionnaire):
    covered = [step.layer for step in questionnaire.steps if step.layer]
    assert sorted(covered) == sorted(et.LAYERS)


def test_relationship_grids_live_in_the_relationship_step(questionnaire):
    for question in questionnaire.relationship_grids():
        assert question.step_id == qn.RELATIONSHIP_STEP_ID
        assert question.default_relationship
        assert question.resolved_source_types()
        assert question.resolved_target_types()


def test_intake_writes_only_into_known_project_fields(questionnaire):
    for question in questionnaire.step("intake").questions:
        field = question.maps_to.get("field")
        if field:
            assert field in qn.PROJECT_FIELDS, question.id


# --- the validator itself must reject bad banks ---------------------------


def _bank(questionnaire):
    return copy.deepcopy(questionnaire.raw)


def test_duplicate_question_id_is_rejected(questionnaire):
    raw = _bank(questionnaire)
    raw["steps"][1]["questions"][1]["id"] = raw["steps"][1]["questions"][0]["id"]
    with pytest.raises(qn.QuestionnaireError) as excinfo:
        qn.Questionnaire(raw)
    assert "duplicate question id" in str(excinfo.value)


def test_missing_why_is_rejected(questionnaire):
    raw = _bank(questionnaire)
    raw["steps"][1]["questions"][0]["why"] = ""
    with pytest.raises(qn.QuestionnaireError) as excinfo:
        qn.Questionnaire(raw)
    assert "'why' string" in str(excinfo.value)


def test_unknown_element_type_is_rejected(questionnaire):
    raw = _bank(questionnaire)
    raw["steps"][1]["questions"][0]["element_type"] = "NotAnArchiMateThing"
    with pytest.raises(qn.QuestionnaireError) as excinfo:
        qn.Questionnaire(raw)
    assert "NotAnArchiMateThing" in str(excinfo.value)


def test_dangling_depends_on_is_rejected(questionnaire):
    raw = _bank(questionnaire)
    raw["steps"][1]["questions"][0]["depends_on"] = "no_such_question"
    with pytest.raises(qn.QuestionnaireError) as excinfo:
        qn.Questionnaire(raw)
    assert "no_such_question" in str(excinfo.value)


def test_wrong_schema_version_is_rejected(questionnaire):
    raw = _bank(questionnaire)
    raw["schema_version"] = "9.9"
    with pytest.raises(qn.QuestionnaireError):
        qn.Questionnaire(raw)


def test_bank_is_valid_json_on_disk():
    with open(qn.QUESTIONS_PATH, "r", encoding="utf-8") as handle:
        json.load(handle)
