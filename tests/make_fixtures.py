"""Regenerate the golden fixtures. Running this is a deliberate act.

    python tests/make_fixtures.py --write

The golden test compares the committed files byte for byte. If a change to the
writer, the layout, the styles or the summary is intended, run this, read the
diff, and commit it. If it was not intended, the test has just caught it.

Element ids are minted from a counter rather than uuid4 here, so the fixture is
reproducible. Nothing else about the pipeline is stubbed.
"""

import argparse
import datetime
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
REPO_ROOT = os.path.dirname(HERE)
sys.path.insert(0, REPO_ROOT)

FIXTURES = os.path.join(HERE, "fixtures")

FROZEN_INSTANT = datetime.datetime(2026, 3, 14, 9, 30, 0)
FIXED_SESSION_ID = "0123456789abcdef0123456789abcdef"

MODEL_PATH = os.path.join(FIXTURES, "sample_model.json")
DRAWIO_PATH = os.path.join(FIXTURES, "golden.drawio")
SUMMARY_PATH = os.path.join(FIXTURES, "golden.md")

# The Dutch build gets its own golden pair. The model is the same document -
# session data holds no prose - so any difference between the two files is
# purely the locale, which is exactly what the test is there to pin.
LOCALES = ("en", "nl")


def drawio_path(locale):
    return DRAWIO_PATH if locale == "en" else os.path.join(FIXTURES, "golden.%s.drawio" % locale)


def summary_path(locale):
    return SUMMARY_PATH if locale == "en" else os.path.join(FIXTURES, "golden.%s.md" % locale)


class _Counter(object):
    """Deterministic replacement for the uuid4 suffix used in element ids."""

    def __init__(self):
        self.value = 0

    def __call__(self):
        self.value += 1
        return "%08x" % self.value


def build_model(locale="en"):
    import json

    from app.config import LocalConfig
    from app.interview import questionnaire as questionnaire_module
    from app.model import schema
    from tests import sample_project

    original = schema._new_suffix
    schema._new_suffix = _Counter()
    try:
        config = LocalConfig(
            storage_root=os.path.join(REPO_ROOT, "data", "sessions"),
            clock=lambda: FROZEN_INSTANT,
            locale=locale,
        )
        questionnaire = questionnaire_module.load(locale)
        model = schema.ProjectModel.create(FIXED_SESSION_ID, config.now_iso())
        sample_project.apply_to(model, questionnaire, config)
    finally:
        schema._new_suffix = original
    return model, questionnaire, config


def build_outputs(model, questionnaire, config):
    from app.export import drawio, summaries
    from app.viewpoints import selector

    generated_at = config.now_iso()
    intake_step = questionnaire.step("intake").title
    pages, generated, skipped = selector.select(model, questionnaire, config.messages)
    xml = drawio.build_drawio(pages, model, config, generated_at, intake_step)
    summary = summaries.build_summary(
        pages, skipped, model, questionnaire, config, generated_at
    )
    model.generated = {
        "viewpoints": generated,
        "skipped": [
            {"viewpoint": entry["viewpoint"], "reason": entry["reason"]} for entry in skipped
        ],
    }
    return xml, summary


def write(path, text):
    with open(path, "w", encoding="utf-8", newline="\n") as handle:
        handle.write(text)
    return path


def main(argv=None):
    import json

    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--write",
        action="store_true",
        help="overwrite the committed fixtures; without it, nothing is written",
    )
    args = parser.parse_args(argv)

    outputs = []
    document = None
    for locale in LOCALES:
        model, questionnaire, config = build_model(locale)
        if locale == "en":
            # Serialised before exporting: `generated` records the result of an
            # export, not of the interview, and the fixture is the interview's
            # output. The Dutch run produces the same document.
            document = json.dumps(model.as_dict(), indent=2, ensure_ascii=False) + "\n"
        xml, summary = build_outputs(model, questionnaire, config)
        outputs.append((locale, xml, summary))

    if not args.write:
        print("Dry run. Nothing written. Pass --write to regenerate:")
        print("  %-28s %7d bytes" % ("sample_model.json", len(document)))
        for locale, xml, summary in outputs:
            print("  %-28s %7d bytes" % (os.path.basename(drawio_path(locale)), len(xml)))
            print("  %-28s %7d bytes" % (os.path.basename(summary_path(locale)), len(summary)))
        return 0

    os.makedirs(FIXTURES, exist_ok=True)
    files = [(MODEL_PATH, document)]
    for locale, xml, summary in outputs:
        files.append((drawio_path(locale), xml))
        files.append((summary_path(locale), summary))
    for path, text in files:
        write(path, text)
        print("wrote %s (%d bytes)" % (os.path.relpath(path, REPO_ROOT), len(text)))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
