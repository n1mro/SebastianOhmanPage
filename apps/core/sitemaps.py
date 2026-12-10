from dataclasses import dataclass
from datetime import date

from django.conf import settings
from django.contrib.sitemaps import Sitemap
from django.urls import reverse

from apps.content.services import get_index


@dataclass(frozen=True)
class Entry:
    url_name: str
    kwargs: tuple[tuple[str, str], ...] = ()
    languages: tuple[str, ...] = ()
    lastmod: date | None = None


class SiteSitemap(Sitemap):
    """Every public page, once per language it exists in, with hreflang alternates.

    Built from the content index, which holds published content only, so drafts can
    never appear here.
    """

    i18n = True
    alternates = True
    # Django's own x_default strips the language prefix, which assumes the default
    # language is served without one. Here it has a prefix, so _urls adds x-default.
    x_default = False

    def items(self):
        index = get_index()
        all_languages = index.languages
        entries = [
            Entry("core:home", languages=all_languages),
            Entry("pages:skills", languages=all_languages),
            Entry("pages:learning", languages=all_languages),
            Entry("articles:list", languages=all_languages),
            Entry("courses:list", languages=all_languages),
        ]
        if index.languages_for("page", "about"):
            entries.append(Entry("pages:about", languages=index.languages_for("page", "about")))

        for kind, url_name, arg in (
            ("article", "articles:detail", "slug"),
            ("course", "courses:detail", "slug"),
        ):
            for slug in sorted({d.slug for d in index.documents if d.kind == kind}):
                entries.append(self._entry(index, kind, slug, url_name, ((arg, slug),)))

        lessons = {(d.course, d.slug) for d in index.documents if d.kind == "lesson"}
        for course, slug in sorted(lessons):
            entries.append(
                self._entry(
                    index,
                    "lesson",
                    f"{course}/{slug}",
                    "courses:lesson",
                    (("course", course), ("lesson", slug)),
                )
            )
        return entries

    @staticmethod
    def _entry(index, kind, key, url_name, kwargs):
        languages = index.languages_for(kind, key)
        lastmod = max(index.get(kind, key, lang).date for lang in languages)
        return Entry(url_name, kwargs, languages, lastmod)

    def _urls(self, page, protocol, domain):
        urls = super()._urls(page, protocol, domain)
        for info in urls:
            alternates = info["alternates"]
            if not alternates:
                continue
            codes = [alt["lang_code"] for alt in alternates]
            default = settings.LANGUAGE_CODE if settings.LANGUAGE_CODE in codes else codes[0]
            target = alternates[codes.index(default)]["location"]
            alternates.append({"location": target, "lang_code": "x-default"})
        return urls

    def get_languages_for_item(self, item):
        return item.languages

    def location(self, item):
        return reverse(item.url_name, kwargs=dict(item.kwargs))

    def lastmod(self, item):
        return item.lastmod
