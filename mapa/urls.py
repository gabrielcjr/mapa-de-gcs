"""Rotas públicas do Mapa de GCs."""

from django.urls import path

from mapa import views

app_name = "mapa"

urlpatterns = [
    path("", views.mapa_index, name="index"),
    path("api/gcs/", views.api_gcs, name="api_gcs"),
    path("buscar-proximos/", views.buscar_proximos, name="buscar_proximos"),
    path("quero-conhecer/", views.quero_conhecer, name="quero_conhecer"),
    path("privacidade-lgpd/", views.sobre_lgpd, name="sobre_lgpd"),
    path("manifest.webmanifest", views.pwa_manifest, name="pwa_manifest"),
    path("healthz/", views.healthz, name="healthz"),
]
