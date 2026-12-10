from django.urls import path
from django.utils.translation import gettext_lazy as _

from . import views

app_name = "pages"

urlpatterns = [
    path(_("about/"), views.about, name="about"),
    path(_("skills/"), views.skills, name="skills"),
    path(_("learning/"), views.learning, name="learning"),
]
