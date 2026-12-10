import shutil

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


def test_course_list(client):
    html = client.get("/sv/kurser/").content.decode()
    assert "Intro (sv)" in html
    assert 'href="/sv/kurser/intro/"' in html
    assert "Kurs (sv)." in html


def test_course_list_english(client):
    html = client.get("/en/courses/").content.decode()
    assert "Intro (en)" in html


def test_course_page_lists_lessons_in_order_without_drafts(client):
    html = client.get("/sv/kurser/intro/").content.decode()
    assert html.index("Variables (sv)") < html.index("Loops (sv)")
    assert "Dold lektion" not in html
    assert 'href="/sv/kurser/intro/variables/"' in html


def test_course_page_unknown_is_404(client):
    assert client.get("/sv/kurser/nope/").status_code == 404


def test_lesson_page_renders_body_and_navigation(client):
    html = client.get("/sv/kurser/intro/variables/").content.decode()
    assert "Lektion ett." in html
    assert 'href="/sv/kurser/intro/loops/"' in html  # next
    assert 'rel="next"' in html
    assert 'rel="prev"' not in html  # first lesson has no previous


def test_last_lesson_has_previous_but_no_next(client):
    html = client.get("/sv/kurser/intro/loops/").content.decode()
    assert 'rel="prev"' in html
    assert 'href="/sv/kurser/intro/variables/"' in html
    assert 'rel="next"' not in html


def test_draft_lesson_is_404_and_skipped_by_navigation(client):
    assert client.get("/sv/kurser/intro/secret/").status_code == 404
    html = client.get("/sv/kurser/intro/loops/").content.decode()
    assert "secret" not in html


def test_lesson_links_to_articles(client):
    html = client.get("/sv/kurser/intro/variables/").content.decode()
    assert 'href="/sv/artiklar/first-article/"' in html
    assert "Första artikeln" in html


def test_lesson_language_switcher(client):
    html = client.get("/sv/kurser/intro/variables/").content.decode()
    assert 'href="/en/courses/intro/variables/"' in html


def test_lesson_of_unknown_course_is_404(client):
    assert client.get("/sv/kurser/nope/variables/").status_code == 404


def test_lesson_missing_translation_falls_back_with_notice(tmp_path, client):
    content = tmp_path / "content"
    shutil.copytree(FIXTURES, content)
    (content / "courses" / "intro" / "lessons" / "02-loops.en.md").unlink()
    with override_settings(CONTENT_DIR=content):
        services.get_index.cache_clear()
        course = client.get("/en/courses/intro/").content.decode()
        assert "Loops (sv)" in course
        assert "Only available in" in course
        lesson = client.get("/en/courses/intro/loops/").content.decode()
        assert "Only available in" in lesson
        assert "Lektion två." in lesson


def test_draft_course_is_hidden_with_its_lessons(tmp_path, client):
    content = tmp_path / "content"
    shutil.copytree(FIXTURES, content)
    for lang in ("sv", "en"):
        path = content / "courses" / "intro" / f"course.{lang}.md"
        path.write_text(path.read_text(encoding="utf-8").replace("published", "draft"), "utf-8")
    with override_settings(CONTENT_DIR=content):
        services.get_index.cache_clear()
        assert "Intro" not in client.get("/sv/kurser/").content.decode()
        assert client.get("/sv/kurser/intro/").status_code == 404
        assert client.get("/sv/kurser/intro/variables/").status_code == 404


def test_header_links_to_articles_and_courses(client):
    html = client.get("/sv/").content.decode()
    assert 'href="/sv/artiklar/"' in html
    assert 'href="/sv/kurser/"' in html
