"""Configuration and environment detection.

This is the ONLY module in the codebase that decides whether we are running
locally or inside Dataiku DSS. Everything else asks the config object.
"""

import os
import re
from datetime import datetime
from typing import Callable, Optional

# Bumped on any breaking change to the persisted session document.
SCHEMA_VERSION = "1.0"

# A session id is a uuid4 hex string, nothing else. Checked before any path use.
SESSION_ID_PATTERN = re.compile(r"\A[0-9a-f]{32}\Z")

ENV_PREFIX = "ARCHIMATE_"


class ConfigError(RuntimeError):
    """Raised when a required setting is missing or unusable."""


def detect_environment():
    """Return "dataiku" when the dataiku package is importable, else "local"."""
    try:
        import dataiku  # noqa: F401
        return "dataiku"
    except ImportError:
        return "local"


def utc_now():
    """Wall-clock UTC. Injected through AppConfig.clock so tests can freeze it."""
    return datetime.utcnow()


def _env(name, default):
    return os.environ.get(ENV_PREFIX + name, default)


def _env_int(name, default):
    raw = os.environ.get(ENV_PREFIX + name)
    if raw is None:
        return default
    try:
        return int(raw)
    except ValueError:
        raise ConfigError(
            "Environment variable %s%s must be an integer, got %r"
            % (ENV_PREFIX, name, raw)
        )


def _env_bool(name, default):
    raw = os.environ.get(ENV_PREFIX + name)
    if raw is None:
        return default
    return raw.strip().lower() in ("1", "true", "yes", "on")


class AppConfig(object):
    """Runtime settings. All fields are overridable by environment variable."""

    def __init__(
        self,
        storage_backend=None,
        storage_root=None,
        folder_name=None,
        variables_key=None,
        max_variables_bytes=None,
        max_elements_per_layer=None,
        max_label_chars=None,
        max_request_bytes=None,
        llm_assist_enabled=None,
        llm_endpoint=None,
        llm_deployment=None,
        llm_api_version=None,
        llm_api_style=None,
        llm_timeout_seconds=None,
        llm_max_suggestions=None,
        llm_secret_name=None,
        locale=None,
        clock=None,
    ):
        self.environment = detect_environment()
        self.storage_backend = storage_backend or _env("STORAGE_BACKEND", "local")
        self.storage_root = storage_root or _env("STORAGE_ROOT", "./data/sessions")
        self.folder_name = folder_name or _env("FOLDER_NAME", "archimate_sessions")
        # Only used by the 'dataiku_variables' workaround backend.
        self.variables_key = variables_key or _env("VARIABLES_KEY", "archimate_sessions")
        self.max_variables_bytes = (
            max_variables_bytes
            if max_variables_bytes is not None
            else _env_int("MAX_VARIABLES_BYTES", 2 * 1024 * 1024)
        )
        self.max_elements_per_layer = (
            max_elements_per_layer
            if max_elements_per_layer is not None
            else _env_int("MAX_ELEMENTS_PER_LAYER", 40)
        )
        self.max_label_chars = (
            max_label_chars
            if max_label_chars is not None
            else _env_int("MAX_LABEL_CHARS", 120)
        )
        self.max_request_bytes = (
            max_request_bytes
            if max_request_bytes is not None
            else _env_int("MAX_REQUEST_BYTES", 1000000)
        )
        self.llm_assist_enabled = (
            llm_assist_enabled
            if llm_assist_enabled is not None
            else _env_bool("LLM_ASSIST_ENABLED", False)
        )
        # Optional model assist. Off unless llm_assist_enabled is turned on, and
        # even then it only ever proposes text for a person to accept. The API
        # key is deliberately NOT stored here: it is resolved per call by
        # resolve_llm_api_key() so it cannot be logged with the config.
        self.llm_endpoint = llm_endpoint or _env("LLM_ENDPOINT", "")
        self.llm_deployment = llm_deployment or _env("LLM_DEPLOYMENT", "")
        self.llm_api_version = llm_api_version or _env("LLM_API_VERSION", "")
        self.llm_api_style = llm_api_style or _env("LLM_API_STYLE", "responses")
        self.llm_timeout_seconds = (
            llm_timeout_seconds
            if llm_timeout_seconds is not None
            else _env_int("LLM_TIMEOUT_SECONDS", 30)
        )
        self.llm_max_suggestions = (
            llm_max_suggestions
            if llm_max_suggestions is not None
            else _env_int("LLM_MAX_SUGGESTIONS", 12)
        )
        self.llm_secret_name = llm_secret_name or _env(
            "LLM_SECRET_NAME", "archimate_llm_api_key"
        )
        # One code path, two languages. Everything a user reads comes from the
        # catalogue in app/i18n/; the session document itself holds no prose from
        # either language, so a session moves between locales unchanged.
        from .i18n import DEFAULT_LOCALE, LOCALES, load as load_messages

        self.locale = (locale or _env("LOCALE", DEFAULT_LOCALE)).strip().lower()
        if self.locale not in LOCALES:
            raise ConfigError(
                "%sLOCALE must be one of %s, got %r"
                % (ENV_PREFIX, ", ".join(LOCALES), self.locale)
            )
        self.messages = load_messages(self.locale)
        # Injectable clock. The golden-file tests freeze this; see docs/decisions.md.
        self.clock = clock or utc_now
        self.schema_version = SCHEMA_VERSION
        self.validate()

    def validate(self):
        if self.storage_backend not in ("local", "dataiku_folder", "dataiku_variables"):
            raise ConfigError(
                "storage_backend must be 'local', 'dataiku_folder' or "
                "'dataiku_variables', got %r" % (self.storage_backend,)
            )
        if self.storage_backend == "local" and not self.storage_root:
            raise ConfigError("storage_root is required when storage_backend is 'local'")
        if self.storage_backend == "dataiku_folder" and not self.folder_name:
            raise ConfigError(
                "folder_name is required when storage_backend is 'dataiku_folder'"
            )
        if self.storage_backend == "dataiku_variables" and not self.variables_key:
            raise ConfigError(
                "variables_key is required when storage_backend is 'dataiku_variables'"
            )
        for field in ("max_elements_per_layer", "max_label_chars", "max_request_bytes"):
            value = getattr(self, field)
            if not isinstance(value, int) or value <= 0:
                raise ConfigError("%s must be a positive integer, got %r" % (field, value))
        if self.llm_assist_enabled:
            if self.llm_api_style not in ("responses", "chat_completions"):
                raise ConfigError(
                    "llm_api_style must be 'responses' or 'chat_completions', got %r"
                    % (self.llm_api_style,)
                )
            for field in ("llm_endpoint", "llm_deployment"):
                if not getattr(self, field):
                    raise ConfigError(
                        "llm_assist_enabled is on, so %s%s must be set. Turn the "
                        "assist off to run fully offline."
                        % (ENV_PREFIX, field.upper())
                    )
            if not self.llm_endpoint.startswith("https://"):
                raise ConfigError(
                    "%sLLM_ENDPOINT must be an https:// URL, got %r"
                    % (ENV_PREFIX, self.llm_endpoint)
                )

    def now_iso(self):
        """Generation timestamp, second precision, always UTC, always suffixed Z."""
        return self.clock().strftime("%Y-%m-%dT%H:%M:%SZ")

    def describe(self):
        return {
            "environment": self.environment,
            "locale": self.locale,
            "storage_backend": self.storage_backend,
            "storage_root": self.storage_root if self.storage_backend == "local" else None,
            "folder_name": self.folder_name
            if self.storage_backend == "dataiku_folder"
            else None,
            "variables_key": self.variables_key
            if self.storage_backend == "dataiku_variables"
            else None,
            "max_elements_per_layer": self.max_elements_per_layer,
            "max_label_chars": self.max_label_chars,
            "max_request_bytes": self.max_request_bytes,
            "llm_assist_enabled": self.llm_assist_enabled,
            # The endpoint is reported so an operator can see what it would talk
            # to. The API key is never part of this dict, never logged, and never
            # returned by any route.
            "llm_endpoint": self.llm_endpoint or None,
            "llm_deployment": self.llm_deployment or None,
            "llm_api_style": self.llm_api_style if self.llm_assist_enabled else None,
            "schema_version": self.schema_version,
        }


class LocalConfig(AppConfig):
    """Filesystem-backed configuration for `python run_local.py`."""

    def __init__(self, **kwargs):
        kwargs.setdefault("storage_backend", _env("STORAGE_BACKEND", "local"))
        AppConfig.__init__(self, **kwargs)


class DataikuConfig(AppConfig):
    """Managed-folder-backed configuration for the DSS webapp backend."""

    def __init__(self, **kwargs):
        kwargs.setdefault("storage_backend", _env("STORAGE_BACKEND", "dataiku_folder"))
        AppConfig.__init__(self, **kwargs)


def resolve_llm_api_key(config):
    """Find the model API key, or return "" if there isn't one.

    Looked up per call rather than held on the config object, so it cannot be
    logged alongside the settings or serialised into a health response.

    Order:
      1. ARCHIMATE_LLM_API_KEY in the environment (local development).
      2. A DSS user secret named by llm_secret_name (production on Dataiku).

    Nothing falls back to a file on disk or to a value in the repository.
    """
    from_env = os.environ.get(ENV_PREFIX + "LLM_API_KEY", "").strip()
    if from_env:
        return from_env
    if detect_environment() != "dataiku":
        return ""
    try:
        import dataiku

        auth_info = dataiku.api_client().get_auth_info(with_secrets=True)
    except Exception:
        return ""
    for secret in (auth_info or {}).get("secrets") or []:
        if secret.get("key") == config.llm_secret_name:
            return (secret.get("value") or "").strip()
    return ""


def is_valid_session_id(session_id):
    """True only for a 32-character lowercase hex string."""
    if not isinstance(session_id, str):
        return False
    return bool(SESSION_ID_PATTERN.match(session_id))


def default_config():
    """Pick the configuration that matches the detected environment."""
    if detect_environment() == "dataiku":
        return DataikuConfig()
    return LocalConfig()
