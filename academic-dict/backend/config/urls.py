from django.conf import settings
from django.contrib import admin
from django.urls import include, path

from dictionary.views import healthz

admin.site.site_header = "Academic Dictionary — администрирование"

urlpatterns = [
    path(settings.ADMIN_URL, admin.site.urls),
    path("api/v1/", include("dictionary.urls")),
    path("healthz", healthz),
]
