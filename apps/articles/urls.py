from django.urls import path
from django.utils.translation import gettext_lazy as _

from . import views

app_name = "articles"

urlpatterns = [
    path(_("articles/"), views.article_list, name="list"),
    path(_("articles/feed.xml"), views.ArticleFeed(), name="feed"),
    path(_("articles/tag/<str:tag>/"), views.tag_list, name="tag"),
    path(_("articles/<slug:slug>/"), views.article_detail, name="detail"),
    # Files next to an article, so a relative Markdown image like ![x](bild.png) works.
    path(_("articles/<slug:slug>/<path:filename>"), views.article_asset, name="asset"),
]
