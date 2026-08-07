"""The single integration point. Both run modes come through here.

    local     run_local.py     creates a Flask app, calls register(), app.run()
    Dataiku   dataiku_backend.py   receives DSS's Flask app, calls register()

register() never creates a Flask app and never calls app.run().
"""

import threading

from .config import AppConfig, default_config
from .interview import questionnaire as questionnaire_module
from .llm.base import build_assist
from .routes import api
from .storage.base import build_store


class Services(object):
    """Everything the routes need, resolved once at registration time."""

    def __init__(self, config, store, questionnaire, llm_assist):
        self.config = config
        self.store = store
        self.questionnaire = questionnaire
        self.llm_assist = llm_assist
        self._session_locks = {}
        self._lock_registry_guard = threading.Lock()

    def lock_for(self, session_id):
        """A per-session lock around read-modify-write.

        Answers are saved as they are typed, so two fields edited within a
        second of each other produce two overlapping requests. Without this,
        the second one loads the session before the first has written it and
        the first answer is silently lost.
        """
        with self._lock_registry_guard:
            lock = self._session_locks.get(session_id)
            if lock is None:
                lock = threading.Lock()
                self._session_locks[session_id] = lock
            return lock


def register(app, config=None):
    """Attach all routes and services to an existing Flask app.

    Never calls app.run(). Safe to call once per Flask app; calling it twice on
    the same app is an error rather than a silent double registration.
    """
    if app is None:
        raise ValueError(
            "register(app, config) needs an existing Flask app. In Dataiku the "
            "platform provides one called `app`; locally run_local.py creates one."
        )
    if "archimate" in getattr(app, "extensions", {}):
        raise RuntimeError(
            "register() has already been called on this Flask app."
        )

    config = config or default_config()
    if not isinstance(config, AppConfig):
        raise TypeError(
            "config must be an AppConfig (or LocalConfig / DataikuConfig), got %s"
            % type(config).__name__
        )

    # Fail here, at startup, rather than half way through somebody's interview.
    questionnaire = questionnaire_module.load(config.locale)
    store = build_store(config)
    llm_assist = build_assist(config)

    if not hasattr(app, "extensions"):
        app.extensions = {}
    app.extensions["archimate"] = Services(config, store, questionnaire, llm_assist)

    if "archimate_api" not in app.blueprints:
        app.register_blueprint(api)

    return app
