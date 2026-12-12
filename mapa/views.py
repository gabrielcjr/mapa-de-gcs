"""Views públicas, API JSON e endpoints HTMX do Mapa de GCs."""

from django.conf import settings
from django.db import connection
from django.http import JsonResponse
from django.shortcuts import render
from django.urls import reverse

from mapa.forms import InteresseGCForm
from mapa.models import CategoriaGC, GrupoCrescimento
from mapa.services import (
    buscar_gcs_proximos,
    filtrar_gcs_publicos,
    obter_estatisticas_mapa,
    resolver_origem_busca,
    serializar_gc_publico,
    sugerir_gcs_para_interesse,
)


def mapa_index(request):
    """Tela principal do Mapa de GCs (Web + Modo Totem)."""
    modo_totem = request.GET.get("totem") == "1"
    categoria_inicial = (request.GET.get("categoria") or "todos").strip()
    cidade_inicial = (request.GET.get("cidade") or "").strip()
    dia_inicial = (request.GET.get("dia") or "").strip().upper()

    stats = obter_estatisticas_mapa()
    gcs_ativos = filtrar_gcs_publicos()
    gcs_serializados = [serializar_gc_publico(gc) for gc in gcs_ativos]

    context = {
        "modo_totem": modo_totem,
        "categoria_inicial": categoria_inicial,
        "cidade_inicial": cidade_inicial,
        "dia_inicial": dia_inicial,
        "stats": stats,
        "gcs_json": gcs_serializados,
        "bairros_ticker_json": stats["bairros_ticker"],
        "dias_choices": GrupoCrescimento.DiaSemana.choices,
        "feira_lat": settings.FEIRA_DE_SANTANA_LAT,
        "feira_lng": settings.FEIRA_DE_SANTANA_LNG,
        "feira_zoom": settings.FEIRA_DE_SANTANA_ZOOM,
    }
    return render(request, "mapa/index.html", context)


def api_gcs(request):
    """API pública JSON de GCs com filtros e ordenação opcional por proximidade."""
    categoria = (request.GET.get("categoria") or "").strip()
    cidade = (request.GET.get("cidade") or "").strip()
    bairro = (request.GET.get("bairro") or "").strip()
    dia = (request.GET.get("dia") or "").strip().upper()
    q = (request.GET.get("q") or "").strip()
    cep = (request.GET.get("cep") or "").strip()
    lat = request.GET.get("lat")
    lng = request.GET.get("lng")

    origem = resolver_origem_busca(termo=q, cep=cep, lat=lat, lng=lng)

    if origem and (lat is not None or cep):
        orig_lat, orig_lng, label = origem
        gcs_dados = buscar_gcs_proximos(
            orig_lat,
            orig_lng,
            categoria_slug=categoria,
            dia=dia,
            cidade=cidade,
            limite=200,
        )
        qs_base = filtrar_gcs_publicos(
            categoria=categoria, cidade=cidade, bairro=bairro, dia=dia
        )
        stats = obter_estatisticas_mapa(qs_base)
        origem_payload = {"lat": orig_lat, "lng": orig_lng, "label": label}
    else:
        qs_filtrada = filtrar_gcs_publicos(
            categoria=categoria, cidade=cidade, bairro=bairro, dia=dia, q=q
        )
        gcs_dados = [serializar_gc_publico(gc) for gc in qs_filtrada]
        stats = obter_estatisticas_mapa(qs_filtrada)
        origem_payload = (
            {"lat": origem[0], "lng": origem[1], "label": origem[2]} if origem else None
        )

    return JsonResponse(
        {
            "kpis": {
                "total_gcs": stats["total_gcs"],
                "total_bairros": stats["total_bairros"],
                "total_cidades": stats["total_cidades"],
            },
            "origem_busca": origem_payload,
            "gcs": gcs_dados,
        }
    )


def buscar_proximos(request):
    """Partial HTMX que retorna os GCs mais próximos via GPS, CEP ou bairro."""
    q = (request.GET.get("q") or "").strip()
    cep = (request.GET.get("cep") or "").strip()
    categoria = (request.GET.get("categoria") or "").strip()
    cidade = (request.GET.get("cidade") or "").strip()
    dia = (request.GET.get("dia") or "").strip().upper()
    lat = request.GET.get("lat")
    lng = request.GET.get("lng")

    origem = resolver_origem_busca(termo=q, cep=cep, lat=lat, lng=lng)
    origem_payload = None

    if origem:
        orig_lat, orig_lng, label = origem
        origem_payload = {"lat": orig_lat, "lng": orig_lng, "label": label}
        resultados = buscar_gcs_proximos(
            orig_lat,
            orig_lng,
            categoria_slug=categoria,
            dia=dia,
            cidade=cidade,
            limite=12,
        )
    else:
        qs_filtrada = filtrar_gcs_publicos(
            categoria=categoria, cidade=cidade, dia=dia, q=q
        )
        resultados = [serializar_gc_publico(gc) for gc in qs_filtrada[:12]]

    return render(
        request,
        "mapa/partials/resultados_proximos.html",
        {
            "resultados": resultados,
            "origem_busca": origem_payload,
            "consulta": cep or q,
        },
    )


def quero_conhecer(request):
    """Modal HTMX 'Quero Conhecer um GC' com criação de lead e sugestões."""
    if request.method == "POST":
        form = InteresseGCForm(request.POST)
        if form.is_valid():
            interesse = form.save()
            sugestoes = sugerir_gcs_para_interesse(interesse, limite=3)
            return render(
                request,
                "mapa/partials/interesse_sucesso.html",
                {
                    "interesse": interesse,
                    "sugestoes": sugestoes,
                },
            )
        return render(
            request,
            "mapa/partials/modal_interesse.html",
            {"form": form},
        )

    initial = {}
    grupo_id = request.GET.get("grupo_id")
    categoria_slug = (request.GET.get("categoria") or "").strip()
    bairro = (request.GET.get("bairro") or "").strip()
    cidade = (request.GET.get("cidade") or "").strip()

    if grupo_id and str(grupo_id).isdigit():
        gc = (
            GrupoCrescimento.objects.select_related("categoria")
            .filter(pk=int(grupo_id), ativo=True)
            .first()
        )
        if gc:
            initial["grupo_escolhido"] = gc
            initial["categoria_preferencia"] = gc.categoria
            initial["bairro_preferencia"] = gc.bairro
            initial["cidade"] = gc.cidade

    if (
        categoria_slug
        and categoria_slug != "todos"
        and "categoria_preferencia" not in initial
    ):
        cat = CategoriaGC.objects.filter(slug=categoria_slug, ativa=True).first()
        if cat:
            initial["categoria_preferencia"] = cat

    if bairro and "bairro_preferencia" not in initial:
        initial["bairro_preferencia"] = bairro
    if cidade and "cidade" not in initial:
        initial["cidade"] = cidade

    form = InteresseGCForm(initial=initial)
    return render(
        request,
        "mapa/partials/modal_interesse.html",
        {"form": form},
    )


def sobre_lgpd(request):
    """Página institucional explicando proteção de dados e privacidade dos lares."""
    stats = obter_estatisticas_mapa()
    return render(request, "mapa/sobre_lgpd.html", {"stats": stats})


def pwa_manifest(request):
    """Manifesto PWA para uso em celulares e totens interativos."""
    return JsonResponse(
        {
            "name": "Mapa de GCs — Feira de Santana",
            "short_name": "Mapa de GCs",
            "description": "Gente de verdade, vida em comum. Encontre o GC mais perto de você.",
            "start_url": reverse("mapa:index"),
            "display": "standalone",
            "background_color": "#0B1018",
            "theme_color": "#FF7A00",
            "lang": "pt-BR",
            "icons": [
                {
                    "src": "/static/img/icon.svg",
                    "sizes": "any",
                    "type": "image/svg+xml",
                }
            ],
        },
        content_type="application/manifest+json",
    )


def healthz(request):
    """Endpoint leve de healthcheck para K3s e Docker."""
    try:
        with connection.cursor() as cursor:
            cursor.execute("SELECT 1")
            cursor.fetchone()
    except Exception as exc:
        return JsonResponse(
            {"status": "error", "detail": str(exc)},
            status=500,
        )
    return JsonResponse({"status": "ok", "service": "mapa-de-gcs"})
