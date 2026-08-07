"""Dataiku managed-folder session store.

This is the only module allowed to import `dataiku`, and it imports it inside
the functions so the module can be imported (and unit-tested) on a machine that
has never heard of DSS.

TODO(verify-on-dss): confirm against
https://doc.dataiku.com/dss/latest/python-api/managed-folders.html
that upload_stream / get_download_stream / list_paths_in_partition / delete_path
still carry these signatures in the DSS version this is deployed on. The local
path is fully working and does not depend on any of it.
"""

import json
import io

from .base import (
    SessionNotFound,
    SessionStore,
    StorageError,
    require_safe_session_id,
    summarise,
)


MISSING_FOLDER_HELP = (
    "Could not use the managed folder %r. In the DSS project, go to the flow, "
    "choose +Dataset > Folder, name it exactly %r, and save. If DSS refuses "
    "because of connection permissions, ask an instance administrator to grant "
    "your profile 'write managed folders' on the filesystem connection. "
    "Underlying error: %s"
)


def _folder(folder_name):
    """Resolve the managed folder. Import is lazy on purpose - see module docstring."""
    try:
        import dataiku
    except ImportError:
        raise StorageError(
            "storage_backend is 'dataiku_folder' but the dataiku package is not "
            "importable. This backend only works inside a DSS webapp backend."
        )
    try:
        return dataiku.Folder(folder_name)
    except Exception as exc:
        raise StorageError(MISSING_FOLDER_HELP % (folder_name, folder_name, exc))


class DataikuFolderSessionStore(SessionStore):
    def __init__(self, folder_name):
        if not folder_name:
            raise StorageError("DataikuFolderSessionStore needs a folder_name")
        self.folder_name = folder_name

    def _path(self, session_id):
        require_safe_session_id(session_id)
        return "/%s.json" % session_id

    def create(self, session_id, document):
        if self.exists(session_id):
            raise StorageError("A session with id %s already exists" % session_id)
        return self.save(session_id, document)

    def save(self, session_id, document):
        path = self._path(session_id)
        payload = json.dumps(document, indent=2, ensure_ascii=False, sort_keys=False)
        folder = _folder(self.folder_name)
        folder.upload_stream(path, io.BytesIO(payload.encode("utf-8")))
        return document

    def load(self, session_id):
        path = self._path(session_id)
        folder = _folder(self.folder_name)
        try:
            with folder.get_download_stream(path) as stream:
                raw = stream.read()
        except Exception:
            raise SessionNotFound(session_id)
        if isinstance(raw, bytes):
            raw = raw.decode("utf-8")
        try:
            return json.loads(raw)
        except ValueError as exc:
            raise StorageError(
                "Session %s in folder %s is not valid JSON: %s"
                % (session_id, self.folder_name, exc)
            )

    def exists(self, session_id):
        path = self._path(session_id)
        folder = _folder(self.folder_name)
        try:
            return path in folder.list_paths_in_partition()
        except Exception as exc:
            raise StorageError(MISSING_FOLDER_HELP % (self.folder_name, self.folder_name, exc))

    def delete(self, session_id):
        path = self._path(session_id)
        folder = _folder(self.folder_name)
        try:
            folder.delete_path(path)
        except Exception:
            raise SessionNotFound(session_id)

    def list_sessions(self):
        folder = _folder(self.folder_name)
        try:
            paths = folder.list_paths_in_partition()
        except Exception as exc:
            raise StorageError(MISSING_FOLDER_HELP % (self.folder_name, self.folder_name, exc))
        rows = []
        for path in paths:
            name = path.lstrip("/")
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
