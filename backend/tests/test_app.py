def test_index_serves_the_ui_without_cache(client):
    response = client.get("/")
    assert response.status_code == 200
    assert '<script type="module" src="/static/js/main.js">' in response.text
    assert response.headers["cache-control"] == "no-cache"


def test_static_modules_are_served_as_javascript(client):
    response = client.get("/static/js/main.js")
    assert response.status_code == 200
    assert "javascript" in response.headers["content-type"]


def test_api_responses_are_not_marked_no_cache(client):
    assert "cache-control" not in client.get("/api/categories").headers
