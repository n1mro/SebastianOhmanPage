from django.conf.urls.i18n import i18n_patterns
from django.contrib.sitemaps.views import sitemap
from django.urls import include, path

from apps.core.robots import robots_txt
from apps.core.sitemaps import SiteSitemap
from apps.core.views import healthz, root_redirect

urlpatterns = [
    path("sitemap.xml", sitemap, {"sitemaps": {"site": SiteSitemap}}, name="sitemap"),
    path("robots.txt", robots_txt, name="robots"),
    path("healthz/", healthz, name="healthz"),
    path("", root_redirect, name="root"),
]

urlpatterns += i18n_patterns(
    path("", include("apps.core.urls")),
    path("", include("apps.pages.urls")),
    path("", include("apps.articles.urls")),
    path("", include("apps.courses.urls")),
    prefix_default_language=True,
)
