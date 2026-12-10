from django.conf import settings
from django.http import HttpResponse
from django.shortcuts import redirect, render
from django.urls import reverse
from django.utils.translation import get_language, override

from apps.content.services import get_index

LATEST_COUNT = 3


def root_redirect(request):
    """/ always goes to the default language, whatever the browser asks for.

    Not permanent: the default language is a setting and may change.
    """
    with override(settings.LANGUAGE_CODE):
        return redirect(reverse("core:home"))


def healthz(request):
    """Liveness check for the hosting platform. Touches nothing, so it is always cheap."""
    return HttpResponse("ok", content_type="text/plain")


def home(request):
    index = get_index()
    lang = get_language()
    about = index.get("page", "about", lang)
    return render(
        request,
        "core/home.html",
        {
            "intro": about.summary if about else "",
            "learning_now": [i.title[lang] for i in index.learning if i.status == "nu"],
            "entries": index.listing("article", lang)[:LATEST_COUNT],
        },
    )
