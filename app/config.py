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
        max_elements_per_layer=None,
        max_label_chars=None,
        max_request_bytes=None,
        llm_assist_enabled=None,
        clock=None,
    ):
        self.environment = detect_environment()
        self.storage_backend = storage_backend or _env("STORAGE_BACKEND", "local")
        self.storage_root = storage_root or _env("STORAGE_ROOT", "./data/sessions")
        self.folder_name = folder_name or _env("FOLDER_NAME", "archimate_sessions")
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
        # Injectable clock. The golden-file tests freeze this; see docs/decisions.md.
        self.clock = clock or utc_now
        self.schema_version = SCHEMA_VERSION
        self.validate()

    def validate(self):
        if self.storage_backend not in ("local", "dataiku_folder"):
            raise ConfigError(
                "storage_backend must be 'local' or 'dataiku_folder', got %r"
                % (self.storage_backend,)
            )
        if self.storage_backend == "local" and not self.storage_root:
            raise ConfigError("storage_root is required when storage_backend is 'local'")
        if self.storage_backend == "dataiku_folder" and not self.folder_name:
            raise ConfigError(
                "folder_name is required when storage_backend is 'dataiku_folder'"
            )
        for field in ("max_elements_per_layer", "max_label_chars", "max_request_bytes"):
            value = getattr(self, field)
            if not isinstance(value, int) or value <= 0:
                raise ConfigError("%s must be a positive integer, got %r" % (field, value))

    def now_iso(self):
        """Generation timestamp, second precision, always UTC, always suffixed Z."""
        return self.clock().strftime("%Y-%m-%dT%H:%M:%SZ")

    def describe(self):
        return {
            "environment": self.environment,
            "storage_backend": self.storage_backend,
            "storage_root": self.storage_root if self.storage_backend == "local" else None,
            "folder_name": self.folder_name
            if self.storage_backend == "dataiku_folder"
            else None,
            "max_elements_per_layer": self.max_elements_per_layer,
            "max_label_chars": self.max_label_chars,
            "max_request_bytes": self.max_request_bytes,
            "llm_assist_enabled": self.llm_assist_enabled,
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
