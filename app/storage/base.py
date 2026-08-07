"""Storage interface shared by the local and Dataiku implementations."""

from ..config import is_valid_session_id


class StorageError(RuntimeError):
    """Anything the storage layer could not do, with a message worth showing."""


class SessionNotFound(StorageError):
    def __init__(self, session_id):
        StorageError.__init__(self, "No session with id %s" % session_id)
        self.session_id = session_id


class UnsafeSessionId(StorageError):
    def __init__(self, session_id):
        StorageError.__init__(
            self,
            "Rejected session id %r: a session id must be 32 lowercase hex "
            "characters." % (session_id,),
        )
        self.session_id = session_id


def require_safe_session_id(session_id):
    """Gate every path-building call. Raises before any I/O is attempted."""
    if not is_valid_session_id(session_id):
        raise UnsafeSessionId(session_id)
    return session_id


class SessionStore(object):
    """A tiny document store. Documents are plain dicts, keyed by session id."""

    def create(self, session_id, document):
        raise NotImplementedError("SessionStore.create is implemented by subclasses")

    def load(self, session_id):
        raise NotImplementedError("SessionStore.load is implemented by subclasses")

    def save(self, session_id, document):
        raise NotImplementedError("SessionStore.save is implemented by subclasses")

    def exists(self, session_id):
        raise NotImplementedError("SessionStore.exists is implemented by subclasses")

    def list_sessions(self):
        """Return a list of {session_id, name, updated} dicts, newest first."""
        raise NotImplementedError(
            "SessionStore.list_sessions is implemented by subclasses"
        )

    def delete(self, session_id):
        raise NotImplementedError("SessionStore.delete is implemented by subclasses")


def summarise(document):
    """The listing row for a stored document. Tolerates a partial document."""
    project = document.get("project") or {}
    return {
        "session_id": document.get("session_id", ""),
        "name": project.get("name", "") or "(unnamed project)",
        "updated": project.get("updated", ""),
        "created": project.get("created", ""),
        "elements": len(document.get("elements") or []),
        "schema_version": document.get("schema_version", ""),
    }


def build_store(config):
    """Pick the adapter named by config.storage_backend."""
    if config.storage_backend == "local":
        from .local_store import LocalSessionStore

        return LocalSessionStore(config.storage_root)
    if config.storage_backend == "dataiku_folder":
        from .dataiku_store import DataikuFolderSessionStore

        return DataikuFolderSessionStore(config.folder_name)
    if config.storage_backend == "dataiku_variables":
        from .dataiku_variables_store import DataikuVariablesSessionStore

        return DataikuVariablesSessionStore(
            config.variables_key,
            max_total_bytes=config.max_variables_bytes,
            folder_name=config.folder_name,
        )
    raise StorageError(
        "Unknown storage_backend %r; expected 'local', 'dataiku_folder' or "
        "'dataiku_variables'" % (config.storage_backend,)
    )
