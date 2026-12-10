import pytest
from django.test import Client, override_settings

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
    return Client()


def test_about_page_in_both_languages(client):
    sv = client.get("/sv/om-mig/").content.decode()
    en = client.get("/en/about/").content.decode()
    assert "About (sv)" in sv and "Om mig." in sv
    assert "About (en)" in en


def test_about_language_switcher(client):
    assert 'href="/en/about/"' in client.get("/sv/om-mig/").content.decode()
    assert 'href="/sv/om-mig/"' in client.get("/en/about/").content.decode()


def test_about_missing_is_404(tmp_path, client):
    with override_settings(CONTENT_DIR=tmp_path):
        services.get_index.cache_clear()
        assert client.get("/sv/om-mig/").status_code == 404


def test_about_falls_back_to_other_language_with_notice(tmp_path, client):
    import shutil

    content = tmp_path / "content"
    shutil.copytree(FIXTURES, content)
    (content / "pages" / "about.en.md").unlink()
    with override_settings(CONTENT_DIR=content):
        services.get_index.cache_clear()
        html = client.get("/en/about/").content.decode()
        assert "About (sv)" in html
        assert "Only available in" in html


def test_skills_page_groups_levels_and_links(client):
    html = client.get("/sv/kunskaper/").content.decode()
    assert "Backend" in html
    assert html.index("Django") < html.index("Python")
    assert "Nivå 3 av 5" in html
    assert 'href="/sv/artiklar/first-article/"' in html
    assert "Första artikeln" in html


def test_skills_page_english(client):
    html = client.get("/en/skills/").content.decode()
    assert "Level 3 of 5" in html
    assert 'href="/en/articles/first-article/"' in html


def test_skills_page_empty_state(tmp_path, client):
    with override_settings(CONTENT_DIR=tmp_path):
        services.get_index.cache_clear()
        response = client.get("/sv/kunskaper/")
        assert response.status_code == 200
        assert "Inga kunskaper" in response.content.decode()


def test_learning_page_has_three_lists_in_order(client):
    html = client.get("/sv/larresa/").content.decode()
    assert html.index("Fördjupa Django") < html.index("HTMX") < html.index("Rust")
    assert html.index("Lär mig nu") < html.index("Näst på tur") < html.index("Vill lära mig senare")


def test_learning_page_english(client):
    html = client.get("/en/learning/").content.decode()
    assert "Deepen Django" in html
    assert "Learning now" in html


def test_header_links_to_pages(client):
    html = client.get("/sv/").content.decode()
    for href in ("/sv/om-mig/", "/sv/kunskaper/", "/sv/larresa/"):
        assert f'href="{href}"' in html


def test_home_shows_learning_now_and_intro(client):
    html = client.get("/sv/").content.decode()
    assert "Fördjupa Django" in html
    assert "Om mig (sv)." in html
    assert "Rust" not in html
