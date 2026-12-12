"""Context processor global com contadores da rede e URL de tiles escuros CARTO."""

from urllib.parse import quote

from django.conf import settings

from mapa.models import GrupoCrescimento

CARTO_DARK_BASE = "https://{s}.basemaps.cartocdn.com/dark_all/{z}/{x}/{y}{r}.png"


def obter_carto_dark_tile_url() -> str:
    chave = getattr(settings, "CARTO_API_KEY", "").strip()
    if chave:
        return f"{CARTO_DARK_BASE}?key={quote(chave)}"
    return CARTO_DARK_BASE


def estatisticas_globais(request):
    """Disponibiliza contadores globais e tiles Dark Matter do mapa nos templates."""
    tile_url = obter_carto_dark_tile_url()
    try:
        ativos = GrupoCrescimento.objects.filter(ativo=True, categoria__ativa=True)
        return {
            "nav_total_gcs": ativos.count(),
            "nav_total_bairros": ativos.values("cidade", "bairro").distinct().count(),
            "nav_total_cidades": ativos.values("cidade").distinct().count(),
            "carto_tile_url": tile_url,
        }
    except Exception:
        return {
            "nav_total_gcs": 0,
            "nav_total_bairros": 0,
            "nav_total_cidades": 0,
            "carto_tile_url": tile_url,
        }
