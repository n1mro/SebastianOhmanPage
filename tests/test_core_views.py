import pytest
from django.test import Client


@pytest.fixture
def client():
    return Client()


def test_root_redirects_to_default_language(client):
    response = client.get("/")
    assert response.status_code == 302
    assert response["Location"] == "/sv/"


@pytest.mark.parametrize("lang", ["sv", "en"])
def test_home_renders_in_both_languages(client, lang):
    response = client.get(f"/{lang}/")
    assert response.status_code == 200
    assert f'<html lang="{lang}">'.encode() in response.content


def test_language_switcher_links_to_counterpart(client):
    html = client.get("/sv/").content.decode()
    assert 'href="/en/"' in html
    html = client.get("/en/").content.decode()
    assert 'href="/sv/"' in html


def test_home_sets_no_cookies(client):
    assert not client.get("/sv/").cookies


def test_ui_strings_are_translated(client):
    assert "Välkommen" in client.get("/sv/").content.decode()
    assert "Welcome" in client.get("/en/").content.decode()


def test_language_switcher_shows_native_language_names(client):
    assert ">English<" in client.get("/sv/").content.decode()
    assert ">Svenska<" in client.get("/en/").content.decode()


@pytest.mark.parametrize("accept_language", ["en-US,en;q=0.9", "sv-SE,sv", "de", ""])
def test_root_always_redirects_to_swedish_regardless_of_browser_language(client, accept_language):
    response = client.get("/", headers={"Accept-Language": accept_language})
    assert response.status_code == 302
    assert response["Location"] == "/sv/"


def test_explicit_english_url_is_not_redirected(client):
    assert client.get("/en/", headers={"Accept-Language": "sv"}).status_code == 200
