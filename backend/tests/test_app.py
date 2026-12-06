import re

import pytest


def test_index_serves_the_ui_without_cache(client):
    response = client.get("/")
    assert response.status_code == 200
    assert '<script type="module" src="/static/js/main.js">' in response.text
    assert response.headers["cache-control"] == "no-cache"


def test_static_modules_are_served_as_javascript(client):
    response = client.get("/static/js/main.js")
    assert response.status_code == 200
    assert "javascript" in response.headers["content-type"]


def test_api_responses_are_never_stored(client):
    assert client.get("/api/categories").headers["cache-control"] == "no-store"


def test_page_loads_scripts_and_styles_only_from_this_server(client):
    sources = re.findall(r'<(?:script|link)[^>]+(?:src|href)="([^"]+)"', client.get("/").text)
    assert sources and all(source.startswith("/static/") for source in sources)
    assert client.get("/static/vendor/chart.umd.js").status_code == 200


@pytest.mark.parametrize("path", ["/", "/static/js/main.js", "/api/categories", "/api/accounts/999"])
def test_every_response_carries_security_headers(client, path):
    headers = client.get(path).headers
    csp = dict(directive.strip().split(" ", 1) for directive in headers["content-security-policy"].split(";"))
    assert csp["default-src"] == "'self'" and "script-src" not in csp
    assert (csp["frame-ancestors"], csp["object-src"], csp["base-uri"]) == ("'none'", "'none'", "'none'")
    assert headers["x-content-type-options"] == "nosniff"
    assert headers["x-frame-options"] == "DENY"
    assert headers["referrer-policy"] == "no-referrer"
    assert headers["strict-transport-security"].startswith("max-age=")


def test_errors_carry_security_headers(anonymous_client):
    response = anonymous_client.get("/api/accounts")
    assert response.status_code == 401
    assert response.headers["x-frame-options"] == "DENY"


@pytest.mark.parametrize("path", ["/docs", "/redoc", "/openapi.json"])
def test_api_documentation_is_not_published(anonymous_client, path):
    assert anonymous_client.get(path).status_code == 404
