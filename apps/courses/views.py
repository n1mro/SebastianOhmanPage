from django.http import Http404
from django.shortcuts import render
from django.utils.safestring import mark_safe
from django.utils.translation import get_language

from apps.content.render import render_markdown
from apps.content.services import get_index


def _course_or_404(index, slug, lang):
    """The course in `lang`, or in another language it exists in. 404 if not public."""
    course = index.get("course", slug, lang)
    if course is not None:
        return course, True
    available = index.languages_for("course", slug)
    if not available:
        raise Http404("No such course.")
    return index.get("course", slug, available[0]), False


def course_list(request):
    entries = get_index().listing("course", get_language())
    return render(request, "courses/list.html", {"entries": entries})


def course_detail(request, slug):
    index = get_index()
    lang = get_language()
    course, translated = _course_or_404(index, slug, lang)
    return render(
        request,
        "courses/detail.html",
        {
            "course": course,
            "translated": translated,
            "body_html": mark_safe(render_markdown(course.body)),
            "lessons": index.lesson_listing(slug, lang),
            "languages": index.languages_for("course", slug),
        },
    )


def lesson_detail(request, course, lesson):
    index = get_index()
    lang = get_language()
    course_doc, _translated = _course_or_404(index, course, lang)

    entries = index.lesson_listing(course, lang)
    position = next((i for i, (doc, _) in enumerate(entries) if doc.slug == lesson), None)
    if position is None:
        raise Http404("No such lesson.")
    doc, translated = entries[position]
    return render(
        request,
        "courses/lesson.html",
        {
            "course": course_doc,
            "lesson": doc,
            "translated": translated,
            "body_html": mark_safe(render_markdown(doc.body)),
            "previous": entries[position - 1][0] if position > 0 else None,
            "next": entries[position + 1][0] if position + 1 < len(entries) else None,
            "number": position + 1,
            "total": len(entries),
            "articles": index.linked_articles(doc, lang),
            "languages": index.languages_for("lesson", f"{course}/{lesson}"),
        },
    )
