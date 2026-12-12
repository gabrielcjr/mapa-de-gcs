"""Configuração principal de URLs do projeto Mapa de GCs."""

from django.contrib import admin
from django.urls import include, path

admin.site.site_header = "Mapa de GCs — Administração"
admin.site.site_title = "Administração · Mapa de GCs"
admin.site.index_title = "Gestão de Categorias, GCs e Interessados (Feira de Santana)"
admin.site.empty_value_display = "—"

urlpatterns = [
    path("admin/", admin.site.urls),
    path("painel/", include("painel.urls", namespace="painel")),
    path("", include("mapa.urls", namespace="mapa")),
]
