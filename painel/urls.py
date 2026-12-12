"""Rotas do Painel Gestor Administrativo."""

from django.urls import path

from painel import views

app_name = "painel"

urlpatterns = [
    path("login/", views.login_view, name="login"),
    path("logout/", views.logout_view, name="logout"),
    path("", views.dashboard, name="dashboard"),
    path("gcs/", views.gcs_lista, name="gcs_lista"),
    path("gcs/novo/", views.gc_criar, name="gc_criar"),
    path("gcs/<int:pk>/editar/", views.gc_editar, name="gc_editar"),
    path(
        "gcs/<int:pk>/alternar-ativo/",
        views.gc_alternar_ativo,
        name="gc_alternar_ativo",
    ),
    path("categorias/", views.categorias_lista, name="categorias_lista"),
    path("categorias/nova/", views.categoria_criar, name="categoria_criar"),
    path(
        "categorias/<int:pk>/editar/",
        views.categoria_editar,
        name="categoria_editar",
    ),
    path("interessados/", views.interessados_lista, name="interessados_lista"),
    path(
        "interessados/<int:pk>/status/",
        views.interessado_atualizar_status,
        name="interessado_status",
    ),
]
