from datetime import datetime
from pathlib import PurePosixPath

from django.conf import settings
from django.contrib.syndication.views import Feed
from django.core.exceptions import SuspiciousFileOperation
from django.http import Http404
from django.shortcuts import render
from django.urls import reverse
from django.utils.safestring import mark_safe
from django.utils.translation import get_language, gettext, override
from django.views.static import serve

from apps.content.render import render_markdown
from apps.content.services import get_index


def _entries(lang: str, tag: str | None = None):
    entries = get_index().listing("article", lang)
    if tag is not None:
        entries = [(doc, translated) for doc, translated in entries if tag in doc.tags]
    return entries


def article_list(request):
    lang = get_language()
    return render(
        request,
        "articles/list.html",
        {"entries": _entries(lang), "tags": sorted(get_index().tags(lang).items())},
    )


def tag_list(request, tag):
    lang = get_language()
    entries = _entries(lang, tag)
    if not entries:
        raise Http404("No articles with this tag.")
    return render(request, "articles/tag.html", {"tag": tag, "entries": entries})


def article_detail(request, slug):
    index = get_index()
    lang = get_language()
    article = index.get("article", slug, lang)
    translated = article is not None
    if article is None:
        # Only exists in another language: show it there, with a notice.
        available = index.languages_for("article", slug)
        if not available:
            raise Http404("No such article.")
        article = index.get("article", slug, available[0])
    return render(
        request,
        "articles/detail.html",
        {
            "article": article,
            "body_html": mark_safe(render_markdown(article.body)),
            "translated": translated,
            "languages": index.languages_for("article", slug),
        },
    )


# Only these file types are served from an article folder. Markdown sources, YAML and
# anything else stay private, so a draft translation next to a published article is never exposed.
ASSET_EXTENSIONS = {".png", ".jpg", ".jpeg", ".gif", ".webp", ".avif", ".svg"}


def article_asset(request, slug, filename):
    # Drafts and unknown articles are absent from the index, so their files are not served.
    if not get_index().languages_for("article", slug):
        raise Http404("No such article.")
    path = PurePosixPath(filename)
    if path.suffix.lower() not in ASSET_EXTENSIONS:
        raise Http404("Not a public file type.")
    if "\\" in filename or any(part in {"..", "."} for part in path.parts):
        raise Http404("Invalid path.")
    folder = settings.CONTENT_DIR / "articles" / slug
    try:
        response = serve(request, filename, document_root=folder)
    except SuspiciousFileOperation as exc:  # belt and braces: serve() also checks the path
        raise Http404("Invalid path.") from exc
    if filename.lower().endswith(".svg"):
        # An SVG opened directly could run scripts; the sandbox policy forbids that.
        response["Content-Security-Policy"] = (
            "default-src 'none'; style-src 'unsafe-inline'; sandbox"
        )
    return response


class ArticleFeed(Feed):
    """RSS feed for the current language. Only published, translated articles."""

    def get_object(self, request, *args, **kwargs):
        return get_language()

    def title(self, lang):
        with override(lang):
            return gettext("My learning site")

    def description(self, lang):
        with override(lang):
            return gettext("A personal site with articles and open courses.")

    def link(self, lang):
        return reverse("articles:list")

    def items(self, lang):
        return [doc for doc, translated in _entries(lang) if translated][:20]

    def item_title(self, item):
        return item.title

    def item_description(self, item):
        return item.summary

    def item_link(self, item):
        with override(item.lang):
            return reverse("articles:detail", kwargs={"slug": item.slug})

    def item_pubdate(self, item):
        return datetime.combine(item.date, datetime.min.time())

    def item_categories(self, item):
        return item.tags
