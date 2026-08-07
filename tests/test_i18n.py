"""Two languages, one code path.

The properties that matter are structural: the catalogues carry the same keys,
the two question banks carry the same questions, and a session document holds no
prose from either language so it moves between them unchanged.
"""

import json
import os
import re

import pytest

from app.config import ConfigError, LocalConfig
from app.i18n import DEFAULT_LOCALE, LOCALES, MissingMessage, available, load
from app.interview import questionnaire as qn
from app.model import element_types as et
from app.model import relationships as rel
from app.viewpoints import registry

REPO_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PLACEHOLDER = re.compile(r"\{(\w+)\}")


def catalogue(locale):
    with open(os.path.join(REPO_ROOT, "app", "i18n", "%s.json" % locale), "r", encoding="utf-8") as h:
        return json.load(h)


# --- the catalogues --------------------------------------------------------


def test_both_locales_are_available():
    assert set(LOCALES) == {"en", "nl"}
    assert DEFAULT_LOCALE == "en"
    assert [row["locale"] for row in available()] == ["en", "nl"]


def test_every_catalogue_has_exactly_the_same_keys():
    keys = dict((locale, set(catalogue(locale))) for locale in LOCALES)
    reference = keys[DEFAULT_LOCALE]
    for locale, present in keys.items():
        assert present == reference, (
            locale,
            sorted(reference - present),
            sorted(present - reference),
        )


# English needs no verb where Dutch does ("er is/zijn ... vastgelegd"), so these
# two are legitimately empty in the English catalogue.
DELIBERATELY_EMPTY = {
    "selector.reason.partial_verb_one",
    "selector.reason.partial_verb_many",
}


def test_no_message_is_empty():
    for locale in LOCALES:
        for key, value in catalogue(locale).items():
            if key in DELIBERATELY_EMPTY:
                continue
            assert value not in ("", [], None), (locale, key)


def test_placeholders_match_between_locales():
    """A {name} in one language must exist in the other, or formatting breaks."""
    reference = catalogue(DEFAULT_LOCALE)
    for locale in LOCALES:
        if locale == DEFAULT_LOCALE:
            continue
        other = catalogue(locale)
        for key, value in reference.items():
            if not isinstance(value, str):
                continue
            expected = set(PLACEHOLDER.findall(value))
            actual = set(PLACEHOLDER.findall(other[key]))
            # A translation may legitimately drop a placeholder it does not need
            # (Dutch adds a verb where English has none), never invent one.
            assert actual <= expected | {"verb"}, (locale, key, actual - expected)


def test_the_dutch_catalogue_is_actually_dutch():
    """A spot check that the file was translated, not copied."""
    english, dutch = catalogue("en"), catalogue("nl")
    same = [
        key
        for key, value in english.items()
        if isinstance(value, str) and dutch[key] == value and len(value) > 25
    ]
    # A handful of identical strings is fine ("In scope:" is the same word).
    assert len(same) < 10, same


def test_every_element_type_layer_and_relationship_has_a_label():
    for locale in LOCALES:
        messages = load(locale)
        for key in et.ELEMENT_TYPES:
            assert messages.t("element.%s.label" % key)
            assert messages.t("element.%s.plain" % key)
        for layer in et.LAYERS:
            assert messages.t("layer.%s" % layer)
        for name in rel.RELATIONSHIP_STRENGTH:
            assert messages.t("relationship.%s" % name)
        for status in et.STATUSES:
            assert messages.t("status.%s" % status)
        for value in et.CRITICALITIES:
            assert messages.t("criticality.%s" % value)
        for value in et.CONFIDENCES:
            assert messages.t("confidence.%s" % value)


def test_every_viewpoint_and_clause_noun_is_translated():
    for locale in LOCALES:
        messages = load(locale)
        for viewpoint in registry.all_viewpoints():
            merged = registry.localized(viewpoint, messages)
            assert merged["name"] and merged["purpose"] and merged["prose"]
            assert merged["stakeholders"]
            for clause in viewpoint["required"]:
                assert messages.t("noun.%s.one" % clause["noun"])
                assert messages.t("noun.%s.many" % clause["noun"])


def test_an_unknown_key_raises_rather_than_degrading():
    with pytest.raises(MissingMessage):
        load("en").t("no.such.key")


def test_an_unknown_locale_is_refused():
    with pytest.raises(ValueError):
        load("fr")
    with pytest.raises(ConfigError):
        LocalConfig(locale="fr")


# --- the question banks ----------------------------------------------------


def test_every_locale_has_a_question_bank():
    for locale in LOCALES:
        assert os.path.exists(qn.bank_path(locale)), locale
        assert qn.load(locale).all_questions()


def test_the_banks_are_structurally_identical():
    """Only the prose may differ. Everything that affects the model must not."""
    banks = dict((locale, qn.load(locale)) for locale in LOCALES)
    reference = banks[DEFAULT_LOCALE]

    for locale, bank in banks.items():
        assert [s.id for s in bank.steps] == [s.id for s in reference.steps], locale
        assert [s.index for s in bank.steps] == [s.index for s in reference.steps], locale
        assert [s.layer for s in bank.steps] == [s.layer for s in reference.steps], locale
        assert sorted(bank.by_id) == sorted(reference.by_id), locale

        for question_id, expected in reference.by_id.items():
            actual = bank.by_id[question_id]
            for field in (
                "type", "element_type", "depends_on", "required", "maps_to",
                "fields", "ordered", "source_types", "target_types",
                "source_layers", "target_layers", "default_relationship",
                "access_modes", "step_id",
            ):
                assert getattr(actual, field) == getattr(expected, field), (
                    locale, question_id, field,
                )
            assert [o["value"] for o in actual.normalised_options()] == [
                o["value"] for o in expected.normalised_options()
            ], (locale, question_id)


def test_every_bank_is_translated_not_copied():
    english = qn.load("en")
    dutch = qn.load("nl")
    identical = [
        qid
        for qid, question in english.by_id.items()
        if dutch.by_id[qid].prompt == question.prompt
    ]
    assert identical == [], identical


# --- a session is locale-independent ---------------------------------------


def test_a_session_written_in_one_locale_opens_in_the_other():
    """The property that makes this one product rather than two.

    build_model freezes the id generator, so the only thing that could differ
    between the two runs is content - and there must be none.
    """
    from tests.make_fixtures import build_model

    documents = {}
    for locale in LOCALES:
        model, _, _ = build_model(locale)
        documents[locale] = model.as_dict()

    # Same answers in either language produce identical session documents.
    assert documents["nl"] == documents["en"]

    # And the document contains no prose from either catalogue.
    blob = json.dumps(documents["en"], ensure_ascii=False)
    for locale in LOCALES:
        for key, value in catalogue(locale).items():
            if isinstance(value, str) and len(value) > 30 and "{" not in value:
                assert value not in blob, (locale, key)


def test_the_model_is_generated_identically_in_both_locales():
    """Same elements, same relationships, same viewpoints; only the words differ."""
    from app.viewpoints import selector
    from tests.make_fixtures import build_model

    results = {}
    for locale in LOCALES:
        model, bank, config = build_model(locale)
        pages, generated, skipped = selector.select(model, bank, config.messages)
        results[locale] = {
            "generated": generated,
            "pages": [(p.viewpoint_id, len(p.elements), len(p.relationships)) for p in pages],
            "skipped": [s["viewpoint"] for s in skipped],
        }
    assert results["nl"] == results["en"]


# --- the running application ----------------------------------------------


@pytest.fixture
def dutch_client(tmp_path, frozen_clock):
    from flask import Flask

    from app.registration import register

    app = Flask(__name__)
    app.config["TESTING"] = True
    register(
        app,
        LocalConfig(storage_root=str(tmp_path / "nl"), clock=frozen_clock, locale="nl"),
    )
    return app.test_client()


def test_the_dutch_app_serves_dutch(dutch_client):
    health = dutch_client.get("/api/health").get_json()
    assert health["config"]["locale"] == "nl"

    payload = dutch_client.get("/api/questionnaire").get_json()
    assert payload["locale"] == "nl"
    assert payload["questionnaire"]["steps"][0]["title"] == "Jouw project"
    assert payload["ui"]["app.title"] == "ArchiMate Gezichtspunt-interviewer"
    assert payload["ui"]["step.next"] == "Volgende"
    titles = [v["name"] for v in payload["viewpoints"]]
    assert "Applicatiegebruik" in titles
    assert "Application Usage" not in titles


def test_a_dutch_interview_produces_a_dutch_summary(dutch_client):
    from tests import sample_project

    session_id = dutch_client.post("/api/session", json={}).get_json()["session_id"]
    for question_id, value in sample_project.ANSWERS:
        response = dutch_client.post(
            "/api/session/%s/answer" % session_id,
            json={"question_id": question_id, "value": value},
        )
        assert response.status_code == 200, question_id

    export = dutch_client.get("/api/session/%s/export" % session_id).get_json()
    summary = export["summary_md"]
    assert "## Wat is vastgelegd" in summary
    assert "## Gegenereerde gezichtspunten" in summary
    assert "## Aannameregister" in summary
    assert "## Openstaande vragen" in summary
    assert "Er is nergens een taalmodel gebruikt." in summary
    # No English section headings leaked through.
    for english in ("## What was captured", "## Open questions", "## Assumption register"):
        assert english not in summary

    drawio = export["drawio"]
    assert "Legenda" in drawio
    assert "Motivatie" in drawio
    # The ArchiMate type tag stays canonical in every locale; see decisions.md.
    assert "&#171;ApplicationComponent&#187;" in drawio or "«ApplicationComponent»" in drawio


def test_a_dutch_answer_error_is_in_dutch(dutch_client):
    session_id = dutch_client.post("/api/session", json={}).get_json()["session_id"]
    response = dutch_client.post(
        "/api/session/%s/answer" % session_id,
        json={"question_id": "project_horizon", "value": "ooit"},
    )
    assert response.status_code == 422
    assert "is geen van de opties" in response.get_json()["error"]


def test_the_front_end_hardcodes_no_user_facing_english():
    """app.js must go through t(); a bare English sentence would not translate."""
    with open(os.path.join(REPO_ROOT, "frontend", "app.js"), "r", encoding="utf-8") as handle:
        source = handle.read()
    # Strip comments line by line; a regex over the whole file swallows code.
    source = "\n".join(
        line for line in source.splitlines() if not line.strip().startswith(("//", "*", "/*"))
    )
    # Scan literals in order so the matches alternate correctly; a naive
    # ".*" pattern happily matches the code *between* two strings.
    literals = [
        match[1:-1]
        for match in re.findall(r'"(?:[^"\\\n]|\\.)*"', source)
        if len(match) > 26
    ]
    allowed_prefixes = ("/api/", "application/", "text/", "archimate-interviewer")

    def is_css_classes(text):
        return all(token.startswith("am-") for token in text.split())

    suspects = [
        text
        for text in literals
        if " " in text.strip()
        and not text.startswith(allowed_prefixes)
        and not is_css_classes(text)
    ]
    assert suspects == [], suspects
