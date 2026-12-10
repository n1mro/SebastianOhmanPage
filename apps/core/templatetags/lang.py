from django import template
from django.urls import resolve, reverse, translate_url
from django.urls.exceptions import Resolver404
from django.utils.translation import override

register = template.Library()


@register.simple_tag(takes_context=True)
def url_in_language(context, lang_code: str) -> str:
    """The current page's URL in another language (same page, other prefix).

    On a page that does not resolve (a 404), there is no counterpart, so link to the
    other language's home page instead of a URL that would 404 as well.
    """
    path = context["request"].path
    try:
        resolve(path)
    except Resolver404:
        with override(lang_code):
            return reverse("core:home")
    return translate_url(context["request"].get_full_path(), lang_code)
