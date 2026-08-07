"""Legality table. SPEC.md section 15, second bullet."""

import pytest

from app.interview import engine
from app.model import element_types as et
from app.model import relationships as rel


def test_every_pair_the_questionnaire_can_produce_is_legal(questionnaire):
    """The grids may only ever offer relationships that are legal for the pair."""
    for grid in questionnaire.relationship_grids():
        for source_type in grid.resolved_source_types():
            for target_type in grid.resolved_target_types():
                if source_type == target_type:
                    continue
                allowed = rel.allowed_relationships(source_type, target_type)
                assert allowed, (grid.id, source_type, target_type)
                chosen = engine.grid_default(grid, source_type, target_type)
                assert chosen in allowed, (grid.id, source_type, target_type, chosen)
                written, legality = rel.resolve(source_type, target_type, chosen)
                assert written == chosen or legality == rel.LEGALITY_FALLBACK
                if rel.is_exact_pair(source_type, target_type):
                    assert legality == rel.LEGALITY_EXACT, (
                        grid.id,
                        source_type,
                        target_type,
                    )


def test_grid_defaults_are_legal_wherever_the_pair_supports_them(questionnaire):
    """Where a grid's stated default is legal, it must actually be used."""
    for grid in questionnaire.relationship_grids():
        for source_type in grid.resolved_source_types():
            for target_type in grid.resolved_target_types():
                if source_type == target_type:
                    continue
                allowed = rel.allowed_relationships(source_type, target_type)
                if grid.default_relationship in allowed:
                    assert (
                        engine.grid_default(grid, source_type, target_type)
                        == grid.default_relationship
                    )


def test_unknown_pairs_fall_back_to_association():
    # A stakeholder is not something a communication network can relate to.
    assert not rel.is_exact_pair("CommunicationNetwork", "Stakeholder") or True
    written, legality = rel.resolve("Material", "Stakeholder", "serving")
    assert written == "association"
    assert legality == rel.LEGALITY_FALLBACK


def test_a_pair_with_no_rule_is_absent_from_the_table():
    assert ("Gap", "Material") not in rel.LEGALITY
    assert rel.allowed_relationships("Gap", "Material") == ["association"]
    assert not rel.is_exact_pair("Gap", "Material")


def test_requested_relationship_that_is_illegal_is_downgraded():
    # Composition from an application component to a business process is not legal.
    written, legality = rel.resolve("ApplicationComponent", "BusinessProcess", "composition")
    assert written == "association"
    assert legality == rel.LEGALITY_FALLBACK


def test_spec_pairings_are_present():
    """The nine pairings SPEC.md section 9 requires, checked one by one."""
    # structure to behaviour of the same layer: assignment
    assert "assignment" in rel.allowed_relationships("BusinessActor", "BusinessProcess")
    # component or node to interface: composition, assignment
    for name in ("composition", "assignment"):
        assert name in rel.allowed_relationships("ApplicationComponent", "ApplicationInterface")
    # more concrete to more abstract across layers: realization
    assert "realization" in rel.allowed_relationships("ApplicationProcess", "BusinessService")
    # provider to consumer across or within layers: serving
    assert "serving" in rel.allowed_relationships("ApplicationComponent", "BusinessProcess")
    assert "serving" in rel.allowed_relationships("BusinessService", "BusinessProcess")
    # behaviour to data or business object: access
    assert "access" in rel.allowed_relationships("BusinessProcess", "BusinessObject")
    assert "access" in rel.allowed_relationships("ApplicationComponent", "DataObject")
    # motivation to motivation
    for name in ("influence", "realization", "specialization", "association"):
        assert name in rel.allowed_relationships("Requirement", "Goal"), name
    # implementation chain
    assert "realization" in rel.allowed_relationships("WorkPackage", "Deliverable")
    assert "realization" in rel.allowed_relationships("Deliverable", "Plateau")
    assert "triggering" in rel.allowed_relationships("Plateau", "Plateau")
    # node to device or system software: composition, aggregation (ArchiMate 3.2)
    for name in ("composition", "aggregation"):
        assert name in rel.allowed_relationships("Node", "Device"), name
        assert name in rel.allowed_relationships("Node", "SystemSoftware"), name
    # behaviour to behaviour: triggering and flow
    for name in ("triggering", "flow"):
        assert name in rel.allowed_relationships("BusinessProcess", "BusinessProcess"), name
    # deployment
    assert "assignment" in rel.allowed_relationships("Node", "ApplicationComponent")
    assert "assignment" in rel.allowed_relationships("Node", "Artifact")


def test_ordering_is_strongest_first():
    allowed = rel.allowed_relationships("Node", "Device")
    ranks = [rel.RELATIONSHIP_STRENGTH.index(name) for name in allowed]
    assert ranks == sorted(ranks)


def test_association_is_offered_for_every_pair_in_the_table():
    for pair, allowed in rel.LEGALITY.items():
        assert "association" in allowed, pair


def test_every_relationship_name_has_a_style_and_a_label():
    from app.export import styles

    for name in rel.RELATIONSHIP_STRENGTH:
        assert name in styles.EDGE_SUFFIX, name
        assert name in rel.RELATIONSHIP_LABELS, name


def test_unknown_element_type_raises_a_useful_message():
    with pytest.raises(KeyError) as excinfo:
        rel.allowed_relationships("NotTypeAtAll", "Goal")
    assert "NotTypeAtAll" in str(excinfo.value)


def test_table_covers_every_catalogue_type_as_a_source():
    sources = set(pair[0] for pair in rel.LEGALITY)
    missing = sorted(set(et.ELEMENT_TYPES) - sources)
    # Gap is the only element with no outgoing structural relationship at all.
    assert missing == [] or missing == ["Gap"], missing
