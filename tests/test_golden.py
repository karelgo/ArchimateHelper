"""Golden file. SPEC.md section 15: byte-stable output for a fixed sample project.

A failure here is not necessarily a bug. It means the exported file changed. If
that was intended, run `python tests/make_fixtures.py --write`, read the diff,
and commit it. Regenerating is deliberate, never automatic.
"""

import difflib
import json
import os

import pytest

from app.export import drawio, summaries
from app.export.validator import validate_drawio
from app.model.schema import ProjectModel
from app.viewpoints import selector
from tests.make_fixtures import (
    DRAWIO_PATH,
    LOCALES,
    MODEL_PATH,
    SUMMARY_PATH,
    build_model,
    build_outputs,
    drawio_path,
    summary_path,
)

REGENERATE_HINT = (
    "\n\nIf this change was intended, run:\n"
    "    python tests/make_fixtures.py --write\n"
    "then read the diff before committing it."
)


def read(path):
    with open(path, "r", encoding="utf-8") as handle:
        return handle.read()


@pytest.fixture(scope="module")
def golden_model():
    document = json.loads(read(MODEL_PATH))
    return ProjectModel.from_dict(document)


def _render(golden_model, locale):
    from app.config import LocalConfig
    from app.interview import questionnaire as questionnaire_module
    from tests.make_fixtures import FROZEN_INSTANT

    config = LocalConfig(
        storage_root="./data/sessions", clock=lambda: FROZEN_INSTANT, locale=locale
    )
    questionnaire = questionnaire_module.load(locale)
    generated_at = config.now_iso()
    intake_step = questionnaire.step("intake").title
    pages, _, skipped = selector.select(golden_model, questionnaire, config.messages)
    xml = drawio.build_drawio(pages, golden_model, config, generated_at, intake_step)
    summary = summaries.build_summary(
        pages, skipped, golden_model, questionnaire, config, generated_at
    )
    return xml, summary, pages, skipped


@pytest.fixture(scope="module")
def golden_outputs(golden_model):
    return _render(golden_model, "en")


def _assert_same(actual, expected, label):
    if actual == expected:
        return
    diff = list(
        difflib.unified_diff(
            expected.splitlines(),
            actual.splitlines(),
            fromfile="committed " + label,
            tofile="generated " + label,
            lineterm="",
            n=1,
        )
    )
    pytest.fail(
        "%s differs from the committed golden file (%d diff lines):\n%s%s"
        % (label, len(diff), "\n".join(diff[:60]), REGENERATE_HINT)
    )


@pytest.mark.parametrize("locale", LOCALES)
def test_golden_drawio_is_byte_stable(golden_model, locale):
    xml, _, _, _ = _render(golden_model, locale)
    _assert_same(xml, read(drawio_path(locale)), os.path.basename(drawio_path(locale)))


@pytest.mark.parametrize("locale", LOCALES)
def test_golden_summary_is_byte_stable(golden_model, locale):
    _, summary, _, _ = _render(golden_model, locale)
    _assert_same(summary, read(summary_path(locale)), os.path.basename(summary_path(locale)))


@pytest.mark.parametrize("locale", LOCALES)
def test_both_locales_draw_the_same_shape(golden_model, locale):
    """Same pages, same elements, same edges; only the words differ."""
    xml, _, pages, _ = _render(golden_model, locale)
    english_xml, _, english_pages, _ = _render(golden_model, "en")
    assert [(p.viewpoint_id, len(p.elements), len(p.relationships)) for p in pages] == [
        (p.viewpoint_id, len(p.elements), len(p.relationships)) for p in english_pages
    ]
    assert xml.count("<object ") == english_xml.count("<object ")
    assert xml.count('archimateType="') == english_xml.count('archimateType="')


def test_generating_twice_gives_the_same_bytes(golden_model):
    from app.config import LocalConfig
    from app.interview import questionnaire as questionnaire_module
    from tests.make_fixtures import FROZEN_INSTANT

    config = LocalConfig(storage_root="./data/sessions", clock=lambda: FROZEN_INSTANT)
    questionnaire = questionnaire_module.load()
    outputs = []
    for _ in range(2):
        pages, _, skipped = selector.select(golden_model, questionnaire, config.messages)
        outputs.append(
            (
                drawio.build_drawio(pages, golden_model, config, config.now_iso()),
                summaries.build_summary(
                    pages, skipped, golden_model, questionnaire, config, config.now_iso()
                ),
            )
        )
    assert outputs[0] == outputs[1]


@pytest.mark.parametrize("locale", LOCALES)
def test_the_interview_rebuilds_the_committed_model_exactly(locale):
    """Driving the questionnaire again must reproduce the fixture, in any locale."""
    model, questionnaire, config = build_model(locale)
    assert model.as_dict() == json.loads(read(MODEL_PATH)), (
        "the interview no longer produces the committed sample model" + REGENERATE_HINT
    )


def test_the_golden_file_passes_the_validator(golden_outputs, golden_model):
    xml, _, pages, _ = golden_outputs
    validate_drawio(xml, pages, golden_model)


def test_the_golden_file_has_one_page_per_generated_view(golden_outputs):
    xml, _, pages, _ = golden_outputs
    assert xml.count("<diagram ") == len(pages)
    assert xml.count("</diagram>") == len(pages)


def test_the_golden_summary_covers_every_page(golden_outputs):
    _, summary, pages, skipped = golden_outputs
    for page in pages:
        assert "## %s" % page.name in summary, page.name
    assert "## Viewpoints that were not generated" in summary
    assert "## Assumption register" in summary
    assert "## Open questions" in summary


def test_the_golden_files_are_committed():
    paths = [MODEL_PATH]
    for locale in LOCALES:
        paths.extend([drawio_path(locale), summary_path(locale)])
    for path in paths:
        assert os.path.exists(path), path
        assert os.path.getsize(path) > 0, path


def test_make_fixtures_does_not_write_without_the_flag(monkeypatch):
    import tests.make_fixtures as make_fixtures

    written = []
    monkeypatch.setattr(make_fixtures, "write", lambda path, text: written.append(path))
    assert make_fixtures.main([]) == 0
    assert written == []
