"""Every backend route, on a single Blueprint, all under /api/.

The front end never hardcodes the prefix: it asks backendUrl() for it, which is
getWebAppBackendUrl() inside DSS and the identity function locally.
"""

import json
import re

from flask import Blueprint, Response, current_app, jsonify, request

from .config import is_valid_session_id
from .export import drawio, summaries
from .export.validator import ValidationError
from .interview import engine
from . import i18n
from .interview.questionnaire import QuestionnaireError
from .llm.base import LlmUnavailable
from .model import element_types as et
from .model import relationships as rel
from .model import validation
from .model.schema import ProjectModel, SchemaVersionError, new_session_id
from .storage.base import SessionNotFound, StorageError, UnsafeSessionId
from .viewpoints import registry, selector

api = Blueprint("archimate_api", __name__)

_SLUG_STRIP = re.compile(r"[^a-z0-9]+")


class ApiError(Exception):
    def __init__(self, message, status=400, detail=None):
        Exception.__init__(self, message)
        self.message = message
        self.status = status
        self.detail = detail


def services():
    try:
        return current_app.extensions["archimate"]
    except KeyError:
        raise ApiError(
            "The ArchiMate services are not attached to this Flask app. "
            "Call app.registration.register(app, config) first.",
            status=500,
        )


# --------------------------------------------------------------------------
# Helpers
# --------------------------------------------------------------------------


def _json_body():
    bundle = services()
    length = request.content_length or 0
    if length > bundle.config.max_request_bytes:
        raise ApiError(
            bundle.config.messages.t(
                "route.error.too_big", size=length, limit=bundle.config.max_request_bytes
            ),
            status=413,
        )
    body = request.get_json(silent=True)
    if body is None:
        raise ApiError(bundle.config.messages.t("route.error.expected_json"))
    if not isinstance(body, dict):
        raise ApiError(
            bundle.config.messages.t("route.error.not_object", type=type(body).__name__)
        )
    return body


def _require_session_id(session_id):
    if not is_valid_session_id(session_id):
        raise ApiError(
            services().config.messages.t("route.error.bad_session_id", value=session_id),
            status=400,
        )
    return session_id


def _load(session_id):
    bundle = services()
    _require_session_id(session_id)
    try:
        document = bundle.store.load(session_id)
    except SessionNotFound:
        raise ApiError(
            bundle.config.messages.t("route.error.no_session", id=session_id), status=404
        )
    except StorageError as exc:
        raise ApiError(str(exc), status=500)
    try:
        return ProjectModel.from_dict(document)
    except SchemaVersionError as exc:
        raise ApiError(str(exc), status=409)


def _save(model):
    bundle = services()
    try:
        bundle.store.save(model.session_id, model.as_dict())
    except StorageError as exc:
        raise ApiError(str(exc), status=500)
    return model


def _state(model):
    """The payload the front end needs after any change."""
    bundle = services()
    return {
        "session_id": model.session_id,
        "project": model.project.as_dict(),
        "layers_in_scope": model.layers_in_scope,
        "steps": engine.all_step_states(model, bundle.questionnaire, bundle.config.messages),
        "overview": engine.model_overview(model, bundle.questionnaire),
        "generated": model.generated,
    }


def _slug(text, fallback="project"):
    slug = _SLUG_STRIP.sub("-", (text or "").lower()).strip("-")
    return slug[:48] or fallback


def _filename_stem(model, generated_at):
    date_part = generated_at.split("T")[0].replace("-", "")
    return "archimate-%s-%s" % (_slug(model.project.name), date_part)


def _generate(model):
    """Run selection, layout, export and validation. Returns a payload dict."""
    bundle = services()
    problems = validation.errors_only(
        validation.validate_model(model, bundle.config)
    )
    if problems:
        raise ApiError(
            bundle.config.messages.t(
                "route.error.cannot_export", problems=validation.describe(problems)
            ),
            status=422,
        )

    generated_at = bundle.config.now_iso()
    messages = bundle.config.messages
    intake_step = bundle.questionnaire.step("intake").title
    pages, generated_ids, skipped = selector.select(
        model, bundle.questionnaire, messages
    )
    try:
        if pages:
            xml = drawio.build_drawio(
                pages, model, bundle.config, generated_at, intake_step
            )
        else:
            xml = drawio.empty_drawio(model, bundle.config, generated_at)
    except ValidationError as exc:
        raise ApiError(
            "The diagram failed its own self-check and was not returned. %s" % exc,
            status=500,
            detail=exc.failures,
        )
    summary_md = summaries.build_summary(
        pages, skipped, model, bundle.questionnaire, bundle.config, generated_at
    )

    model.generated = {
        "viewpoints": generated_ids,
        "skipped": [{"viewpoint": s["viewpoint"], "reason": s["reason"]} for s in skipped],
    }
    model.project.updated = generated_at
    _save(model)

    stem = _filename_stem(model, generated_at)
    return {
        "generated_at": generated_at,
        "filename": "%s.drawio" % stem,
        "summary_filename": "%s.md" % stem,
        "model_filename": "%s.json" % stem,
        "drawio": xml,
        "summary_md": summary_md,
        "pages": [page.as_dict() for page in pages],
        "skipped": skipped,
        "viewpoints": [
            {
                "id": page.viewpoint_id,
                "name": page.name,
                "purpose": page.viewpoint["purpose"],
                "stakeholders": page.viewpoint["stakeholders"],
                "prose": page.viewpoint["prose"],
                "note": page.note,
                "elements": [
                    {
                        "id": element.id,
                        "type": element.type,
                        "type_label": bundle.config.messages.t("element.%s.label" % element.type),
                        "name": element.name,
                        "status": element.status,
                        "owner": element.owner,
                    }
                    for element in page.elements
                ],
                "relationships": _relationship_rows(page, model),
            }
            for page in pages
        ],
        "open_questions": engine.open_questions(model, bundle.questionnaire),
    }


def _relationship_rows(page, model):
    by_id = dict((e.id, e) for e in model.elements)
    rows = []
    for relationship in page.relationships:
        source = by_id.get(relationship.source)
        target = by_id.get(relationship.target)
        rows.append(
            {
                "from": source.name if source else relationship.source,
                "to": target.name if target else relationship.target,
                "type": relationship.type,
                "label": services().config.messages.t("relationship.%s" % relationship.type),
                "note": relationship.label,
                "legality": relationship.legality,
            }
        )
    return rows


# --------------------------------------------------------------------------
# Routes
# --------------------------------------------------------------------------


@api.route("/api/health", methods=["GET"])
def health():
    bundle = services()
    return jsonify(
        {
            "ok": True,
            "service": "archimate-interviewer",
            "config": bundle.config.describe(),
            "questions": len(bundle.questionnaire.all_questions()),
            "viewpoints": len(registry.all_viewpoints()),
            "element_types": len(et.ELEMENT_TYPES),
            "legality_pairs": rel.table_size(),
        }
    )


@api.route("/api/questionnaire", methods=["GET"])
def questionnaire_route():
    bundle = services()
    m = bundle.config.messages
    return jsonify(
        {
            "questionnaire": bundle.questionnaire.as_dict(),
            "element_types": [
                dict(
                    row,
                    label=m.t("element.%s.label" % row["key"]),
                    plain_name=m.t("element.%s.plain" % row["key"]),
                )
                for row in et.catalogue_as_dicts()
            ],
            "layers": [
                {
                    "key": layer,
                    "label": m.t("layer.%s" % layer),
                    "fill": et.LAYER_COLOURS[layer]["fill"],
                    "stroke": et.LAYER_COLOURS[layer]["stroke"],
                }
                for layer in et.LAYERS
            ],
            "statuses": [
                {"value": v, "label": m.t("status.%s" % v)} for v in et.STATUSES
            ],
            "criticalities": [
                {"value": v, "label": m.t("criticality.%s" % v)} for v in et.CRITICALITIES
            ],
            "relationship_labels": dict(
                (name, m.t("relationship.%s" % name)) for name in rel.RELATIONSHIP_STRENGTH
            ),
            "confidences": list(et.CONFIDENCES),
            "llm_assist": services().llm_assist.describe(),
            "viewpoints": [
                {
                    "id": viewpoint["id"],
                    "name": m.t("viewpoint.%s.name" % viewpoint["id"]),
                    "purpose": m.t("viewpoint.%s.purpose" % viewpoint["id"]),
                    "stakeholders": m.list("viewpoint.%s.stakeholders" % viewpoint["id"]),
                }
                for viewpoint in registry.all_viewpoints()
            ],
            "locale": bundle.config.locale,
            "locales": i18n.available(),
            "ui": m.prefixed("ui."),
        }
    )


@api.route("/api/sessions", methods=["GET"])
def list_sessions():
    bundle = services()
    try:
        return jsonify({"sessions": bundle.store.list_sessions()})
    except StorageError as exc:
        raise ApiError(str(exc), status=500)


@api.route("/api/session", methods=["POST"])
def create_session():
    bundle = services()
    session_id = new_session_id()
    model = ProjectModel.create(session_id, bundle.config.now_iso())
    try:
        bundle.store.create(session_id, model.as_dict())
    except StorageError as exc:
        raise ApiError(str(exc), status=500)
    return jsonify({"session_id": session_id, "state": _state(model)}), 201


@api.route("/api/session/<session_id>", methods=["GET"])
def get_session(session_id):
    model = _load(session_id)
    return jsonify({"state": _state(model), "model": model.as_dict()})


@api.route("/api/session/<session_id>/step/<step_id>", methods=["GET"])
def get_step(session_id, step_id):
    bundle = services()
    model = _load(session_id)
    try:
        step = bundle.questionnaire.step(step_id)
    except QuestionnaireError as exc:
        raise ApiError(str(exc), status=404)
    return jsonify(
        {
            "step": engine.step_state(model, bundle.questionnaire, step, bundle.config.messages),
            "questions": engine.visible_question_payload(
                model, bundle.questionnaire, step, bundle.config.messages
            ),
            "elements": [
                {
                    "id": element.id,
                    "type": element.type,
                    "type_label": bundle.config.messages.t("element.%s.label" % element.type),
                    "layer": element.layer,
                    "name": element.name,
                    "status": element.status,
                    "owner": element.owner,
                    "description": element.description,
                    "criticality": element.criticality,
                    "cost_build": element.cost_build,
                    "cost_run": element.cost_run,
                    "source": element.source,
                }
                for element in model.elements
            ],
        }
    )


@api.route("/api/session/<session_id>/answer", methods=["POST"])
def answer(session_id):
    bundle = services()
    body = _json_body()
    question_id = body.get("question_id")
    if not question_id:
        raise ApiError(bundle.config.messages.t("route.error.no_question_id"))
    _require_session_id(session_id)
    # Load, apply and save under one lock: autosave fires several of these at
    # once and an interleaved read would lose whichever answer landed first.
    with bundle.lock_for(session_id):
        model = _load(session_id)
        try:
            engine.apply_answer(
                model, bundle.questionnaire, question_id, body.get("value"), bundle.config
            )
        except QuestionnaireError as exc:
            raise ApiError(str(exc), status=404)
        except engine.EngineError as exc:
            raise ApiError(str(exc), status=422)
        _save(model)
        return jsonify({"ok": True, "state": _state(model)})


@api.route("/api/session/<session_id>/elements", methods=["POST"])
def edit_elements(session_id):
    bundle = services()
    body = _json_body()
    _require_session_id(session_id)
    with bundle.lock_for(session_id):
        model = _load(session_id)
        try:
            changed = engine.element_edits(model, body.get("edits"), bundle.config)
        except engine.EngineError as exc:
            raise ApiError(str(exc), status=422)
        _save(model)
        return jsonify({"ok": True, "changed": changed, "state": _state(model)})


@api.route("/api/session/<session_id>/import", methods=["POST"])
def import_model(session_id):
    body = _json_body()
    document = body.get("model")
    if not isinstance(document, dict):
        raise ApiError("Expected the session document under a 'model' key.")
    _require_session_id(session_id)
    document["session_id"] = session_id
    try:
        model = ProjectModel.from_dict(document)
    except SchemaVersionError as exc:
        raise ApiError(str(exc), status=409)
    except (KeyError, TypeError) as exc:
        raise ApiError("That does not look like a session document: %s" % exc)
    _save(model)
    return jsonify({"ok": True, "state": _state(model)})


@api.route("/api/session/<session_id>/connect", methods=["GET"])
def connect(session_id):
    """The relationship step, pivoted to one source element at a time.

    Read-only. Answers are still written through /answer keyed by grid question
    id, so the stored document, the legality rules and the export are untouched.
    """
    bundle = services()
    model = _load(session_id)
    step = bundle.questionnaire.step("relationships")
    return jsonify(
        {
            "step": engine.step_state(
                model, bundle.questionnaire, step, bundle.config.messages
            ),
            "subjects": engine.connect_subjects(
                model, bundle.questionnaire, bundle.config.messages
            ),
        }
    )


@api.route("/api/session/<session_id>/suggest", methods=["POST"])
def suggest(session_id):
    """Propose candidate items for one item_list question.

    Read-only by design. Nothing here writes to the session: the suggestions go
    back to the browser, the user ticks the ones that are right, and those enter
    the model through the ordinary /answer route marked as suggested. That is
    what keeps the exported files a deterministic function of the answers.
    """
    bundle = services()
    body = _json_body()
    question_id = body.get("question_id")
    if not question_id:
        raise ApiError(bundle.config.messages.t("route.error.no_suggest_question"))
    model = _load(session_id)
    try:
        question = bundle.questionnaire.question(question_id)
    except QuestionnaireError as exc:
        raise ApiError(str(exc), status=404)
    if question.type != "item_list" or not question.element_type:
        raise ApiError(
            bundle.config.messages.t("route.error.not_item_list", question=question_id),
            status=422,
        )
    try:
        suggestions = bundle.llm_assist.suggest_element_names(
            question, body.get("brief"), model
        )
    except LlmUnavailable as exc:
        # Not an error in the interview's terms: the user carries on by typing.
        raise ApiError(str(exc), status=503)
    return jsonify(
        {
            "ok": True,
            "question_id": question_id,
            "element_type": question.element_type,
            "element_type_label": bundle.config.messages.t("element.%s.label" % question.element_type),
            "suggestions": suggestions,
            "note": bundle.config.messages.t("route.suggest.note"),
        }
    )


@api.route("/api/session/<session_id>/generate", methods=["POST"])
def generate(session_id):
    model = _load(session_id)
    payload = _generate(model)
    # The XML and the Markdown are big; the results screen asks for them
    # separately through /export so this response stays small.
    payload.pop("drawio", None)
    payload.pop("summary_md", None)
    payload["state"] = _state(model)
    return jsonify(payload)


@api.route("/api/session/<session_id>/export", methods=["GET"])
def export_json(session_id):
    model = _load(session_id)
    payload = _generate(model)
    payload["model_json"] = json.dumps(model.as_dict(), indent=2, ensure_ascii=False)
    return jsonify(payload)


@api.route("/api/session/<session_id>/export.drawio", methods=["GET"])
def export_drawio(session_id):
    model = _load(session_id)
    payload = _generate(model)
    return Response(
        payload["drawio"],
        mimetype="application/xml",
        headers={
            "Content-Disposition": 'attachment; filename="%s"' % payload["filename"]
        },
    )


@api.route("/api/session/<session_id>/export.md", methods=["GET"])
def export_markdown(session_id):
    model = _load(session_id)
    payload = _generate(model)
    return Response(
        payload["summary_md"],
        mimetype="text/markdown; charset=utf-8",
        headers={
            "Content-Disposition": 'attachment; filename="%s"' % payload["summary_filename"]
        },
    )


@api.route("/api/session/<session_id>/model.json", methods=["GET"])
def export_model(session_id):
    model = _load(session_id)
    return Response(
        json.dumps(model.as_dict(), indent=2, ensure_ascii=False),
        mimetype="application/json",
        headers={
            "Content-Disposition": 'attachment; filename="archimate-session-%s.json"'
            % model.session_id
        },
    )


# --------------------------------------------------------------------------
# Errors
# --------------------------------------------------------------------------


@api.app_errorhandler(ApiError)
def _handle_api_error(error):
    payload = {"ok": False, "error": error.message}
    if error.detail:
        payload["detail"] = error.detail
    return jsonify(payload), error.status


@api.app_errorhandler(UnsafeSessionId)
def _handle_unsafe_session_id(error):
    return jsonify({"ok": False, "error": str(error)}), 400


@api.app_errorhandler(ValidationError)
def _handle_validation_error(error):
    return (
        jsonify({"ok": False, "error": str(error), "detail": error.failures}),
        500,
    )
