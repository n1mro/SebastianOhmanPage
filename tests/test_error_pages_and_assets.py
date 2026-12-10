import pytest
from django.test import Client, RequestFactory, override_settings
from django.views.defaults import server_error

from apps.content import services

from .test_content_loader import FIXTURES


@pytest.fixture(autouse=True)
def fixture_content():
    services.get_index.cache_clear()
    with override_settings(CONTENT_DIR=FIXTURES):
        yield
    services.get_index.cache_clear()


@pytest.fixture
def client():
    return Client(raise_request_exception=False)


# --- error pages -----------------------------------------------------------------------


@pytest.mark.parametrize(
    ("path", "lang", "text"),
    [
        ("/sv/finns-inte/", "sv", "Sidan hittades inte"),
        ("/en/does-not-exist/", "en", "Page not found"),
        ("/sv/artiklar/nope/", "sv", "Sidan hittades inte"),
    ],
)
def test_404_is_a_styled_translated_page(client, path, lang, text):
    response = client.get(path)
    assert response.status_code == 404
    html = response.content.decode()
    assert text in html
    assert f'<html lang="{lang}">' in html
    assert "/static/css/site.css" in html  # same layout as the rest of the site
    assert 'name="robots" content="noindex"' in html
    assert 'rel="canonical"' not in html  # an error page must not claim a canonical URL


def test_404_language_switcher_goes_to_the_other_home(client):
    html = client.get("/sv/finns-inte/").content.decode()
    assert 'href="/en/"' in html
    assert "/en/finns-inte/" not in html


def test_500_is_a_standalone_page():
    response = server_error(RequestFactory().get("/sv/"))
    assert response.status_code == 500
    body = response.content.decode()
    assert "Något gick fel" in body
    assert "Something went wrong" in body
    assert "/static/" not in body  # must not depend on the static pipeline


# --- article assets --------------------------------------------------------------------


def test_article_image_is_served_next_to_the_article(client):
    response = client.get("/sv/artiklar/first-article/bild.png")
    assert response.status_code == 200
    assert response["Content-Type"] == "image/png"
    assert client.get("/en/articles/first-article/bild.png").status_code == 200


def test_relative_image_in_markdown_resolves_to_the_asset(client):
    html = client.get("/sv/artiklar/first-article/").content.decode()
    assert '<img src="bild.png" alt="Exempelbild"' in html


@pytest.mark.parametrize(
    "path",
    [
        "/sv/artiklar/first-article/index.sv.md",  # sources are not downloadable
        "/sv/artiklar/first-article/index.en.md",
        "/sv/artiklar/first-article/notes.txt",  # extension not allowed
        "/sv/artiklar/first-article/missing.png",
        "/sv/artiklar/nope/bild.png",
        "/sv/artiklar/draft-article/bild.png",  # drafts expose nothing
        "/sv/artiklar/first-article/..%2Fdraft-article%2Fbild.png",
        "/sv/artiklar/first-article/%2e%2e/draft-article/index.sv.md",
    ],
)
def test_assets_that_must_not_be_served(client, path):
    assert client.get(path).status_code == 404


def test_svg_assets_are_sandboxed(tmp_path, client):
    import shutil

    content = tmp_path / "content"
    shutil.copytree(FIXTURES, content)
    (content / "articles" / "first-article" / "diagram.svg").write_text(
        "<svg xmlns='http://www.w3.org/2000/svg'/>", encoding="utf-8"
    )
    with override_settings(CONTENT_DIR=content):
        services.get_index.cache_clear()
        response = client.get("/sv/artiklar/first-article/diagram.svg")
    assert response.status_code == 200
    assert "sandbox" in response["Content-Security-Policy"]
