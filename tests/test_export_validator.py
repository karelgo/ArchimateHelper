"""The seven self-checks of SPEC.md section 12.

Every check gets a deliberately broken fixture, so a check that silently stopped
working would fail here rather than shipping a broken diagram.
"""

import re

import pytest

from app.export import drawio
from app.export.validator import ValidationError, validate_drawio
from app.model.schema import Element, ProjectModel, Relationship
from app.viewpoints import registry, selector


@pytest.fixture
def tiny_page(config):
    """One node serving one business process: the smallest interesting page."""
    model = ProjectModel.create("0123456789abcdef0123456789abcdef", config.now_iso())
    model.project.name = "Tiny"
    taken = set()
    component = Element.create("ApplicationComponent", "Claims platform", taken, source="answer:app_components")
    taken.add(component.id)
    process = Element.create("BusinessProcess", "Assess claim", taken, source="answer:bus_processes")
    taken.add(process.id)
    model.elements = [component, process]
    model.relationships = [
        Relationship.create("serving", component.id, process.id, taken)
    ]
    viewpoint = registry.get("application_usage")
    elements, relationships = selector.build_content(model, viewpoint)
    pages = selector.split_pages(viewpoint, elements, relationships)
    return pages, model


@pytest.fixture
def valid_xml(tiny_page, config):
    pages, model = tiny_page
    return drawio.build_drawio(pages, model, config), pages, model


def _expect_failure(xml, pages, model, fragment):
    with pytest.raises(ValidationError) as excinfo:
        validate_drawio(xml, pages, model)
    assert fragment in str(excinfo.value), str(excinfo.value)
    return str(excinfo.value)


def test_a_good_file_passes_every_check(valid_xml):
    xml, pages, model = valid_xml
    validate_drawio(xml, pages, model)  # must not raise


def test_check_1_rejects_malformed_xml(valid_xml):
    xml, pages, model = valid_xml
    broken = xml.replace("</root>", "")
    _expect_failure(broken, pages, model, "check 1 (parses)")


def test_check_1_rejects_a_file_with_no_pages(config, tiny_page):
    _, model = tiny_page
    broken = '<?xml version="1.0" encoding="UTF-8"?>\n<mxfile></mxfile>\n'
    _expect_failure(broken, [], model, "no <diagram> page")


def test_check_2_rejects_duplicate_cell_ids(valid_xml):
    xml, pages, model = valid_xml
    broken = xml.replace('id="n1"', 'id="n0"', 1)
    message = _expect_failure(broken, pages, model, "check 2 (duplicate ids)")
    assert "'n0'" in message


def test_check_3_rejects_an_edge_with_a_missing_endpoint(valid_xml):
    xml, pages, model = valid_xml
    broken = xml.replace('target="n1"', 'target="n99"', 1)
    message = _expect_failure(broken, pages, model, "check 3 (edge endpoints)")
    assert "n99" in message


def test_check_3_rejects_an_edge_with_no_source(valid_xml):
    xml, pages, model = valid_xml
    broken = re.sub(r'\ssource="n\d+"', "", xml, count=1)
    _expect_failure(broken, pages, model, "check 3 (edge endpoints)")


def test_check_4_rejects_overlapping_elements(valid_xml):
    xml, pages, model = valid_xml
    geometries = re.findall(r'<mxGeometry x="\d+" y="\d+" width="170" height="70"', xml)
    assert len(geometries) >= 2
    broken = xml.replace(geometries[1], geometries[0], 1)
    message = _expect_failure(broken, pages, model, "check 4 (overlap)")
    assert "overlap" in message


ELEMENT_GEOMETRY = r'<mxGeometry x="\d+" y="\d+" width="170" height="70"'


def test_check_5_rejects_an_element_past_the_right_edge(valid_xml):
    xml, pages, model = valid_xml
    broken = re.sub(
        ELEMENT_GEOMETRY,
        '<mxGeometry x="9000" y="150" width="170" height="70"',
        xml,
        count=1,
    )
    assert broken != xml
    _expect_failure(broken, pages, model, "check 5 (bounds)")


def test_check_5_rejects_a_negative_coordinate(valid_xml):
    xml, pages, model = valid_xml
    broken = re.sub(
        ELEMENT_GEOMETRY,
        '<mxGeometry x="-40" y="-40" width="170" height="70"',
        xml,
        count=1,
    )
    assert broken != xml
    _expect_failure(broken, pages, model, "check 5 (bounds)")


def test_check_5_rejects_a_runaway_vertical_layout(valid_xml):
    xml, pages, model = valid_xml
    broken = re.sub(
        ELEMENT_GEOMETRY,
        '<mxGeometry x="40" y="99000" width="170" height="70"',
        xml,
        count=1,
    )
    _expect_failure(broken, pages, model, "canvas limit")


def test_check_6_rejects_a_label_without_its_type_tag(valid_xml):
    xml, pages, model = valid_xml
    broken = xml.replace("&#171;ApplicationComponent&#187;", "").replace(
        "«ApplicationComponent»", ""
    )
    assert broken != xml
    _expect_failure(broken, pages, model, "check 6 (type tag)")


def test_check_7_rejects_an_illegal_relationship(valid_xml):
    xml, pages, model = valid_xml
    broken = xml.replace('archimateRelationship="serving"', 'archimateRelationship="composition"')
    message = _expect_failure(broken, pages, model, "check 7 (legality)")
    assert "composition is not legal" in message


def test_check_7_rejects_an_unmarked_fallback(valid_xml):
    xml, pages, model = valid_xml
    # Material -> Stakeholder has no legality entry, so leaving it marked "exact"
    # must fail.
    broken = xml.replace('archimateSourceType="ApplicationComponent"', 'archimateSourceType="Material"')
    broken = broken.replace('archimateTargetType="BusinessProcess"', 'archimateTargetType="Stakeholder"')
    _expect_failure(broken, pages, model, "check 7 (legality)")


def test_check_7_rejects_a_fallback_drawn_as_something_stronger(valid_xml):
    xml, pages, model = valid_xml
    broken = xml.replace('archimateLegality="exact"', 'archimateLegality="fallback-association"')
    message = _expect_failure(broken, pages, model, "check 7 (legality)")
    assert "rather than an association" in message


def test_check_7_accepts_a_properly_marked_fallback(config, tiny_page):
    pages, model = tiny_page
    taken = model.taken_ids()
    material = Element.create("Material", "Paper form", taken, source="answer:none")
    taken.add(material.id)
    stakeholder = Element.create("Stakeholder", "Claimant", taken, source="answer:none")
    model.elements.extend([material, stakeholder])
    model.relationships.append(
        Relationship(
            id="rel-deadbeef",
            type="association",
            source=material.id,
            target=stakeholder.id,
            legality="fallback-association",
            derived_from="user",
        )
    )
    viewpoint = registry.get("layered")
    elements, relationships = selector.build_content(model, viewpoint)
    layered = selector.split_pages(viewpoint, elements, relationships)
    xml = drawio.build_drawio(layered, model, config)  # validates inside
    assert 'archimateLegality="fallback-association"' in xml


def test_failures_name_the_page_and_the_cell(valid_xml):
    xml, pages, model = valid_xml
    broken = xml.replace('id="n1"', 'id="n0"', 1)
    with pytest.raises(ValidationError) as excinfo:
        validate_drawio(broken, pages, model)
    message = str(excinfo.value)
    assert "page 'Application Usage'" in message
    assert "cell 'n0'" in message


def test_duplicate_page_names_are_rejected(config, tiny_page):
    # Built by hand: the writer would not normally produce a duplicate tab name,
    # which is exactly why the check needs its own fixture.
    pages, model = tiny_page
    single = drawio.build_drawio(pages, model, config)
    body = single[single.index("  <diagram") : single.index("</mxfile>")]
    doubled = single.replace(body, body + body)
    _expect_failure(doubled, pages, model, "draw.io tab names must be unique")
