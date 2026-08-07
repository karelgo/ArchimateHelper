"""Model round trip, path safety and both storage adapters. SPEC.md section 15."""

import json
import os

import pytest

from app.config import LocalConfig, is_valid_session_id
from app.model import element_types as et
from app.model import validation
from app.model.schema import (
    Element,
    ProjectModel,
    Relationship,
    SchemaVersionError,
    mint_id,
    new_session_id,
)
from app.storage.base import (
    SessionNotFound,
    StorageError,
    UnsafeSessionId,
    build_store,
    require_safe_session_id,
)
from app.storage.local_store import LocalSessionStore


# --- round trip ------------------------------------------------------------


def test_model_round_trips(sample_model):
    document = sample_model.as_dict()
    restored = ProjectModel.from_dict(json.loads(json.dumps(document)))
    assert restored.as_dict() == document


def test_empty_model_round_trips(empty_model):
    document = empty_model.as_dict()
    assert ProjectModel.from_dict(document).as_dict() == document


def test_incompatible_schema_version_is_refused(empty_model):
    document = empty_model.as_dict()
    document["schema_version"] = "0.9"
    with pytest.raises(SchemaVersionError) as excinfo:
        ProjectModel.from_dict(document)
    assert "0.9" in str(excinfo.value)
    assert "Refusing to guess" in str(excinfo.value)


def test_element_ids_never_collide():
    taken = set()
    for _ in range(500):
        new_id = mint_id("el", taken)
        assert new_id not in taken
        taken.add(new_id)


def test_mint_id_retries_past_a_taken_id(monkeypatch):
    from app.model import schema

    values = iter(["aaaaaaaa", "aaaaaaaa", "bbbbbbbb"])
    monkeypatch.setattr(schema, "_new_suffix", lambda: next(values))
    assert schema.mint_id("el", {"el-aaaaaaaa"}) == "el-bbbbbbbb"


# --- validation ------------------------------------------------------------


def test_valid_model_has_no_errors(sample_model, config):
    assert validation.errors_only(validation.validate_model(sample_model, config)) == []


def test_layer_mismatch_is_an_error(sample_model, config):
    sample_model.elements[0].layer = "technology"
    problems = validation.errors_only(validation.validate_model(sample_model, config))
    assert any("does not match type" in p.message for p in problems)


def test_dangling_relationship_is_an_error(sample_model, config):
    sample_model.relationships[0].target = "el-doesnotexist"
    problems = validation.errors_only(validation.validate_model(sample_model, config))
    assert any("does not exist" in p.message for p in problems)


def test_too_many_elements_in_a_layer_is_an_error(empty_model, config):
    taken = set()
    for index in range(config.max_elements_per_layer + 1):
        element = Element.create("ApplicationComponent", "App %d" % index, taken)
        taken.add(element.id)
        empty_model.elements.append(element)
    problems = validation.errors_only(validation.validate_model(empty_model, config))
    assert any("max_elements_per_layer" in p.message for p in problems)


def test_pruning_removes_dangling_relationships(sample_model):
    sample_model.elements = sample_model.elements[:3]
    removed = sample_model.prune_dangling_relationships()
    assert removed > 0
    live = set(e.id for e in sample_model.elements)
    for relationship in sample_model.relationships:
        assert relationship.source in live and relationship.target in live


# --- path safety -----------------------------------------------------------

BAD_IDS = [
    "../../etc/passwd",
    "..",
    "a" * 31,
    "A" * 32,
    "0123456789abcdef0123456789abcde\x00",
    "0123456789abcdef0123456789abcdeg",
    "",
    "/etc/passwd",
    "0123456789abcdef0123456789abcdef/../../x",
    None,
    12345,
]


@pytest.mark.parametrize("bad", BAD_IDS)
def test_bad_session_ids_are_rejected(bad):
    assert not is_valid_session_id(bad)
    with pytest.raises(UnsafeSessionId):
        require_safe_session_id(bad)


@pytest.mark.parametrize("bad", [b for b in BAD_IDS if isinstance(b, str)])
def test_store_rejects_bad_ids_before_touching_the_filesystem(tmp_path, bad):
    store = LocalSessionStore(str(tmp_path))
    with pytest.raises(UnsafeSessionId):
        store.load(bad)
    with pytest.raises(UnsafeSessionId):
        store.save(bad, {})
    with pytest.raises(UnsafeSessionId):
        store.exists(bad)
    # Nothing was created outside the root.
    assert os.listdir(str(tmp_path)) == []


def test_new_session_id_is_valid():
    for _ in range(20):
        assert is_valid_session_id(new_session_id())


# --- local store -----------------------------------------------------------


def test_local_store_create_load_save_list_delete(tmp_path, empty_model):
    store = LocalSessionStore(str(tmp_path))
    session_id = empty_model.session_id
    store.create(session_id, empty_model.as_dict())
    assert store.exists(session_id)
    assert store.load(session_id)["session_id"] == session_id

    with pytest.raises(StorageError):
        store.create(session_id, empty_model.as_dict())

    empty_model.project.name = "Renamed"
    store.save(session_id, empty_model.as_dict())
    assert store.load(session_id)["project"]["name"] == "Renamed"

    rows = store.list_sessions()
    assert len(rows) == 1
    assert rows[0]["name"] == "Renamed"

    store.delete(session_id)
    assert not store.exists(session_id)
    with pytest.raises(SessionNotFound):
        store.load(session_id)


def test_local_store_writes_are_atomic(tmp_path, empty_model):
    store = LocalSessionStore(str(tmp_path))
    store.create(empty_model.session_id, empty_model.as_dict())
    leftovers = [name for name in os.listdir(str(tmp_path)) if name.endswith(".tmp")]
    assert leftovers == []


def test_local_store_reports_corrupt_json(tmp_path, empty_model):
    store = LocalSessionStore(str(tmp_path))
    store.create(empty_model.session_id, empty_model.as_dict())
    with open(os.path.join(str(tmp_path), empty_model.session_id + ".json"), "w") as handle:
        handle.write("{not json")
    with pytest.raises(StorageError) as excinfo:
        store.load(empty_model.session_id)
    assert "not valid JSON" in str(excinfo.value)


# --- dataiku store ---------------------------------------------------------


def test_dataiku_store_imports_without_the_dataiku_package():
    """The module must be importable locally; only the calls need DSS."""
    from app.storage import dataiku_store

    store = dataiku_store.DataikuFolderSessionStore("archimate_sessions")
    assert store.folder_name == "archimate_sessions"
    with pytest.raises(StorageError) as excinfo:
        store.load("0123456789abcdef0123456789abcdef")
    assert "dataiku package is not importable" in str(excinfo.value)


def test_dataiku_store_still_checks_ids_before_anything_else():
    from app.storage import dataiku_store

    store = dataiku_store.DataikuFolderSessionStore("archimate_sessions")
    with pytest.raises(UnsafeSessionId):
        store.load("../secrets")


def test_build_store_picks_the_adapter_named_by_config(tmp_path):
    local = build_store(LocalConfig(storage_root=str(tmp_path)))
    assert isinstance(local, LocalSessionStore)

    from app.storage.dataiku_store import DataikuFolderSessionStore

    remote = build_store(LocalConfig(storage_backend="dataiku_folder"))
    assert isinstance(remote, DataikuFolderSessionStore)


def test_config_rejects_an_unknown_backend():
    from app.config import ConfigError

    with pytest.raises(ConfigError):
        LocalConfig(storage_backend="carrier_pigeon")


def test_catalogue_layers_and_colours_are_complete():
    for type_key, element_type in et.ELEMENT_TYPES.items():
        assert element_type.layer in et.LAYERS, type_key
        assert element_type.kind in et.KINDS, type_key
        assert element_type.fill.startswith("#")
        assert element_type.stroke.startswith("#")
        assert element_type.app_type
        assert element_type.archi_type in (None, "square", "rounded", "oct"), type_key


# --- dataiku project-variables store (the managed-folder workaround) -------


class FakeProject(object):
    """Stands in for a DSS project object. No DSS required."""

    def __init__(self):
        self.variables = {"standard": {}, "local": {}}
        self.writes = 0

    def get_variables(self):
        import copy

        return copy.deepcopy(self.variables)

    def set_variables(self, variables):
        self.writes += 1
        self.variables = variables


def _variables_store(monkeypatch, project, **kwargs):
    from app.storage import dataiku_variables_store as module

    monkeypatch.setattr(module, "_project", lambda: project)
    return module.DataikuVariablesSessionStore("archimate_sessions", **kwargs)


def test_variables_store_imports_without_dataiku():
    from app.storage import dataiku_variables_store

    store = dataiku_variables_store.DataikuVariablesSessionStore("archimate_sessions")
    assert store.variables_key == "archimate_sessions"
    with pytest.raises(StorageError) as excinfo:
        store.load("0123456789abcdef0123456789abcdef")
    assert "dataiku package is not importable" in str(excinfo.value)


def test_variables_store_still_checks_ids_first():
    from app.storage import dataiku_variables_store

    store = dataiku_variables_store.DataikuVariablesSessionStore("archimate_sessions")
    with pytest.raises(UnsafeSessionId):
        store.load("../secrets")
    with pytest.raises(UnsafeSessionId):
        store.save("../secrets", {})


def test_variables_store_round_trips(monkeypatch, empty_model):
    project = FakeProject()
    store = _variables_store(monkeypatch, project)
    session_id = empty_model.session_id

    store.create(session_id, empty_model.as_dict())
    assert store.exists(session_id)
    assert store.load(session_id)["session_id"] == session_id

    with pytest.raises(StorageError):
        store.create(session_id, empty_model.as_dict())

    empty_model.project.name = "Renamed"
    store.save(session_id, empty_model.as_dict())
    assert store.load(session_id)["project"]["name"] == "Renamed"

    rows = store.list_sessions()
    assert len(rows) == 1 and rows[0]["name"] == "Renamed"

    store.delete(session_id)
    assert not store.exists(session_id)
    with pytest.raises(SessionNotFound):
        store.load(session_id)


def test_variables_store_keeps_other_variables_intact(monkeypatch, empty_model):
    project = FakeProject()
    project.variables["local"]["something_else"] = "keep me"
    project.variables["standard"]["also"] = "keep me too"
    store = _variables_store(monkeypatch, project)

    store.create(empty_model.session_id, empty_model.as_dict())
    assert project.variables["local"]["something_else"] == "keep me"
    assert project.variables["standard"]["also"] == "keep me too"


def test_variables_store_refuses_to_exceed_its_cap(monkeypatch, sample_model):
    project = FakeProject()
    store = _variables_store(monkeypatch, project, max_total_bytes=2000)
    with pytest.raises(StorageError) as excinfo:
        store.save(sample_model.session_id, sample_model.as_dict())
    message = str(excinfo.value)
    assert "over the 2000 byte cap" in message
    assert "archimate_sessions" in message  # names the fix
    assert project.writes == 0  # nothing was half-written


def test_variables_store_reports_corrupt_json(monkeypatch, empty_model):
    project = FakeProject()
    project.variables["local"]["archimate_sessions"] = "{not json"
    store = _variables_store(monkeypatch, project)
    with pytest.raises(StorageError) as excinfo:
        store.load(empty_model.session_id)
    assert "does not hold valid JSON" in str(excinfo.value)


def test_variables_store_holds_several_sessions(monkeypatch, empty_model):
    from app.model.schema import ProjectModel, new_session_id

    project = FakeProject()
    store = _variables_store(monkeypatch, project)
    ids = []
    for index in range(3):
        session_id = new_session_id()
        model = ProjectModel.create(session_id, "2026-03-14T09:30:00Z")
        model.project.name = "Project %d" % index
        store.create(session_id, model.as_dict())
        ids.append(session_id)
    assert len(store.list_sessions()) == 3
    for session_id in ids:
        assert store.load(session_id)["session_id"] == session_id


def test_build_store_picks_the_variables_backend():
    from app.storage.dataiku_variables_store import DataikuVariablesSessionStore

    store = build_store(LocalConfig(storage_backend="dataiku_variables"))
    assert isinstance(store, DataikuVariablesSessionStore)
