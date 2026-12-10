import shutil
from datetime import date
from pathlib import Path

import pytest

from apps.content.loader import ContentError, load_content

FIXTURES = Path(__file__).parent / "fixtures" / "content_ok"


@pytest.fixture
def index():
    return load_content(FIXTURES)


@pytest.fixture
def content_copy(tmp_path):
    """A writable copy of the valid fixtures, for breaking on purpose."""
    target = tmp_path / "content"
    shutil.copytree(FIXTURES, target)
    return target


def write(path: Path, text: str) -> Path:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text, encoding="utf-8")
    return path


VALID_META = "title: T\ndate: 2026-01-01\ntags: [a]\nstatus: published\nsummary: S\n"


def test_loads_article_metadata_and_body(index):
    article = index.get("article", "first-article", "sv")
    assert article.title == "Första artikeln"
    assert article.date == date(2026, 11, 20)
    assert article.tags == ("python", "django")
    assert article.summary == "Svensk sammanfattning."
    assert 'print("hej")' in article.body
    assert article.path.name == "index.sv.md"


def test_drafts_are_never_exposed(index):
    assert index.get("article", "draft-article", "sv") is None
    assert all(d.status == "published" for d in index.documents)
    assert "hemlig" not in index.tags("sv")
    titles = [d.title for d, _ in index.listing("article", "sv")]
    assert "Utkast" not in titles


def test_listing_newest_first_and_marks_untranslated(index):
    en = index.listing("article", "en")
    assert [(d.slug, translated) for d, translated in en] == [
        ("only-swedish", False),
        ("first-article", True),
    ]
    assert en[0][0].lang == "sv"  # falls back to the language it exists in


def test_languages_for_slug(index):
    assert index.languages_for("article", "first-article") == ("sv", "en")
    assert index.languages_for("article", "only-swedish") == ("sv",)


def test_tags_are_counted_per_language(index):
    assert index.tags("sv") == {"python": 2, "django": 1}
    assert index.tags("en") == {"python": 1, "django": 1}


def test_pages_load(index):
    assert index.get("page", "about", "en").title == "About (en)"


def test_course_lessons_ordered_and_without_drafts(index):
    lessons = index.lessons("intro", "sv")
    assert [(lesson.order, lesson.slug) for lesson in lessons] == [(1, "variables"), (2, "loops")]
    assert all(lesson.course == "intro" for lesson in lessons)
    assert index.get("course", "intro", "en").title == "Intro (en)"


def test_lesson_links_to_articles(index):
    lesson = index.lessons("intro", "sv")[0]
    assert lesson.articles == ("first-article",)
    assert [a.slug for a in index.linked_articles(lesson, "sv")] == ["first-article"]


def test_skills_and_learning(index):
    group = index.skills[0]
    assert group.title["sv"] == "Backend"
    assert [(s.name, s.level) for s in group.skills] == [("Django", 3), ("Python", 4)]
    assert group.skills[0].articles == ("first-article",)
    assert [item.status for item in index.learning] == ["nu", "näst", "senare"]
    assert index.learning[0].title["en"] == "Deepen Django"


def test_missing_content_dir_gives_empty_index(tmp_path):
    index = load_content(tmp_path / "nope")
    assert index.documents == ()
    assert index.skills == ()


# --- invalid content must fail loudly and name the file -------------------------------


def test_missing_required_field_names_file(content_copy):
    bad = write(
        content_copy / "articles" / "first-article" / "index.sv.md",
        "---\ntitle: X\ndate: 2026-01-01\ntags: []\nstatus: published\n---\nbody",
    )
    with pytest.raises(ContentError) as err:
        load_content(content_copy)
    assert str(bad) in str(err.value)
    assert "summary" in str(err.value)


@pytest.mark.parametrize(
    ("line", "needle"),
    [
        ("status: public", "status"),
        ("date: not-a-date", "date"),
        ("tags: python", "tags"),
        ("title: ''", "title"),
        ("surprise: 1", "surprise"),
    ],
)
def test_invalid_metadata_values(content_copy, line, needle):
    meta = {ln.split(":")[0]: ln for ln in VALID_META.strip().splitlines()}
    meta[line.split(":")[0]] = line
    bad = write(
        content_copy / "articles" / "only-swedish" / "index.sv.md",
        "---\n" + "\n".join(meta.values()) + "\n---\nbody",
    )
    with pytest.raises(ContentError) as err:
        load_content(content_copy)
    assert str(bad) in str(err.value)
    assert needle in str(err.value)


def test_broken_yaml_names_file(content_copy):
    bad = write(
        content_copy / "articles" / "only-swedish" / "index.sv.md",
        "---\ntitle: [unclosed\n---\nbody",
    )
    with pytest.raises(ContentError, match="index.sv.md") as err:
        load_content(content_copy)
    assert str(bad) in str(err.value)


def test_missing_frontmatter_names_file(content_copy):
    bad = write(content_copy / "articles" / "only-swedish" / "index.sv.md", "just text")
    with pytest.raises(ContentError) as err:
        load_content(content_copy)
    assert str(bad) in str(err.value)


def test_unknown_language_suffix(content_copy):
    bad = write(
        content_copy / "articles" / "only-swedish" / "index.de.md",
        f"---\n{VALID_META}---\nbody",
    )
    with pytest.raises(ContentError) as err:
        load_content(content_copy)
    assert str(bad) in str(err.value)


def test_bad_slug_folder_name(content_copy):
    write(content_copy / "articles" / "Bad Slug" / "index.sv.md", f"---\n{VALID_META}---\nx")
    with pytest.raises(ContentError, match="Bad Slug"):
        load_content(content_copy)


def test_lesson_order_must_match_between_languages(content_copy):
    lessons = content_copy / "courses" / "intro" / "lessons"
    (lessons / "02-loops.en.md").rename(lessons / "05-loops.en.md")
    with pytest.raises(ContentError, match="loops"):
        load_content(content_copy)


def test_duplicate_lesson_number(content_copy):
    lessons = content_copy / "courses" / "intro" / "lessons"
    write(lessons / "01-other.sv.md", f"---\n{VALID_META}---\nx")
    with pytest.raises(ContentError, match="01"):
        load_content(content_copy)


def test_lesson_without_course_file(content_copy):
    (content_copy / "courses" / "intro" / "course.sv.md").unlink()
    (content_copy / "courses" / "intro" / "course.en.md").unlink()
    with pytest.raises(ContentError, match="intro"):
        load_content(content_copy)


def test_draft_course_hides_its_lessons(content_copy):
    for lang in ("sv", "en"):
        path = content_copy / "courses" / "intro" / f"course.{lang}.md"
        path.write_text(path.read_text(encoding="utf-8").replace("published", "draft"), "utf-8")
    index = load_content(content_copy)
    assert index.get("course", "intro", "sv") is None
    assert index.lessons("intro", "sv") == ()


def test_unknown_article_reference(content_copy):
    skills = content_copy / "skills.yaml"
    skills.write_text(
        skills.read_text(encoding="utf-8").replace("[first-article]", "[nope]"), "utf-8"
    )
    with pytest.raises(ContentError, match="nope") as err:
        load_content(content_copy)
    assert "skills.yaml" in str(err.value)


def test_learning_status_must_be_known(content_copy):
    path = content_copy / "learning.yaml"
    path.write_text(path.read_text(encoding="utf-8").replace("status: nu", "status: nyss"), "utf-8")
    with pytest.raises(ContentError, match="status") as err:
        load_content(content_copy)
    assert "learning.yaml" in str(err.value)


def test_skill_level_range(content_copy):
    path = content_copy / "skills.yaml"
    path.write_text(path.read_text(encoding="utf-8").replace("level: 3", "level: 9"), "utf-8")
    with pytest.raises(ContentError, match="level"):
        load_content(content_copy)


def test_yaml_text_needs_all_languages(content_copy):
    path = content_copy / "learning.yaml"
    path.write_text(
        path.read_text(encoding="utf-8").replace("{sv: HTMX, en: HTMX}", "{sv: HTMX}"), "utf-8"
    )
    with pytest.raises(ContentError, match="en"):
        load_content(content_copy)


def test_lessons_with_same_slug_in_different_courses_do_not_collide(content_copy):
    for lang in ("sv", "en"):
        write(content_copy / "courses" / "other" / f"course.{lang}.md", f"---\n{VALID_META}---\nx")
        write(
            content_copy / "courses" / "other" / "lessons" / f"01-variables.{lang}.md",
            f"---\n{VALID_META.replace('title: T', 'title: Other lesson')}---\nx",
        )
    index = load_content(content_copy)
    assert index.get_lesson("intro", "variables", "sv").title == "Variables (sv)"
    assert index.get_lesson("other", "variables", "sv").title == "Other lesson"


def test_lesson_listing_in_order_with_fallback(content_copy):
    (content_copy / "courses" / "intro" / "lessons" / "02-loops.en.md").unlink()
    index = load_content(content_copy)
    entries = index.lesson_listing("intro", "en")
    assert [(d.slug, d.lang, translated) for d, translated in entries] == [
        ("variables", "en", True),
        ("loops", "sv", False),
    ]


def test_lesson_listing_excludes_drafts(index):
    assert [d.slug for d, _ in index.lesson_listing("intro", "sv")] == ["variables", "loops"]


def test_course_draft_in_one_language_keeps_other_language_lessons(content_copy):
    path = content_copy / "courses" / "intro" / "course.sv.md"
    path.write_text(path.read_text(encoding="utf-8").replace("published", "draft"), "utf-8")
    index = load_content(content_copy)
    assert index.get("course", "intro", "sv") is None
    assert index.get("course", "intro", "en") is not None
    assert [d.slug for d in index.lessons("intro", "en")] == ["variables", "loops"]
    # The Swedish lessons are still published, so they fall back / stay reachable too.
    assert [d.slug for d, _ in index.lesson_listing("intro", "en")] == ["variables", "loops"]
