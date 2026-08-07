"""The three tab files must be paste-able into Dataiku without editing.

SPEC.md section 13: "The build must include a check that these three files never
reference each other by URL, so that pasting them into the three Dataiku tabs
works without editing."
"""

import os
import re

import pytest

REPO_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
FRONTEND = os.path.join(REPO_ROOT, "frontend")

TAB_FILES = ("body.html", "app.css", "app.js")


def read(name):
    with open(os.path.join(FRONTEND, name), "r", encoding="utf-8") as handle:
        return handle.read()


def code_only(source):
    """Strip comments so the rules apply to code, not to the notes explaining them."""
    source = re.sub(r"<!--.*?-->", "", source, flags=re.S)
    source = re.sub(r"/\*.*?\*/", "", source, flags=re.S)
    source = re.sub(r"^\s*//.*$", "", source, flags=re.M)
    return source


@pytest.mark.parametrize("name", TAB_FILES)
def test_tab_file_exists(name):
    assert os.path.exists(os.path.join(FRONTEND, name))


@pytest.mark.parametrize("name", TAB_FILES)
def test_no_tab_file_references_another(name):
    source = code_only(read(name))
    for other in TAB_FILES:
        if other == name:
            continue
        assert other not in source, "%s references %s" % (name, other)


@pytest.mark.parametrize("name", TAB_FILES)
def test_no_tab_file_requests_anything_external(name):
    source = code_only(read(name))
    for scheme in ("http://", "https://", "//cdn", "cdnjs", "unpkg", "googleapis"):
        assert scheme not in source, "%s reaches outside for %s" % (name, scheme)


def test_body_html_is_a_fragment_not_a_document():
    source = code_only(read("body.html")).lower()
    # Word-bounded: <header> is fine, <head> is not.
    for tag in ("html", "head", "body", "link", "script"):
        assert not re.search(r"<%s[\s>/]" % tag, source), (
            "body.html must be a body fragment, found <%s>" % tag
        )
    assert "<!doctype" not in source


def test_app_js_resolves_the_backend_through_the_helper():
    source = read("app.js")
    assert "function backendUrl(" in source
    assert "getWebAppBackendUrl" in source
    # Every request must go through the helper; no bare fetch("/api/...").
    bare = re.findall(r"fetch\(\s*[\"'`]", source)
    assert bare == [], "app.js calls fetch() with a literal URL"
    assert source.count("fetch(backendUrl(") == 1


def test_app_js_never_hardcodes_the_api_prefix_outside_request_paths():
    source = read("app.js")
    # Paths are passed to request(), which passes them to backendUrl(). What must
    # not appear is an absolute origin or a duplicated prefix.
    assert "window.location.origin" not in source
    assert "/api/api/" not in source


def test_app_css_is_scoped_so_it_cannot_disturb_the_dss_page():
    source = code_only(read("app.css"))
    rules = [line.strip() for line in source.splitlines() if line.strip().endswith("{")]
    unscoped = [
        rule for rule in rules
        if not rule.startswith("#am-app") and not rule.startswith("@")
    ]
    assert unscoped == [], unscoped


def test_local_layout_is_the_only_file_that_wires_the_three_together():
    wrapper = read("local_layout.html")
    assert "{{BODY}}" in wrapper
    assert "app.css" in wrapper
    assert "app.js" in wrapper


def test_every_element_id_used_by_app_js_exists_in_body_html():
    """A $("id") must resolve, either from the fragment or from a node app.js made."""
    body = read("body.html")
    script = read("app.js")
    referenced = set(re.findall(r"\$\(\"([^\"]+)\"\)", script))
    present = set(re.findall(r'id="([^"]+)"', body))
    # Ids app.js creates itself, e.g. el("h3", { id: "am-connect-subject" }).
    created = set(re.findall(r'id:\s*"([^"]+)"', script))
    missing = sorted(referenced - present - created)
    assert missing == [], missing


def test_every_input_has_a_label_or_an_aria_label():
    """Accessibility: SPEC.md section 13 asks for real labels."""
    body = read("body.html")
    controls = re.findall(r"<(input|textarea|select)\b[^>]*>", body)
    for match in re.finditer(r"<(?:input|textarea|select)\b([^>]*)>", body):
        attributes = match.group(1)
        control_id = re.search(r'id="([^"]+)"', attributes)
        has_aria = "aria-label" in attributes
        has_label = bool(control_id) and ('for="%s"' % control_id.group(1)) in body
        assert has_aria or has_label, match.group(0)
    assert controls  # the fixture would be vacuous otherwise
