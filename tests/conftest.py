"""Shared fixtures. The clock is frozen everywhere so output is comparable."""

import datetime
import os
import sys

import pytest

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from app.config import LocalConfig  # noqa: E402
from app.interview import questionnaire as questionnaire_module  # noqa: E402
from app.model.schema import ProjectModel  # noqa: E402

# Every test that produces a timestamp uses this instant. The golden files were
# generated with it; changing it means regenerating them on purpose.
FROZEN_INSTANT = datetime.datetime(2026, 3, 14, 9, 30, 0)
FIXED_SESSION_ID = "0123456789abcdef0123456789abcdef"


@pytest.fixture
def frozen_clock():
    return lambda: FROZEN_INSTANT


@pytest.fixture
def config(tmp_path, frozen_clock):
    return LocalConfig(
        storage_root=str(tmp_path / "sessions"),
        clock=frozen_clock,
    )


@pytest.fixture
def questionnaire():
    return questionnaire_module.load()


@pytest.fixture
def empty_model(config):
    return ProjectModel.create(FIXED_SESSION_ID, config.now_iso())


@pytest.fixture
def sample_model(config, questionnaire):
    from tests import sample_project

    model = ProjectModel.create(FIXED_SESSION_ID, config.now_iso())
    return sample_project.apply_to(model, questionnaire, config)


@pytest.fixture
def flask_app(config):
    from flask import Flask

    from app.registration import register

    app = Flask(__name__)
    app.config["TESTING"] = True
    register(app, config)
    return app


@pytest.fixture
def client(flask_app):
    return flask_app.test_client()
