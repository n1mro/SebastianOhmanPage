from django.http import Http404
from django.shortcuts import render
from django.utils.safestring import mark_safe
from django.utils.translation import get_language

from apps.content.render import render_markdown
from apps.content.services import get_index

MAX_LEVEL = 5


def about(request):
    index = get_index()
    lang = get_language()
    page = index.get("page", "about", lang)
    translated = page is not None
    if page is None:
        available = index.languages_for("page", "about")
        if not available:
            raise Http404("No about page.")
        page = index.get("page", "about", available[0])
    return render(
        request,
        "pages/about.html",
        {
            "page": page,
            "translated": translated,
            "body_html": mark_safe(render_markdown(page.body)),
            "languages": index.languages_for("page", "about"),
        },
    )


def skills(request):
    index = get_index()
    lang = get_language()
    groups = [
        {
            "id": group.id,
            "title": group.title[lang],
            "skills": [
                {
                    "name": skill.name,
                    "level": skill.level,
                    "max": MAX_LEVEL,
                    "dots": "●" * skill.level + "○" * (MAX_LEVEL - skill.level),
                    "articles": index.linked_articles(skill, lang),
                }
                for skill in group.skills
            ],
        }
        for group in index.skills
    ]
    return render(request, "pages/skills.html", {"groups": groups})


def learning(request):
    lang = get_language()
    items = get_index().learning
    sections = [
        ("nu", [i.title[lang] for i in items if i.status == "nu"]),
        ("näst", [i.title[lang] for i in items if i.status == "näst"]),
        ("senare", [i.title[lang] for i in items if i.status == "senare"]),
    ]
    return render(request, "pages/learning.html", {"sections": sections})
