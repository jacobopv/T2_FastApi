"""Rutas raíz de techgear_web.

Autor: Jacobo Paniagua
"""
from django.conf import settings
from django.conf.urls.static import static
from django.urls import include, path

urlpatterns = [
    path("", include("techgear_web.tienda.urls")),
] + static(settings.MEDIA_URL, document_root=settings.MEDIA_ROOT)
