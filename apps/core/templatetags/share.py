from django import template
from django.conf import settings
from django.urls import translate_url
from django.utils.html import format_html
from django.utils.safestring import mark_safe
from django.utils.translation import get_language, gettext

register = template.Library()

OG_LOCALES = {"sv": "sv_SE", "en": "en_US"}


@register.simple_tag(takes_context=True)
def share_meta(
    context,
    title="",
    description="",
    kind="website",
    languages=None,
    content_lang=None,
    published=None,
):
    """Canonical URL, hreflang alternates, Open Graph and Twitter card tags for one page.

    `languages` are the languages the page really exists in (default: all). `content_lang`
    is the language of the content actually shown, which differs from the current language
    when a page falls back to another language; the canonical URL then points there.
    """
    request = context["request"]
    current = get_language()
    all_codes = [code for code, _name in settings.LANGUAGES]
    languages = list(languages) if languages else all_codes
    content_lang = content_lang or current
    title = title or gettext("My learning site")
    description = description or gettext("A personal site with articles and open courses.")

    def url(code):
        return request.build_absolute_uri(translate_url(request.path, code))

    canonical = url(content_lang)
    default = settings.LANGUAGE_CODE if settings.LANGUAGE_CODE in languages else languages[0]

    lines = [format_html('<link rel="canonical" href="{}">', canonical)]
    for code in languages:
        lines.append(format_html('<link rel="alternate" hreflang="{}" href="{}">', code, url(code)))
    lines.append(format_html('<link rel="alternate" hreflang="x-default" href="{}">', url(default)))

    og = [
        ("og:site_name", gettext("My learning site")),
        ("og:title", title),
        ("og:description", description),
        ("og:type", kind),
        ("og:url", canonical),
        ("og:locale", OG_LOCALES.get(content_lang, content_lang)),
    ]
    og += [
        ("og:locale:alternate", OG_LOCALES.get(code, code))
        for code in languages
        if code != content_lang
    ]
    if published:
        og.append(("article:published_time", published.isoformat()))
    lines += [format_html('<meta property="{}" content="{}">', name, value) for name, value in og]
    lines.append(format_html('<meta name="twitter:card" content="{}">', "summary"))
    return mark_safe("\n  ".join(lines))  # noqa: S308 - every part built with format_html
