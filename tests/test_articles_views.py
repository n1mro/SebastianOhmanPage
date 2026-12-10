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


def test_list_shows_published_newest_first_in_swedish(client):
    html = client.get("/sv/artiklar/").content.decode()
    assert html.index("Bara svenska") < html.index("Första artikeln")


def test_list_hides_drafts(client):
    html = client.get("/sv/artiklar/").content.decode()
    assert "Utkast" not in html
    assert "hemlig" not in html


def test_english_list_marks_swedish_only_article(client):
    html = client.get("/en/articles/").content.decode()
    assert "Bara svenska" in html
    assert 'lang="sv"' in html
    assert "Only available in" in html
    assert "First article" in html


def test_swedish_list_has_no_untranslated_marker(client):
    assert "Endast tillgänglig på" not in client.get("/sv/artiklar/").content.decode()


def test_detail_renders_markdown_and_highlighting(client):
    html = client.get("/sv/artiklar/first-article/").content.decode()
    assert "Första artikeln" in html
    assert 'class="highlight"' in html


def test_detail_language_switcher_goes_to_counterpart(client):
    html = client.get("/sv/artiklar/first-article/").content.decode()
    assert 'href="/en/articles/first-article/"' in html


def test_detail_of_draft_is_404(client):
    assert client.get("/sv/artiklar/draft-article/").status_code == 404


def test_detail_unknown_slug_is_404(client):
    assert client.get("/sv/artiklar/nope/").status_code == 404


def test_detail_missing_translation_shows_other_language_with_notice(client):
    response = client.get("/en/articles/only-swedish/")
    assert response.status_code == 200
    html = response.content.decode()
    assert "Bara svenska" in html
    assert "Only available in" in html


def test_tag_page_filters_articles(client):
    html = client.get("/sv/artiklar/tagg/django/").content.decode()
    assert "Första artikeln" in html
    assert "Bara svenska" not in html


def test_unknown_tag_is_404(client):
    assert client.get("/sv/artiklar/tagg/hemlig/").status_code == 404


def test_feed_contains_published_translated_articles_only(client):
    response = client.get("/sv/artiklar/feed.xml")
    assert response.status_code == 200
    assert response["Content-Type"].startswith("application/rss+xml")
    body = response.content.decode()
    assert "Första artikeln" in body
    assert "Utkast" not in body
    en = client.get("/en/articles/feed.xml").content.decode()
    assert "First article" in en
    assert "Bara svenska" not in en


def test_feed_links_are_absolute_and_localized(client):
    body = client.get("/sv/artiklar/feed.xml").content.decode()
    assert "http://testserver/sv/artiklar/first-article/" in body


def test_home_lists_latest_articles(client):
    html = client.get("/sv/").content.decode()
    assert "Första artikeln" in html
    assert "Utkast" not in html
