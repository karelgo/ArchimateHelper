"""The model assist.

No test here opens a socket: the HTTP transport is injected. What is being
checked is the contract that keeps the rest of the product honest — the assist
proposes, a person disposes, and nothing it says reaches the model on its own.
"""

import json
import os

import pytest

from app.config import ConfigError, LocalConfig
from app.llm.base import LlmUnavailable, NoOpLlmAssist, build_assist
from app.llm.foundry import FoundryLlmAssist

REPO_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


class FakeTransport(object):
    """Records what would have been sent and replays a canned reply."""

    def __init__(self, reply=None, raises=None):
        self.reply = reply
        self.raises = raises
        self.calls = []

    def post_json(self, url, headers, payload):
        self.calls.append({"url": url, "headers": headers, "payload": payload})
        if self.raises:
            raise self.raises
        return self.reply


def responses_reply(items):
    return {
        "status": "completed",
        "output": [
            {
                "type": "message",
                "content": [{"type": "output_text", "text": json.dumps({"items": items})}],
            }
        ],
    }


@pytest.fixture
def llm_config(tmp_path, frozen_clock, monkeypatch):
    monkeypatch.setenv("ARCHIMATE_LLM_API_KEY", "test-key-not-a-real-one")
    return LocalConfig(
        storage_root=str(tmp_path / "sessions"),
        clock=frozen_clock,
        llm_assist_enabled=True,
        llm_endpoint="https://example-foundry.services.ai.azure.com/openai/v1",
        llm_deployment="gpt-5.4-nano",
    )


@pytest.fixture
def stakeholder_question(questionnaire):
    return questionnaire.question("mot_stakeholders")


# --- configuration ---------------------------------------------------------


def test_assist_is_off_unless_explicitly_enabled(config):
    assert config.llm_assist_enabled is False
    assert isinstance(build_assist(config), NoOpLlmAssist)


def test_enabling_without_an_endpoint_fails_fast(tmp_path):
    with pytest.raises(ConfigError) as excinfo:
        LocalConfig(storage_root=str(tmp_path), llm_assist_enabled=True)
    assert "ARCHIMATE_LLM_ENDPOINT" in str(excinfo.value)


def test_a_plain_http_endpoint_is_refused(tmp_path):
    with pytest.raises(ConfigError) as excinfo:
        LocalConfig(
            storage_root=str(tmp_path),
            llm_assist_enabled=True,
            llm_endpoint="http://insecure.example.com/openai/v1",
            llm_deployment="x",
        )
    assert "https://" in str(excinfo.value)


def test_an_unknown_api_style_is_refused(tmp_path):
    with pytest.raises(ConfigError):
        LocalConfig(
            storage_root=str(tmp_path),
            llm_assist_enabled=True,
            llm_endpoint="https://x.example.com/openai/v1",
            llm_deployment="x",
            llm_api_style="carrier-pigeon",
        )


def test_the_api_key_is_never_in_the_config_description(llm_config):
    described = json.dumps(llm_config.describe())
    assert "test-key-not-a-real-one" not in described
    assert "llm_endpoint" in described
    assert not hasattr(llm_config, "llm_api_key")


def test_the_api_key_is_never_in_the_health_route(llm_config, monkeypatch):
    from flask import Flask

    from app.registration import register

    app = Flask(__name__)
    register(app, llm_config)
    payload = app.test_client().get("/api/health").data.decode("utf-8")
    assert "test-key-not-a-real-one" not in payload


def test_a_missing_key_makes_the_assist_unavailable_rather_than_crashing(
    tmp_path, frozen_clock, monkeypatch, stakeholder_question, empty_model
):
    monkeypatch.delenv("ARCHIMATE_LLM_API_KEY", raising=False)
    config = LocalConfig(
        storage_root=str(tmp_path),
        clock=frozen_clock,
        llm_assist_enabled=True,
        llm_endpoint="https://x.example.com/openai/v1",
        llm_deployment="x",
    )
    assist = build_assist(config, transport=FakeTransport())
    assert assist.available() is False
    assert assist.describe()["ready"] is False
    with pytest.raises(LlmUnavailable) as excinfo:
        assist.suggest_element_names(stakeholder_question, "brief", empty_model)
    assert "ARCHIMATE_LLM_API_KEY" in str(excinfo.value)


# --- the request -----------------------------------------------------------


def test_it_calls_the_responses_endpoint_with_bearer_auth(
    llm_config, stakeholder_question, empty_model
):
    transport = FakeTransport(responses_reply([{"name": "Head of claims", "description": "Owns it."}]))
    assist = FoundryLlmAssist(llm_config, transport=transport)
    assist.suggest_element_names(stakeholder_question, "We are replacing the claims engine.", empty_model)

    call = transport.calls[0]
    assert call["url"] == "https://example-foundry.services.ai.azure.com/openai/v1/responses"
    assert call["headers"]["Authorization"] == "Bearer test-key-not-a-real-one"
    assert call["payload"]["model"] == "gpt-5.4-nano"
    # Strict structured output, so a malformed reply is the endpoint's problem.
    assert call["payload"]["text"]["format"]["strict"] is True
    assert call["payload"]["text"]["format"]["type"] == "json_schema"


def test_the_classic_azure_surface_is_also_supported(
    tmp_path, frozen_clock, stakeholder_question, empty_model, monkeypatch
):
    monkeypatch.setenv("ARCHIMATE_LLM_API_KEY", "k")
    config = LocalConfig(
        storage_root=str(tmp_path),
        clock=frozen_clock,
        llm_assist_enabled=True,
        llm_endpoint="https://x.openai.azure.com",
        llm_deployment="gpt-4o",
        llm_api_style="chat_completions",
        llm_api_version="2024-10-21",
    )
    reply = {"choices": [{"message": {"content": json.dumps({"items": []})}}]}
    transport = FakeTransport(reply)
    FoundryLlmAssist(config, transport=transport).suggest_element_names(
        stakeholder_question, "brief", empty_model
    )
    call = transport.calls[0]
    assert call["url"] == (
        "https://x.openai.azure.com/openai/deployments/gpt-4o/chat/completions"
        "?api-version=2024-10-21"
    )
    assert call["headers"]["api-key"] == "k"
    assert "Authorization" not in call["headers"]


def test_the_prompt_names_the_element_type_and_what_is_already_captured(
    llm_config, questionnaire, sample_model
):
    transport = FakeTransport(responses_reply([]))
    question = questionnaire.question("mot_stakeholders")
    FoundryLlmAssist(llm_config, transport=transport).suggest_element_names(
        question, "a brief", sample_model
    )
    sent = transport.calls[0]["payload"]["input"]
    assert "Stakeholder" in sent
    assert "Head of claims" in sent  # already captured, must not be repeated


def test_an_oversized_brief_is_truncated_before_it_leaves(
    llm_config, stakeholder_question, empty_model
):
    from app.llm.foundry import MAX_BRIEF_CHARS

    transport = FakeTransport(responses_reply([]))
    FoundryLlmAssist(llm_config, transport=transport).suggest_element_names(
        stakeholder_question, "x" * (MAX_BRIEF_CHARS * 3), empty_model
    )
    assert len(transport.calls[0]["payload"]["input"]) < MAX_BRIEF_CHARS * 2


def test_an_empty_brief_is_refused_without_calling_out(
    llm_config, stakeholder_question, empty_model
):
    transport = FakeTransport(responses_reply([]))
    assist = FoundryLlmAssist(llm_config, transport=transport)
    with pytest.raises(LlmUnavailable):
        assist.suggest_element_names(stakeholder_question, "   ", empty_model)
    assert transport.calls == []


# --- the reply -------------------------------------------------------------


def test_suggestions_are_tidied_deduplicated_and_capped(
    llm_config, stakeholder_question, empty_model
):
    items = [{"name": "Head  of\n claims", "description": " Owns it. "}]
    items += [{"name": "Person %d" % i, "description": "d"} for i in range(40)]
    items += [{"name": "head of claims", "description": "dupe"}]
    assist = FoundryLlmAssist(llm_config, transport=FakeTransport(responses_reply(items)))
    out = assist.suggest_element_names(stakeholder_question, "brief", empty_model)

    assert len(out) == llm_config.llm_max_suggestions
    assert out[0]["name"] == "Head of claims"
    names = [s["name"].lower() for s in out]
    assert len(names) == len(set(names))


def test_names_already_captured_are_dropped(llm_config, questionnaire, sample_model):
    reply = responses_reply(
        [{"name": "Head of claims", "description": "dupe"}, {"name": "Fresh one", "description": "d"}]
    )
    question = questionnaire.question("mot_stakeholders")
    out = FoundryLlmAssist(llm_config, transport=FakeTransport(reply)).suggest_element_names(
        question, "brief", sample_model
    )
    assert [s["name"] for s in out] == ["Fresh one"]


def test_long_names_are_truncated_to_the_label_limit(
    llm_config, stakeholder_question, empty_model
):
    reply = responses_reply([{"name": "y" * 500, "description": "d"}])
    out = FoundryLlmAssist(llm_config, transport=FakeTransport(reply)).suggest_element_names(
        stakeholder_question, "brief", empty_model
    )
    assert len(out[0]["name"]) == llm_config.max_label_chars


@pytest.mark.parametrize(
    "reply",
    [
        {"status": "completed", "output": []},
        {"status": "incomplete", "incomplete_details": {"reason": "max_output_tokens"}},
        {"status": "completed", "output": [{"type": "message", "content": [{"type": "output_text", "text": "not json"}]}]},
        {"status": "completed", "output": [{"type": "message", "content": [{"type": "output_text", "text": "{\"wrong\": 1}"}]}]},
        {"status": "completed", "output": [{"type": "message", "content": [{"type": "refusal", "refusal": "no"}]}]},
    ],
)
def test_every_bad_reply_degrades_to_unavailable(
    llm_config, stakeholder_question, empty_model, reply
):
    assist = FoundryLlmAssist(llm_config, transport=FakeTransport(reply))
    with pytest.raises(LlmUnavailable):
        assist.suggest_element_names(stakeholder_question, "brief", empty_model)


def test_a_transport_failure_degrades_to_unavailable(
    llm_config, stakeholder_question, empty_model
):
    transport = FakeTransport(raises=LlmUnavailable("Could not reach the model endpoint."))
    assist = FoundryLlmAssist(llm_config, transport=transport)
    with pytest.raises(LlmUnavailable):
        assist.suggest_element_names(stakeholder_question, "brief", empty_model)


def test_error_detail_never_echoes_a_credential():
    from app.llm.foundry import _safe_detail

    cleaned = _safe_detail('{"error":"bad api-key: sk-abc123secret"}')
    assert "sk-abc123secret" not in cleaned
    assert "[redacted]" in cleaned


# --- the route -------------------------------------------------------------


def _client(config):
    from flask import Flask

    from app.registration import register

    app = Flask(__name__)
    app.config["TESTING"] = True
    register(app, config)
    return app


def test_the_route_is_unavailable_when_the_assist_is_off(client):
    session_id = client.post("/api/session", json={}).get_json()["session_id"]
    response = client.post(
        "/api/session/%s/suggest" % session_id,
        json={"question_id": "mot_stakeholders", "brief": "anything"},
    )
    assert response.status_code == 503
    assert "switched off" in response.get_json()["error"]


def test_the_route_returns_suggestions_without_touching_the_session(llm_config):
    app = _client(llm_config)
    app.extensions["archimate"].llm_assist = FoundryLlmAssist(
        llm_config,
        transport=FakeTransport(responses_reply([{"name": "Head of claims", "description": "Owns it."}])),
    )
    client = app.test_client()
    session_id = client.post("/api/session", json={}).get_json()["session_id"]
    before = client.get("/api/session/%s" % session_id).get_json()["model"]

    response = client.post(
        "/api/session/%s/suggest" % session_id,
        json={"question_id": "mot_stakeholders", "brief": "We are replacing the claims engine."},
    )
    assert response.status_code == 200
    payload = response.get_json()
    assert payload["suggestions"] == [{"name": "Head of claims", "description": "Owns it."}]
    assert payload["element_type"] == "Stakeholder"

    after = client.get("/api/session/%s" % session_id).get_json()["model"]
    assert after["elements"] == before["elements"] == []
    assert after["answers"] == before["answers"]


def test_the_route_refuses_a_question_that_is_not_an_item_list(llm_config):
    app = _client(llm_config)
    app.extensions["archimate"].llm_assist = FoundryLlmAssist(
        llm_config, transport=FakeTransport(responses_reply([]))
    )
    client = app.test_client()
    session_id = client.post("/api/session", json={}).get_json()["session_id"]
    for question_id in ("project_name", "rel_app_supports_process"):
        response = client.post(
            "/api/session/%s/suggest" % session_id,
            json={"question_id": question_id, "brief": "b"},
        )
        assert response.status_code == 422, question_id


def test_an_accepted_suggestion_is_recorded_as_suggested(llm_config):
    app = _client(llm_config)
    client = app.test_client()
    session_id = client.post("/api/session", json={}).get_json()["session_id"]
    client.post(
        "/api/session/%s/answer" % session_id,
        json={
            "question_id": "mot_stakeholders",
            "value": [
                {"name": "Head of claims", "confidence": "suggested"},
                {"name": "Typed by a person", "confidence": "stated"},
            ],
        },
    )
    model = client.get("/api/session/%s" % session_id).get_json()["model"]
    confidence = dict((e["name"], e["confidence"]) for e in model["elements"])
    assert confidence["Head of claims"] == "suggested"
    assert confidence["Typed by a person"] == "stated"


def test_the_summary_names_what_came_from_the_model(config, questionnaire, sample_model):
    from app.export import summaries
    from app.viewpoints import selector

    sample_model.elements[0].confidence = "suggested"
    pages, _, skipped = selector.select(sample_model, questionnaire)
    text = summaries.build_summary(pages, skipped, sample_model, questionnaire, config)

    assert "## Elements accepted from a model suggestion" in text
    assert sample_model.elements[0].name in text
    assert "originally proposed by a language model" in text


def test_the_summary_says_so_when_no_model_was_used(config, questionnaire, sample_model):
    from app.export import summaries
    from app.viewpoints import selector

    pages, _, skipped = selector.select(sample_model, questionnaire)
    text = summaries.build_summary(pages, skipped, sample_model, questionnaire, config)
    assert "No language model was used at any point." in text
    assert "## Elements accepted from a model suggestion" not in text


# --- the offline guarantee -------------------------------------------------


def test_only_the_foundry_module_can_open_a_socket():
    """SPEC.md section 3: the default path must work fully offline."""
    offenders = []
    for root, dirs, files in os.walk(os.path.join(REPO_ROOT, "app")):
        dirs[:] = [d for d in dirs if d != "__pycache__"]
        for filename in files:
            if not filename.endswith(".py"):
                continue
            path = os.path.join(root, filename)
            with open(path, "r", encoding="utf-8") as handle:
                source = handle.read()
            for marker in ("import urllib", "import socket", "http.client", "import requests"):
                if marker in source:
                    relative = os.path.relpath(path, REPO_ROOT).replace(os.sep, "/")
                    if relative != "app/llm/foundry.py":
                        offenders.append((relative, marker))
    assert offenders == []


def test_with_the_assist_off_the_network_module_is_never_imported(config):
    """build_assist must not import foundry (and so urllib) when the flag is off."""
    import subprocess
    import sys

    code = (
        "import sys\n"
        "from app.config import LocalConfig\n"
        "from app.llm.base import build_assist\n"
        "build_assist(LocalConfig(storage_root='./data/sessions'))\n"
        "assert 'app.llm.foundry' not in sys.modules, 'foundry was imported'\n"
        "assert 'urllib.request' not in sys.modules, 'urllib.request was imported'\n"
        "print('offline')\n"
    )
    result = subprocess.run(
        [sys.executable, "-c", code], cwd=REPO_ROOT, capture_output=True, text=True
    )
    assert result.returncode == 0, result.stderr
    assert "offline" in result.stdout
