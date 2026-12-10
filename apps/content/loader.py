"""Content loader: reads Markdown and YAML from a directory into an in-memory index.

Pure Python on purpose (no Django imports) so it is easy to test. Any problem in the
content raises ContentError with a message that names the offending file.
"""

from __future__ import annotations

import re
from dataclasses import dataclass, field
from datetime import date, datetime
from pathlib import Path
from typing import Any

import frontmatter
import yaml

DEFAULT_LANGUAGES = ("sv", "en")
STATUSES = ("published", "draft")
LEARNING_STATUSES = ("nu", "näst", "senare")
META_FIELDS = {"title", "date", "tags", "status", "summary"}
OPTIONAL_META_FIELDS = {"articles"}

SLUG_RE = re.compile(r"^[a-z0-9]+(?:-[a-z0-9]+)*$")
LESSON_STEM_RE = re.compile(r"^(?P<order>\d{2})-(?P<slug>[a-z0-9]+(?:-[a-z0-9]+)*)$")
FILENAME_RE = re.compile(r"^(?P<stem>.+)\.(?P<lang>[a-z]{2})\.md$")


class ContentError(Exception):
    """Invalid content. The message always names the file (or folder) at fault."""


@dataclass(frozen=True)
class Document:
    kind: str  # "article" | "page" | "course" | "lesson"
    slug: str
    lang: str
    title: str
    date: date
    tags: tuple[str, ...]
    status: str
    summary: str
    body: str
    path: Path
    articles: tuple[str, ...] = ()
    course: str | None = None  # lessons only
    order: int | None = None  # lessons only


@dataclass(frozen=True)
class Skill:
    name: str
    level: int
    articles: tuple[str, ...] = ()


@dataclass(frozen=True)
class SkillGroup:
    id: str
    title: dict[str, str]
    skills: tuple[Skill, ...]


@dataclass(frozen=True)
class LearningItem:
    id: str
    status: str
    title: dict[str, str]


@dataclass(frozen=True)
class ContentIndex:
    """Published content only. Drafts are validated at load time and then dropped."""

    documents: tuple[Document, ...] = ()
    skills: tuple[SkillGroup, ...] = ()
    learning: tuple[LearningItem, ...] = ()
    languages: tuple[str, ...] = DEFAULT_LANGUAGES
    _by_key: dict[tuple[str, str, str], Document] = field(
        default_factory=dict, repr=False, compare=False
    )

    def __post_init__(self) -> None:
        self._by_key.update({(d.kind, _key_slug(d), d.lang): d for d in self.documents})

    def get(self, kind: str, slug: str, lang: str) -> Document | None:
        return self._by_key.get((kind, slug, lang))

    def languages_for(self, kind: str, slug: str) -> tuple[str, ...]:
        return tuple(lang for lang in self.languages if (kind, slug, lang) in self._by_key)

    def listing(self, kind: str, lang: str) -> list[tuple[Document, bool]]:
        """Newest first. Each entry is (document, translated).

        Content missing in `lang` is still listed, in the language it exists in, with
        translated=False so the template can mark it.
        """
        entries: list[tuple[Document, bool]] = []
        for slug in {_key_slug(d) for d in self.documents if d.kind == kind}:
            doc = self.get(kind, slug, lang)
            if doc is not None:
                entries.append((doc, True))
                continue
            available = self.languages_for(kind, slug)
            entries.append((self._by_key[(kind, slug, available[0])], False))
        entries.sort(key=lambda e: (e[0].date, e[0].slug), reverse=True)
        return entries

    def get_lesson(self, course: str, slug: str, lang: str) -> Document | None:
        return self.get("lesson", f"{course}/{slug}", lang)

    def lesson_listing(self, course: str, lang: str) -> list[tuple[Document, bool]]:
        """A course's lessons in order, as (document, translated), like `listing`."""
        order: dict[str, int] = {}
        for d in self.documents:
            if d.kind == "lesson" and d.course == course:
                order[d.slug] = d.order or 0
        entries = []
        for slug in sorted(order, key=order.__getitem__):
            key = f"{course}/{slug}"
            doc = self.get("lesson", key, lang)
            if doc is not None:
                entries.append((doc, True))
                continue
            available = self.languages_for("lesson", key)
            entries.append((self._by_key[("lesson", key, available[0])], False))
        return entries

    def tags(self, lang: str) -> dict[str, int]:
        counts: dict[str, int] = {}
        for doc in self.documents:
            if doc.kind == "article" and doc.lang == lang:
                for tag in doc.tags:
                    counts[tag] = counts.get(tag, 0) + 1
        return counts

    def lessons(self, course: str, lang: str) -> tuple[Document, ...]:
        found = [
            d
            for d in self.documents
            if d.kind == "lesson" and d.course == course and d.lang == lang
        ]
        return tuple(sorted(found, key=lambda d: d.order or 0))

    def linked_articles(self, doc: Document | Skill, lang: str) -> list[Document]:
        """Published articles referenced by a lesson or skill, preferring `lang`."""
        linked = []
        for slug in doc.articles:
            for code in (lang, *self.languages):
                article = self.get("article", slug, code)
                if article is not None:
                    linked.append(article)
                    break
        return linked


def _key_slug(doc: Document) -> str:
    """Lesson slugs are only unique within a course, so lessons are keyed course/slug."""
    return f"{doc.course}/{doc.slug}" if doc.kind == "lesson" else doc.slug


# --- loading ---------------------------------------------------------------------------


def load_content(
    content_dir: Path | str, languages: tuple[str, ...] = DEFAULT_LANGUAGES
) -> ContentIndex:
    root = Path(content_dir)
    if not root.is_dir():
        return ContentIndex(languages=languages)

    all_docs: list[Document] = []
    all_docs += _load_pages(root / "pages", languages)
    all_docs += _load_articles(root / "articles", languages)
    courses, lessons = _load_courses(root / "courses", languages)
    all_docs += courses + lessons

    article_slugs = {d.slug for d in all_docs if d.kind == "article"}
    for doc in all_docs:
        _check_article_refs(doc.articles, article_slugs, doc.path)

    skills = _load_skills(root / "skills.yaml", languages, article_slugs)
    learning = _load_learning(root / "learning.yaml", languages)

    # Lessons are hidden only when the course is a draft in every language it exists in.
    # A course published in one language keeps its lessons (they fall back across languages).
    published_courses = {d.slug for d in courses if d.status == "published"}
    hidden_courses = {d.slug for d in courses} - published_courses
    public = tuple(
        d
        for d in all_docs
        if d.status == "published" and not (d.kind == "lesson" and d.course in hidden_courses)
    )
    return ContentIndex(public, skills, learning, languages)


def _load_pages(folder: Path, languages: tuple[str, ...]) -> list[Document]:
    docs = []
    for path in _markdown_files(folder):
        stem, lang = _split_filename(path, languages)
        _check_slug(stem, path)
        docs.append(_read_document("page", stem, lang, path))
    return docs


def _load_articles(folder: Path, languages: tuple[str, ...]) -> list[Document]:
    docs = []
    for slug_dir in _subdirs(folder):
        _check_slug(slug_dir.name, slug_dir)
        found = False
        for path in _markdown_files(slug_dir):
            stem, lang = _split_filename(path, languages)
            if stem != "index":
                raise ContentError(f"{path}: expected the file to be named index.<lang>.md")
            docs.append(_read_document("article", slug_dir.name, lang, path))
            found = True
        if not found:
            raise ContentError(f"{slug_dir}: article folder has no index.<lang>.md file")
    return docs


def _load_courses(
    folder: Path, languages: tuple[str, ...]
) -> tuple[list[Document], list[Document]]:
    courses: list[Document] = []
    lessons: list[Document] = []
    for course_dir in _subdirs(folder):
        slug = course_dir.name
        _check_slug(slug, course_dir)
        course_docs = []
        for path in _markdown_files(course_dir):
            stem, lang = _split_filename(path, languages)
            if stem != "course":
                raise ContentError(f"{path}: expected the file to be named course.<lang>.md")
            course_docs.append(_read_document("course", slug, lang, path))
        if not course_docs:
            raise ContentError(f"{course_dir}: course folder has no course.<lang>.md file")
        courses += course_docs

        course_lessons = []
        for path in _markdown_files(course_dir / "lessons"):
            stem, lang = _split_filename(path, languages)
            match = LESSON_STEM_RE.match(stem)
            if not match:
                raise ContentError(f"{path}: lesson files must be named NN-<slug>.<lang>.md")
            course_lessons.append(
                _read_document(
                    "lesson",
                    match["slug"],
                    lang,
                    path,
                    course=slug,
                    order=int(match["order"]),
                )
            )
        _check_lessons(slug, course_lessons, course_dir / "lessons")
        lessons += course_lessons
    return courses, lessons


def _check_lessons(course: str, lessons: list[Document], folder: Path) -> None:
    seen: dict[tuple[int, str], Path] = {}
    order_of: dict[str, tuple[int, Path]] = {}
    for lesson in lessons:
        key = (lesson.order or 0, lesson.lang)
        if key in seen:
            raise ContentError(
                f"{lesson.path}: lesson number {lesson.order:02d} is already used by {seen[key]}"
            )
        seen[key] = lesson.path
        known = order_of.setdefault(lesson.slug, (lesson.order or 0, lesson.path))
        if known[0] != lesson.order:
            raise ContentError(
                f"{lesson.path}: lesson '{lesson.slug}' in course '{course}' has number "
                f"{lesson.order:02d} here but {known[0]:02d} in {known[1]}"
            )


def _read_document(
    kind: str,
    slug: str,
    lang: str,
    path: Path,
    course: str | None = None,
    order: int | None = None,
) -> Document:
    try:
        post = frontmatter.load(path, encoding="utf-8")
    except Exception as exc:  # YAML errors, encoding errors, unreadable file
        raise ContentError(f"{path}: cannot read metadata: {exc}") from exc
    meta = post.metadata
    if not meta:
        raise ContentError(f"{path}: missing metadata block at the top of the file")

    unknown = set(meta) - META_FIELDS - OPTIONAL_META_FIELDS
    if unknown:
        raise ContentError(f"{path}: unknown metadata field(s): {', '.join(sorted(unknown))}")
    missing = META_FIELDS - set(meta)
    if missing:
        raise ContentError(f"{path}: missing metadata field(s): {', '.join(sorted(missing))}")

    title = _non_empty_str(meta["title"], "title", path)
    summary = _non_empty_str(meta["summary"], "summary", path)
    if meta["status"] not in STATUSES:
        raise ContentError(f"{path}: status must be one of {', '.join(STATUSES)}")
    if not isinstance(meta["date"], date) or isinstance(meta["date"], datetime):
        raise ContentError(f"{path}: date must be a calendar date like 2026-11-20")
    tags = _str_list(meta["tags"], "tags", path)
    articles = _str_list(meta.get("articles", []), "articles", path)

    return Document(
        kind=kind,
        slug=slug,
        lang=lang,
        title=title,
        date=meta["date"],
        tags=tags,
        status=meta["status"],
        summary=summary,
        body=post.content,
        path=path,
        articles=articles,
        course=course,
        order=order,
    )


# --- YAML data files -------------------------------------------------------------------


def _load_yaml(path: Path) -> dict[str, Any] | None:
    if not path.is_file():
        return None
    try:
        data = yaml.safe_load(path.read_text(encoding="utf-8"))
    except Exception as exc:
        raise ContentError(f"{path}: cannot read YAML: {exc}") from exc
    if not isinstance(data, dict):
        raise ContentError(f"{path}: expected a mapping at the top level")
    return data


def _load_skills(
    path: Path, languages: tuple[str, ...], article_slugs: set[str]
) -> tuple[SkillGroup, ...]:
    data = _load_yaml(path)
    if data is None:
        return ()
    groups = []
    for raw in _list_of_dicts(data.get("groups", []), "groups", path):
        group_id = _non_empty_str(raw.get("id"), "id", path)
        title = _translated(raw.get("title"), f"group '{group_id}' title", languages, path)
        skills = []
        for entry in _list_of_dicts(raw.get("skills", []), f"group '{group_id}' skills", path):
            name = _non_empty_str(entry.get("name"), "name", path)
            level = entry.get("level")
            if isinstance(level, bool) or not isinstance(level, int) or not 1 <= level <= 5:
                raise ContentError(f"{path}: skill '{name}': level must be a whole number 1-5")
            refs = _str_list(entry.get("articles", []), "articles", path)
            _check_article_refs(refs, article_slugs, path)
            skills.append(Skill(name, level, refs))
        groups.append(SkillGroup(group_id, title, tuple(skills)))
    return tuple(groups)


def _load_learning(path: Path, languages: tuple[str, ...]) -> tuple[LearningItem, ...]:
    data = _load_yaml(path)
    if data is None:
        return ()
    items = []
    for raw in _list_of_dicts(data.get("items", []), "items", path):
        item_id = _non_empty_str(raw.get("id"), "id", path)
        if raw.get("status") not in LEARNING_STATUSES:
            raise ContentError(
                f"{path}: item '{item_id}': status must be one of {', '.join(LEARNING_STATUSES)}"
            )
        title = _translated(raw.get("title"), f"item '{item_id}' title", languages, path)
        items.append(LearningItem(item_id, raw["status"], title))
    return tuple(items)


# --- helpers ---------------------------------------------------------------------------


def _markdown_files(folder: Path) -> list[Path]:
    return sorted(folder.glob("*.md")) if folder.is_dir() else []


def _subdirs(folder: Path) -> list[Path]:
    return sorted(p for p in folder.iterdir() if p.is_dir()) if folder.is_dir() else []


def _split_filename(path: Path, languages: tuple[str, ...]) -> tuple[str, str]:
    match = FILENAME_RE.match(path.name)
    if not match:
        raise ContentError(f"{path}: file name must end in .<lang>.md, e.g. index.sv.md")
    if match["lang"] not in languages:
        raise ContentError(
            f"{path}: unknown language '{match['lang']}' (supported: {', '.join(languages)})"
        )
    return match["stem"], match["lang"]


def _check_slug(slug: str, path: Path) -> None:
    if not SLUG_RE.match(slug):
        raise ContentError(
            f"{path}: '{slug}' is not a valid slug (use lowercase a-z, 0-9 and single hyphens)"
        )


def _check_article_refs(refs: tuple[str, ...], known: set[str], path: Path) -> None:
    for ref in refs:
        if ref not in known:
            raise ContentError(f"{path}: refers to unknown article '{ref}'")


def _non_empty_str(value: Any, name: str, path: Path) -> str:
    if not isinstance(value, str) or not value.strip():
        raise ContentError(f"{path}: {name} must be a non-empty text")
    return value.strip()


def _str_list(value: Any, name: str, path: Path) -> tuple[str, ...]:
    if not isinstance(value, list) or not all(isinstance(v, str) and v.strip() for v in value):
        raise ContentError(f"{path}: {name} must be a list of non-empty texts")
    return tuple(v.strip() for v in value)


def _list_of_dicts(value: Any, name: str, path: Path) -> list[dict[str, Any]]:
    if not isinstance(value, list) or not all(isinstance(v, dict) for v in value):
        raise ContentError(f"{path}: {name} must be a list of entries")
    return value


def _translated(value: Any, name: str, languages: tuple[str, ...], path: Path) -> dict[str, str]:
    if not isinstance(value, dict):
        raise ContentError(f"{path}: {name} must have one text per language")
    missing = [lang for lang in languages if not isinstance(value.get(lang), str)]
    if missing:
        raise ContentError(f"{path}: {name} is missing language(s): {', '.join(missing)}")
    return {lang: value[lang].strip() for lang in languages}
