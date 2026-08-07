"""Session store backed by DSS project variables.

This exists as a workaround. Creating a managed folder needs a connection-level
permission that a restricted DSS profile (a trial, or a locked-down instance)
may not have, and without it the folder store cannot start. Writing project
variables only needs "write project content", which any project owner has.

Trade-offs, stated plainly because this is not the good option:

  * Project variables are configuration, not data. Every save rewrites the whole
    variables blob, so this does not scale to many large sessions. There is a
    size cap with a clear error rather than a silent truncation.
  * Sessions are visible to anyone who can read the project's variables.
  * A managed folder is still the right store. Use this to get moving, then
    switch `storage_backend` back to `dataiku_folder` once the folder exists.

Like the folder store, `dataiku` is imported inside the functions so this module
can be imported and unit-tested without DSS present.
"""

import json
import threading

from .base import (
    SessionNotFound,
    SessionStore,
    StorageError,
    require_safe_session_id,
    summarise,
)

# The instance accepted a 1 MB variables payload in testing. This cap leaves
# room underneath that and fails with a readable message rather than letting a
# write silently disappear.
DEFAULT_MAX_TOTAL_BYTES = 2 * 1024 * 1024

TOO_BIG_HELP = (
    "The sessions stored in project variables would be %d bytes, over the %d "
    "byte cap. Project variables are a workaround, not a data store: create the "
    "managed folder %r and set ARCHIMATE_STORAGE_BACKEND=dataiku_folder, or "
    "delete some sessions."
)


def _project():
    """Resolve the current DSS project. Import is lazy on purpose."""
    try:
        import dataiku
    except ImportError:
        raise StorageError(
            "storage_backend is 'dataiku_variables' but the dataiku package is "
            "not importable. This backend only works inside a DSS webapp backend."
        )
    try:
        client = dataiku.api_client()
        return client.get_project(dataiku.default_project_key())
    except Exception as exc:
        raise StorageError(
            "Could not open the current DSS project to read its variables: %s" % exc
        )


class DataikuVariablesSessionStore(SessionStore):
    def __init__(self, variables_key, max_total_bytes=DEFAULT_MAX_TOTAL_BYTES, folder_name=""):
        if not variables_key:
            raise StorageError("DataikuVariablesSessionStore needs a variables_key")
        self.variables_key = variables_key
        self.max_total_bytes = max_total_bytes
        self.folder_name = folder_name or "archimate_sessions"
        # Every save is a read-modify-write of one shared blob, so unlike the
        # folder store this needs a lock across all sessions, not just one.
        self._lock = threading.Lock()

    # -- the shared blob ---------------------------------------------------

    def _read_all(self, project=None):
        project = project or _project()
        try:
            variables = project.get_variables() or {}
        except Exception as exc:
            raise StorageError("Could not read the DSS project variables: %s" % exc)
        raw = (variables.get("local") or {}).get(self.variables_key)
        if not raw:
            return variables, {}
        if isinstance(raw, dict):
            return variables, raw
        try:
            return variables, json.loads(raw)
        except ValueError as exc:
            raise StorageError(
                "The project variable %r does not hold valid JSON: %s"
                % (self.variables_key, exc)
            )

    def _write_all(self, project, variables, sessions):
        payload = json.dumps(sessions, ensure_ascii=False)
        if len(payload.encode("utf-8")) > self.max_total_bytes:
            raise StorageError(
                TOO_BIG_HELP
                % (len(payload.encode("utf-8")), self.max_total_bytes, self.folder_name)
            )
        variables.setdefault("local", {})
        variables["local"][self.variables_key] = payload
        try:
            project.set_variables(variables)
        except Exception as exc:
            raise StorageError("Could not write the DSS project variables: %s" % exc)

    # -- SessionStore ------------------------------------------------------

    def create(self, session_id, document):
        require_safe_session_id(session_id)
        with self._lock:
            project = _project()
            variables, sessions = self._read_all(project)
            if session_id in sessions:
                raise StorageError("A session with id %s already exists" % session_id)
            sessions[session_id] = document
            self._write_all(project, variables, sessions)
        return document

    def save(self, session_id, document):
        require_safe_session_id(session_id)
        with self._lock:
            project = _project()
            variables, sessions = self._read_all(project)
            sessions[session_id] = document
            self._write_all(project, variables, sessions)
        return document

    def load(self, session_id):
        require_safe_session_id(session_id)
        _, sessions = self._read_all()
        if session_id not in sessions:
            raise SessionNotFound(session_id)
        return sessions[session_id]

    def exists(self, session_id):
        require_safe_session_id(session_id)
        _, sessions = self._read_all()
        return session_id in sessions

    def delete(self, session_id):
        require_safe_session_id(session_id)
        with self._lock:
            project = _project()
            variables, sessions = self._read_all(project)
            if session_id not in sessions:
                raise SessionNotFound(session_id)
            del sessions[session_id]
            self._write_all(project, variables, sessions)

    def list_sessions(self):
        _, sessions = self._read_all()
        rows = [summarise(document) for document in sessions.values()]
        rows.sort(key=lambda row: row.get("updated", ""), reverse=True)
        return rows
