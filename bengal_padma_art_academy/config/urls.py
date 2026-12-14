
from django.contrib import admin
from django.urls import path, include, reverse
from django.contrib.sitemaps import Sitemap
from django.contrib.sitemaps.views import sitemap
from django.conf import settings
from django.conf.urls.static import static


class AcademySitemap(Sitemap):
    changefreq = "weekly"
    priority = 0.8

    def items(self):
        return [
            "home",
            "events",
            "competitions",
            "schedule",
            "exams",
            "notices",
            "gallery",
            "admission",
        ]

    def location(self, item):
        return reverse(item)


sitemaps = {
    "academy": AcademySitemap,
}


urlpatterns = [
    path("admin/", admin.site.urls),
    path("sitemap.xml", sitemap, {"sitemaps": sitemaps},
         name="django.contrib.sitemaps.views.sitemap"),
    path("", include("academy.urls")),
]

if settings.DEBUG:
    urlpatterns += static(settings.MEDIA_URL, document_root=settings.MEDIA_ROOT)
