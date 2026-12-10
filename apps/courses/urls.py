from django.urls import path
from django.utils.translation import gettext_lazy as _

from . import views

app_name = "courses"

urlpatterns = [
    path(_("courses/"), views.course_list, name="list"),
    path(_("courses/<slug:slug>/"), views.course_detail, name="detail"),
    path(_("courses/<slug:course>/<slug:lesson>/"), views.lesson_detail, name="lesson"),
]
