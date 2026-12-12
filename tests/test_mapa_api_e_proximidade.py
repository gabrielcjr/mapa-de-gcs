"""Testes da página principal, API pública, busca por proximidade e LGPD."""

import json
import re

import pytest
from django.urls import reverse

from mapa.geo import haversine_km


@pytest.mark.django_db
def test_pagina_principal_e_modo_totem(client, gc_santa_monica, gc_sim, gc_sao_goncalo):
    resp = client.get(reverse("mapa:index"))
    assert resp.status_code == 200
    html = resp.content.decode("utf-8")

    assert "GENTE DE" in html
    assert "VERDADE," in html
    assert "VIDA EM" in html
    assert "COMUM." in html
    assert "QUERO CONHECER UM GC" in html
    assert "TODOS OS GCS" in html
    assert "SANTA MÔNICA" in html
    assert 'data-lat="-12.259720"' in html
    assert 'data-lng="-38.964720"' in html
    assert 'data-lat="-12,' not in html
    assert '<main id="gc-map-panel" class="flex flex-1' in html

    m = re.search(
        r'<script id="gcs-initial-data" type="application/json">(.*?)</script>',
        html,
        re.S,
    )
    assert m is not None
    gcs_embutidos = json.loads(m.group(1))
    nomes_embutidos = {item["nome"] for item in gcs_embutidos}
    assert gc_santa_monica.nome in nomes_embutidos
    assert gc_sim.nome in nomes_embutidos
    assert gc_sao_goncalo.nome in nomes_embutidos

    # Modo padrão exibe links não-totem
    assert "Painel" in html or "Gestor" in html

    # Modo Totem oculta links administrativos
    resp_totem = client.get(reverse("mapa:index") + "?totem=1")
    assert resp_totem.status_code == 200
    html_totem = resp_totem.content.decode("utf-8")
    assert "totem-active" in html_totem
    assert "non-totem-only hidden" in html_totem


@pytest.mark.django_db
def test_lgpd_endereco_privado_nunca_vaza_publicamente(client, gc_santa_monica, gc_sim):
    segredo = gc_santa_monica.endereco_privado
    assert "Rua Secreta do Anfitrião" in segredo

    resp_home = client.get(reverse("mapa:index"))
    assert segredo not in resp_home.content.decode("utf-8")

    resp_api = client.get(reverse("mapa:api_gcs"))
    assert resp_api.status_code == 200
    payload = resp_api.json()
    assert segredo not in resp_api.content.decode("utf-8")
    for item in payload["gcs"]:
        assert "endereco_privado" not in item

    resp_prox = client.get(reverse("mapa:buscar_proximos"), {"q": "Santa Mônica"})
    assert resp_prox.status_code == 200
    assert segredo not in resp_prox.content.decode("utf-8")


@pytest.mark.django_db
def test_api_gcs_filtros(client, gc_santa_monica, gc_sim, gc_sao_goncalo):
    resp_cat = client.get(reverse("mapa:api_gcs"), {"categoria": "jovens"})
    assert resp_cat.status_code == 200
    dados = resp_cat.json()
    assert dados["kpis"]["total_gcs"] == 1
    assert dados["gcs"][0]["nome"] == gc_sim.nome

    resp_cidade = client.get(
        reverse("mapa:api_gcs"), {"cidade": "São Gonçalo dos Campos"}
    )
    assert resp_cidade.status_code == 200
    dados_cidade = resp_cidade.json()
    assert dados_cidade["kpis"]["total_gcs"] == 1
    assert dados_cidade["gcs"][0]["nome"] == gc_sao_goncalo.nome

    resp_dia = client.get(reverse("mapa:api_gcs"), {"dia": "QUINTA"})
    assert resp_dia.status_code == 200
    assert resp_dia.json()["kpis"]["total_gcs"] == 1


@pytest.mark.django_db
def test_busca_proximidade_cep_bairro_e_gps(
    client, gc_santa_monica, gc_sim, gc_sao_goncalo
):
    # Haversine básica: Santa Mônica está muito mais perto de -12.2485,-38.9418 do que São Gonçalo
    dist_sm = haversine_km(
        -12.2485,
        -38.9418,
        float(gc_santa_monica.latitude),
        float(gc_santa_monica.longitude),
    )
    dist_sg = haversine_km(
        -12.2485,
        -38.9418,
        float(gc_sao_goncalo.latitude),
        float(gc_sao_goncalo.longitude),
    )
    assert dist_sm < dist_sg

    # Busca por CEP de Santa Mônica (44077-000)
    resp_cep = client.get(reverse("mapa:buscar_proximos"), {"q": "44077-000"})
    assert resp_cep.status_code == 200
    html_cep = resp_cep.content.decode("utf-8")
    assert gc_santa_monica.nome in html_cep
    assert 'data-origin-lat="-12.248500"' in html_cep
    assert 'data-lat="-12.248500"' in html_cep
    assert html_cep.find(gc_santa_monica.nome) < html_cep.find(gc_sao_goncalo.nome)

    # Busca por GPS perto do SIM
    resp_gps = client.get(
        reverse("mapa:buscar_proximos"), {"lat": "-12.2382", "lng": "-38.9308"}
    )
    assert resp_gps.status_code == 200
    html_gps = resp_gps.content.decode("utf-8")
    assert html_gps.find(gc_sim.nome) < html_gps.find(gc_sao_goncalo.nome)


@pytest.mark.django_db
def test_healthz_e_manifesto_pwa(client):
    resp_health = client.get(reverse("mapa:healthz"))
    assert resp_health.status_code == 200
    assert resp_health.json()["status"] == "ok"

    resp_manifest = client.get(reverse("mapa:pwa_manifest"))
    assert resp_manifest.status_code == 200
    assert resp_manifest.json()["theme_color"] == "#FF7A00"
