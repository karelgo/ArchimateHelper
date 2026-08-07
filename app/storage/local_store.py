"""Filesystem session store. One JSON file per session under storage_root."""

import json
import os
import tempfile

from .base import (
    SessionNotFound,
    SessionStore,
    StorageError,
    require_safe_session_id,
    summarise,
)


class LocalSessionStore(SessionStore):
    def __init__(self, storage_root):
        if not storage_root:
            raise StorageError("LocalSessionStore needs a storage_root")
        self.storage_root = os.path.abspath(storage_root)
        os.makedirs(self.storage_root, exist_ok=True)

    def _path(self, session_id):
        require_safe_session_id(session_id)
        path = os.path.join(self.storage_root, "%s.json" % session_id)
        # Belt and braces: the id regex already makes traversal impossible, but
        # the containment check means a future change to the regex cannot leak.
        if os.path.dirname(os.path.abspath(path)) != self.storage_root:
            raise StorageError(
                "Refusing to touch %s: it is outside storage_root %s"
                % (path, self.storage_root)
            )
        return path

    def create(self, session_id, document):
        path = self._path(session_id)
        if os.path.exists(path):
            raise StorageError("A session with id %s already exists" % session_id)
        self._write(path, document)
        return document

    def save(self, session_id, document):
        self._write(self._path(session_id), document)
        return document

    def load(self, session_id):
        path = self._path(session_id)
        if not os.path.exists(path):
            raise SessionNotFound(session_id)
        with open(path, "r", encoding="utf-8") as handle:
            try:
                return json.load(handle)
            except ValueError as exc:
                raise StorageError(
                    "Session %s on disk is not valid JSON: %s" % (session_id, exc)
                )

    def exists(self, session_id):
        return os.path.exists(self._path(session_id))

    def delete(self, session_id):
        path = self._path(session_id)
        if not os.path.exists(path):
            raise SessionNotFound(session_id)
        os.remove(path)

    def list_sessions(self):
        rows = []
        for name in os.listdir(self.storage_root):
            if not name.endswith(".json"):
                continue
            session_id = name[: -len(".json")]
            try:
                document = self.load(session_id)
            except StorageError:
                continue
            rows.append(summarise(document))
        rows.sort(key=lambda row: row.get("updated", ""), reverse=True)
        return rows

    def _write(self, path, document):
        """Write atomically so a crash mid-save cannot truncate a session."""
        payload = json.dumps(document, indent=2, ensure_ascii=False, sort_keys=False)
        directory = os.path.dirname(path)
        handle, temp_path = tempfile.mkstemp(dir=directory, suffix=".tmp")
        try:
            with os.fdopen(handle, "w", encoding="utf-8") as out:
                out.write(payload)
            os.replace(temp_path, path)
        except Exception:
            if os.path.exists(temp_path):
                os.remove(temp_path)
            raise
