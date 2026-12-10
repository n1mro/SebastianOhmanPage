import re
import xml.etree.ElementTree as ET

import pytest
from django.test import Client, override_settings

from apps.content import services

from .test_content_loader import FIXTURES

NS = {
    "sm": "http://www.sitemaps.org/schemas/sitemap/0.9",
    "xhtml": "http://www.w3.org/1999/xhtml",
}


@pytest.fixture(autouse=True)
def fixture_content():
    services.get_index.cache_clear()
    with override_settings(CONTENT_DIR=FIXTURES):
        yield
    services.get_index.cache_clear()


@pytest.fixture
def client():
    return Client()


def sitemap_entries(client):
    response = client.get("/sitemap.xml")
    assert response.status_code == 200
    root = ET.fromstring(response.content)
    entries = {}
    for url in root.findall("sm:url", NS):
        loc = url.find("sm:loc", NS).text
        alternates = {
            link.get("hreflang"): link.get("href") for link in url.findall("xhtml:link", NS)
        }
        entries[loc] = alternates
    return entries


def meta(html, attr, name):
    match = re.search(rf'<meta {attr}="{re.escape(name)}" content="([^"]*)"', html)
    return match.group(1) if match else None


# --- sitemap ---------------------------------------------------------------------------


def test_sitemap_lists_published_content_in_both_languages(client):
    entries = sitemap_entries(client)
    for path in (
        "/sv/",
        "/en/",
        "/sv/artiklar/first-article/",
        "/en/articles/first-article/",
        "/sv/kurser/intro/",
        "/en/courses/intro/variables/",
        "/sv/om-mig/",
        "/sv/kunskaper/",
        "/en/learning/",
    ):
        assert f"http://testserver{path}" in entries, path


def test_sitemap_never_contains_drafts(client):
    body = client.get("/sitemap.xml").content.decode()
    assert "draft-article" not in body
    assert "secret" not in body


def test_sitemap_lists_single_language_content_only_in_its_language(client):
    entries = sitemap_entries(client)
    assert "http://testserver/sv/artiklar/only-swedish/" in entries
    assert "http://testserver/en/articles/only-swedish/" not in entries
    assert set(entries["http://testserver/sv/artiklar/only-swedish/"]) == {"sv", "x-default"}


def test_sitemap_has_hreflang_alternates_and_x_default(client):
    alternates = sitemap_entries(client)["http://testserver/sv/artiklar/first-article/"]
    assert alternates["sv"] == "http://testserver/sv/artiklar/first-article/"
    assert alternates["en"] == "http://testserver/en/articles/first-article/"
    assert alternates["x-default"] == "http://testserver/sv/artiklar/first-article/"


def test_robots_txt_points_to_sitemap(client):
    response = client.get("/robots.txt")
    assert response.status_code == 200
    assert response["Content-Type"].startswith("text/plain")
    assert "Sitemap: http://testserver/sitemap.xml" in response.content.decode()


# --- share metadata --------------------------------------------------------------------


def test_article_has_open_graph_and_canonical(client):
    html = client.get("/sv/artiklar/first-article/").content.decode()
    assert meta(html, "property", "og:title") == "Första artikeln"
    assert meta(html, "property", "og:description") == "Svensk sammanfattning."
    assert meta(html, "property", "og:type") == "article"
    assert meta(html, "property", "og:url") == "http://testserver/sv/artiklar/first-article/"
    assert meta(html, "property", "og:locale") == "sv_SE"
    assert meta(html, "property", "og:locale:alternate") == "en_US"
    assert meta(html, "property", "article:published_time") == "2026-11-20"
    assert meta(html, "name", "twitter:card") == "summary"
    assert '<link rel="canonical" href="http://testserver/sv/artiklar/first-article/">' in html


def test_article_has_hreflang_alternates(client):
    html = client.get("/sv/artiklar/first-article/").content.decode()
    assert (
        '<link rel="alternate" hreflang="en" href="http://testserver/en/articles/first-article/">'
        in html
    )
    assert (
        '<link rel="alternate" hreflang="sv" href="http://testserver/sv/artiklar/first-article/">'
        in html
    )
    assert 'hreflang="x-default" href="http://testserver/sv/artiklar/first-article/"' in html


def test_fallback_article_points_canonical_at_its_own_language(client):
    html = client.get("/en/articles/only-swedish/").content.decode()
    assert '<link rel="canonical" href="http://testserver/sv/artiklar/only-swedish/">' in html
    assert 'hreflang="en"' not in html
    assert meta(html, "property", "og:locale") == "sv_SE"


def test_home_has_site_level_metadata(client):
    html = client.get("/sv/").content.decode()
    assert meta(html, "property", "og:type") == "website"
    assert meta(html, "property", "og:title") == "Min lärosajt"
    assert '<link rel="canonical" href="http://testserver/sv/">' in html
    assert 'hreflang="en" href="http://testserver/en/"' in html


def test_list_and_static_pages_have_specific_titles(client):
    assert meta(client.get("/sv/artiklar/").content.decode(), "property", "og:title") == "Artiklar"
    assert meta(client.get("/en/skills/").content.decode(), "property", "og:title") == "Skills"


@pytest.mark.parametrize(
    ("path", "og_title", "og_type"),
    [
        ("/sv/kurser/intro/", "Intro (sv)", "website"),
        ("/sv/kurser/intro/variables/", "Variables (sv)", "article"),
        ("/sv/om-mig/", "About (sv)", "website"),
    ],
)
def test_course_lesson_and_about_metadata(client, path, og_title, og_type):
    html = client.get(path).content.decode()
    assert meta(html, "property", "og:title") == og_title
    assert meta(html, "property", "og:type") == og_type


def test_metadata_is_html_escaped(tmp_path, client):
    article = tmp_path / "articles" / "x" / "index.sv.md"
    article.parent.mkdir(parents=True)
    article.write_text(
        "---\ntitle: 'Say \"hi\" <b>'\ndate: 2026-01-01\ntags: []\nstatus: published\n"
        "summary: 'A & B'\n---\nx",
        encoding="utf-8",
    )
    with override_settings(CONTENT_DIR=tmp_path):
        services.get_index.cache_clear()
        html = client.get("/sv/artiklar/x/").content.decode()
    assert 'content="Say &quot;hi&quot; &lt;b&gt;"' in html
    assert 'content="A &amp; B"' in html
