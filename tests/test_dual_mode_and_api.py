"""The dual-mode contract, the API surface, and the sparse-input paths."""

import json
import os
import subprocess
import sys

import pytest
from flask import Flask

from app.config import (
    AppConfig,
    ConfigError,
    DataikuConfig,
    LocalConfig,
    default_config,
    detect_environment,
)
from app.registration import register

REPO_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


# --- dual mode -------------------------------------------------------------


def test_register_attaches_routes_to_a_bare_flask_app(config):
    app = Flask(__name__)
    register(app, config)
    rules = sorted(str(rule) for rule in app.url_map.iter_rules())
    assert "/api/health" in rules
    assert all(rule.startswith("/api/") or rule.startswith("/static") for rule in rules)


def test_register_never_starts_a_server(config, monkeypatch):
    app = Flask(__name__)
    called = []
    monkeypatch.setattr(Flask, "run", lambda self, *a, **k: called.append(True))
    register(app, config)
    assert called == []


def test_register_twice_on_the_same_app_is_an_error(config):
    app = Flask(__name__)
    register(app, config)
    with pytest.raises(RuntimeError) as excinfo:
        register(app, config)
    assert "already been called" in str(excinfo.value)


def test_register_rejects_a_missing_app(config):
    with pytest.raises(ValueError):
        register(None, config)


def test_register_rejects_a_config_of_the_wrong_type():
    app = Flask(__name__)
    with pytest.raises(TypeError):
        register(app, {"storage_backend": "local"})


def test_nothing_but_the_dataiku_store_imports_dataiku():
    """SPEC.md section 5: only app/storage/dataiku_store.py may import dataiku."""
    offenders = []
    for directory, _, filenames in os.walk(os.path.join(REPO_ROOT, "app")):
        for filename in filenames:
            if not filename.endswith(".py"):
                continue
            path = os.path.join(directory, filename)
            with open(path, "r", encoding="utf-8") as handle:
                source = handle.read()
            if "import dataiku" not in source:
                continue
            relative = os.path.relpath(path, REPO_ROOT)
            if relative.replace(os.sep, "/") in (
                "app/storage/dataiku_store.py",
                "app/storage/dataiku_variables_store.py",  # the fallback adapter
                "app/config.py",  # detect_environment + the DSS secret lookup
            ):
                continue
            offenders.append(relative)
    assert offenders == []


def test_the_whole_package_imports_without_dataiku_present():
    """A subprocess proves it, rather than relying on this machine's state."""
    code = (
        "import sys, importlib\n"
        "sys.modules['dataiku'] = None\n"
        "import app.registration, app.routes, app.storage.dataiku_store\n"
        "import app.storage.dataiku_variables_store\n"
        "import app.export.drawio, app.viewpoints.selector\n"
        "print('ok')\n"
    )
    result = subprocess.run(
        [sys.executable, "-c", code], cwd=REPO_ROOT, capture_output=True, text=True
    )
    assert result.returncode == 0, result.stderr
    assert "ok" in result.stdout


def test_detect_environment_reports_local_here():
    assert detect_environment() == "local"
    assert isinstance(default_config(), LocalConfig)


def test_dataiku_config_defaults_to_the_managed_folder():
    config = DataikuConfig()
    assert config.storage_backend == "dataiku_folder"
    assert config.folder_name == "archimate_sessions"


def test_config_defaults_match_the_spec_table():
    config = LocalConfig(storage_root="./data/sessions")
    assert config.storage_backend == "local"
    assert config.max_elements_per_layer == 40
    assert config.max_label_chars == 120
    assert config.max_request_bytes == 1000000
    assert config.llm_assist_enabled is False


def test_config_reads_environment_variables(monkeypatch):
    monkeypatch.setenv("ARCHIMATE_MAX_LABEL_CHARS", "42")
    monkeypatch.setenv("ARCHIMATE_FOLDER_NAME", "other_folder")
    config = DataikuConfig()
    assert config.max_label_chars == 42
    assert config.folder_name == "other_folder"


def test_config_fails_fast_on_a_bad_environment_variable(monkeypatch):
    monkeypatch.setenv("ARCHIMATE_MAX_LABEL_CHARS", "not-a-number")
    with pytest.raises(ConfigError):
        LocalConfig()


def test_dataiku_backend_snippet_never_creates_an_app_or_runs_one():
    with open(os.path.join(REPO_ROOT, "dataiku_backend.py"), "r", encoding="utf-8") as handle:
        lines = handle.read().splitlines()
    # Comments explain the rule; the code has to obey it.
    code = "\n".join(line for line in lines if not line.strip().startswith("#"))
    assert "register(app, DataikuConfig())" in code
    assert "Flask(" not in code
    assert "app.run(" not in code


def test_llm_assist_is_off_by_default(config):
    from app.llm.base import LlmUnavailable, NoOpLlmAssist, build_assist

    assist = build_assist(config)
    assert isinstance(assist, NoOpLlmAssist)
    assert assist.available() is False
    assert assist.describe()["enabled"] is False
    with pytest.raises(LlmUnavailable):
        assist.suggest_element_names(None, "", None)


def test_turning_the_assist_on_without_an_endpoint_fails_fast(config):
    with pytest.raises(ConfigError) as excinfo:
        LocalConfig(storage_root=config.storage_root, llm_assist_enabled=True)
    assert "ARCHIMATE_LLM_ENDPOINT" in str(excinfo.value)


# --- the API ---------------------------------------------------------------


def test_health(client):
    payload = client.get("/api/health").get_json()
    assert payload["ok"] is True
    assert payload["viewpoints"] >= 17
    assert payload["config"]["environment"] == "local"


def test_questionnaire_route_returns_the_bank_and_the_catalogue(client):
    payload = client.get("/api/questionnaire").get_json()
    assert payload["questionnaire"]["steps"]
    assert payload["element_types"]
    assert [row["value"] for row in payload["statuses"]] == [
        "as-is", "to-be", "new", "changed", "removed"
    ]
    assert payload["locale"] == "en"
    assert payload["ui"]["app.title"]


def _new_session(client):
    response = client.post("/api/session", json={})
    assert response.status_code == 201
    return response.get_json()["session_id"]


def test_full_interview_through_the_api(client):
    from tests import sample_project

    session_id = _new_session(client)
    for question_id, value in sample_project.ANSWERS:
        response = client.post(
            "/api/session/%s/answer" % session_id,
            json={"question_id": question_id, "value": value},
        )
        assert response.status_code == 200, (question_id, response.get_json())

    model = client.get("/api/session/%s" % session_id).get_json()["model"]
    by_name = {}
    for element in model["elements"]:
        by_name.setdefault(element["name"], element["id"])

    for question_id, pairs in sample_project.RELATIONSHIPS:
        payload = []
        for pair in pairs:
            entry = {"source": by_name[pair[0]], "target": by_name[pair[1]]}
            if len(pair) > 2:
                entry["access_mode"] = pair[2]
            payload.append(entry)
        response = client.post(
            "/api/session/%s/answer" % session_id,
            json={"question_id": question_id, "value": payload},
        )
        assert response.status_code == 200, (question_id, response.get_json())

    generated = client.post("/api/session/%s/generate" % session_id, json={}).get_json()
    assert generated["skipped"] == []
    assert len(generated["viewpoints"]) >= 17

    export = client.get("/api/session/%s/export" % session_id).get_json()
    assert export["drawio"].startswith("<?xml")
    assert export["summary_md"].startswith("# Claims platform renewal")
    assert export["filename"].endswith(".drawio")
    assert json.loads(export["model_json"])["session_id"] == session_id

    raw = client.get("/api/session/%s/export.drawio" % session_id)
    assert raw.status_code == 200
    assert raw.mimetype == "application/xml"
    assert "attachment" in raw.headers["Content-Disposition"]

    markdown = client.get("/api/session/%s/export.md" % session_id)
    assert markdown.status_code == 200
    assert markdown.data.decode("utf-8").startswith("# Claims platform renewal")


def test_session_survives_a_restart(client, flask_app, config):
    session_id = _new_session(client)
    client.post(
        "/api/session/%s/answer" % session_id,
        json={"question_id": "project_name", "value": "Persisted"},
    )
    fresh_app = Flask(__name__)
    register(fresh_app, LocalConfig(storage_root=config.storage_root, clock=config.clock))
    payload = fresh_app.test_client().get("/api/session/%s" % session_id).get_json()
    assert payload["state"]["project"]["name"] == "Persisted"


def test_concurrent_autosaves_do_not_lose_answers(flask_app):
    """Two fields edited at once used to clobber each other.

    Each answer is a load-modify-save on the same session document, so without
    a per-session lock the second request reads the document before the first
    has written it and the first answer disappears.
    """
    import threading

    session_id = _new_session(flask_app.test_client())
    answers = [
        ("project_name", "Concurrent project"),
        ("project_purpose", "Prove the lock works."),
        ("project_scope_in", "Everything"),
        ("project_scope_out", "Nothing"),
        ("project_horizon", "now (0-6 months)"),
    ]
    errors = []
    barrier = threading.Barrier(len(answers))

    def post(question_id, value):
        try:
            barrier.wait(timeout=5)
            response = flask_app.test_client().post(
                "/api/session/%s/answer" % session_id,
                json={"question_id": question_id, "value": value},
            )
            if response.status_code != 200:
                errors.append((question_id, response.status_code))
        except Exception as exc:  # pragma: no cover - only on a real failure
            errors.append((question_id, repr(exc)))

    threads = [threading.Thread(target=post, args=pair) for pair in answers]
    for thread in threads:
        thread.start()
    for thread in threads:
        thread.join(timeout=10)

    assert errors == []
    stored = flask_app.test_client().get("/api/session/%s" % session_id).get_json()["model"]
    for question_id, value in answers:
        assert stored["answers"][question_id] == value, question_id
    assert stored["project"]["name"] == "Concurrent project"


def test_sessions_can_be_listed(client):
    session_id = _new_session(client)
    client.post(
        "/api/session/%s/answer" % session_id,
        json={"question_id": "project_name", "value": "Listed project"},
    )
    rows = client.get("/api/sessions").get_json()["sessions"]
    assert any(row["session_id"] == session_id and row["name"] == "Listed project" for row in rows)


def test_a_model_can_be_exported_and_re_imported(client):
    from tests import sample_project

    session_id = _new_session(client)
    for question_id, value in sample_project.ANSWERS[:8]:
        client.post(
            "/api/session/%s/answer" % session_id,
            json={"question_id": question_id, "value": value},
        )
    document = client.get("/api/session/%s" % session_id).get_json()["model"]

    other = _new_session(client)
    response = client.post("/api/session/%s/import" % other, json={"model": document})
    assert response.status_code == 200
    restored = client.get("/api/session/%s" % other).get_json()["model"]
    assert restored["project"]["name"] == document["project"]["name"]
    assert restored["session_id"] == other


def test_importing_an_incompatible_schema_is_refused(client):
    session_id = _new_session(client)
    response = client.post(
        "/api/session/%s/import" % session_id,
        json={"model": {"schema_version": "0.1", "session_id": session_id}},
    )
    assert response.status_code == 409
    assert "Refusing to guess" in response.get_json()["error"]


# --- errors and safety -----------------------------------------------------


@pytest.mark.parametrize(
    "bad", ["..%2f..%2fetc%2fpasswd", "not-a-session", "0" * 31, "A" * 32]
)
def test_bad_session_ids_are_rejected_by_every_route(client, bad):
    for path in (
        "/api/session/%s",
        "/api/session/%s/export",
        "/api/session/%s/export.drawio",
        "/api/session/%s/model.json",
    ):
        response = client.get(path % bad)
        assert response.status_code in (400, 404), (path, bad, response.status_code)


def test_an_unknown_session_is_a_clean_404(client):
    response = client.get("/api/session/%s" % ("f" * 32))
    assert response.status_code == 404
    assert "No session" in response.get_json()["error"]


def test_an_unknown_question_is_a_clean_404(client):
    session_id = _new_session(client)
    response = client.post(
        "/api/session/%s/answer" % session_id,
        json={"question_id": "no_such_question", "value": "x"},
    )
    assert response.status_code == 404


def test_a_bad_answer_payload_is_a_clean_422(client):
    session_id = _new_session(client)
    response = client.post(
        "/api/session/%s/answer" % session_id,
        json={"question_id": "project_horizon", "value": "next century"},
    )
    assert response.status_code == 422
    assert "not one of the options" in response.get_json()["error"]


def test_an_oversized_request_is_refused(client, flask_app):
    session_id = _new_session(client)
    limit = flask_app.extensions["archimate"].config.max_request_bytes
    huge = [{"name": "x" * 100} for _ in range(limit // 50)]
    response = client.post(
        "/api/session/%s/answer" % session_id,
        json={"question_id": "mot_goals", "value": huge},
    )
    assert response.status_code == 413


def test_a_missing_body_is_a_clean_400(client):
    session_id = _new_session(client)
    response = client.post(
        "/api/session/%s/answer" % session_id, data="", content_type="application/json"
    )
    assert response.status_code == 400


# --- empty and sparse inputs ----------------------------------------------


def test_only_step_zero_answered_produces_no_pages_and_no_exception(client):
    session_id = _new_session(client)
    client.post(
        "/api/session/%s/answer" % session_id,
        json={"question_id": "project_name", "value": "Barely started"},
    )
    generated = client.post("/api/session/%s/generate" % session_id, json={}).get_json()
    assert generated["viewpoints"] == []
    assert len(generated["skipped"]) >= 17

    export = client.get("/api/session/%s/export" % session_id).get_json()
    assert export["drawio"].startswith("<?xml")
    assert "Nothing to draw yet" in export["drawio"]
    assert "No viewpoint could be generated" in export["summary_md"]


def test_a_completely_empty_session_still_exports(client):
    session_id = _new_session(client)
    export = client.get("/api/session/%s/export" % session_id).get_json()
    assert "Nothing generated" in export["drawio"]
    assert export["summary_md"].startswith("# (unnamed project)")


def test_a_layer_left_out_of_scope_is_skipped_end_to_end(client):
    session_id = _new_session(client)
    client.post(
        "/api/session/%s/answer" % session_id,
        json={"question_id": "layers_in_scope", "value": ["business"]},
    )
    state = client.get("/api/session/%s" % session_id).get_json()["state"]
    visible = dict((step["id"], step["visible"]) for step in state["steps"])
    assert visible["business"] is True
    assert visible["technology"] is False

    response = client.get("/api/session/%s/step/technology" % session_id)
    assert response.status_code == 200
    assert response.get_json()["step"]["visible"] is False


def test_an_empty_layer_answer_does_not_crash(client):
    session_id = _new_session(client)
    for question_id in ("app_components", "bus_processes", "tech_nodes"):
        response = client.post(
            "/api/session/%s/answer" % session_id,
            json={"question_id": question_id, "value": []},
        )
        assert response.status_code == 200
    generated = client.post("/api/session/%s/generate" % session_id, json={}).get_json()
    assert generated["viewpoints"] == []


# --- local entry point -----------------------------------------------------


def test_run_local_serves_the_front_end(monkeypatch, tmp_path):
    monkeypatch.setenv("ARCHIMATE_STORAGE_ROOT", str(tmp_path))
    import run_local

    app = run_local.create_app(LocalConfig(storage_root=str(tmp_path)))
    client = app.test_client()

    index = client.get("/")
    assert index.status_code == 200
    body = index.data.decode("utf-8")
    assert "<!doctype html>" in body.lower()
    assert "{{BODY}}" not in body
    # Exactly once: a placeholder that also appeared in a comment used to be
    # substituted twice, which broke out of the comment and leaked its tail
    # onto the page.
    assert body.count('id="am-app"') == 1
    assert "the contents of frontend/body.html" not in body
    assert body.count("-->") == body.count("<!--")

    assert client.get("/frontend/app.css").status_code == 200
    assert client.get("/frontend/app.js").status_code == 200
    assert client.get("/frontend/../run_local.py").status_code in (400, 404)
    assert client.get("/api/health").get_json()["ok"] is True
