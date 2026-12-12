"""Testes do Painel Gestor Administrativo (RBAC) e do seed de Feira de Santana."""

import pytest
from django.core.management import call_command
from django.urls import reverse

from mapa.models import CategoriaGC, GrupoCrescimento, InteresseGC


@pytest.mark.django_db
def test_seed_gcs_feira_idempotente_e_completo():
    call_command("seed_gcs_feira")
    total_inicial = GrupoCrescimento.objects.count()
    assert CategoriaGC.objects.count() == 6
    assert total_inicial >= 100
    assert GrupoCrescimento.objects.values("cidade", "bairro").distinct().count() >= 30
    cidades = set(GrupoCrescimento.objects.values_list("cidade", flat=True).distinct())
    assert {
        "Feira de Santana",
        "São Gonçalo dos Campos",
        "Conceição do Jacuípe",
    }.issubset(cidades)

    # Rodar novamente não duplica registros
    call_command("seed_gcs_feira")
    assert GrupoCrescimento.objects.count() == total_inicial

    # --refresh recria mantendo o mesmo total
    call_command("seed_gcs_feira", refresh=True)
    assert GrupoCrescimento.objects.count() == total_inicial


@pytest.mark.django_db
def test_painel_controle_acesso_anonimo_e_usuario_comum(client, usuario_comum):
    url_dash = reverse("painel:dashboard")
    resp_anon = client.get(url_dash)
    assert resp_anon.status_code == 302
    assert reverse("painel:login") in resp_anon.url

    client.force_login(usuario_comum)
    resp_comum = client.get(url_dash)
    assert resp_comum.status_code == 403


@pytest.mark.django_db
def test_painel_admin_crud_gc_e_atualizacao_lead(
    client_admin, cat_casais, gc_santa_monica
):
    # Dashboard acessível e exibindo contadores
    resp_dash = client_admin.get(reverse("painel:dashboard"))
    assert resp_dash.status_code == 200
    assert "Visão Geral dos GCs" in resp_dash.content.decode("utf-8")

    # Endereço privado visível para staff na listagem administrativa
    resp_lista = client_admin.get(reverse("painel:gcs_lista"))
    assert resp_lista.status_code == 200
    assert gc_santa_monica.endereco_privado in resp_lista.content.decode("utf-8")

    # Criar novo GC pelo painel
    resp_create = client_admin.post(
        reverse("painel:gc_criar"),
        {
            "nome": "GC Kalilândia Família",
            "categoria": cat_casais.id,
            "cidade": "Feira de Santana",
            "bairro": "Kalilândia",
            "regiao": "CENTRO",
            "ponto_referencia_publico": "Próximo à Rua São Domingos",
            "endereco_privado": "Rua Privada Kalilândia, 200",
            "cep_aproximado": "44001-200",
            "latitude": "-12.255400",
            "longitude": "-38.953900",
            "dia_semana": "TERCA",
            "horario": "20:00",
            "modalidade": "PRESENCIAL",
            "lideres_publicos": "André & Beatriz",
            "whatsapp_contato": "75998765432",
            "vagas_abertas": "on",
            "ativo": "on",
        },
    )
    assert resp_create.status_code == 302
    novo_gc = GrupoCrescimento.objects.get(nome="GC Kalilândia Família")
    assert novo_gc.endereco_privado == "Rua Privada Kalilândia, 200"

    # Criar lead e atualizar status no painel
    lead = InteresseGC.objects.create(
        nome="João Marcos",
        telefone_whatsapp="75991112233",
        cidade="Feira de Santana",
        bairro_preferencia="Kalilândia",
        consentimento_lgpd=True,
    )
    resp_status = client_admin.post(
        reverse("painel:interessado_status", args=[lead.pk]),
        {
            "status": InteresseGC.Status.DIRECIONADO,
            "grupo_escolhido": novo_gc.pk,
            "notas_internas": "Contato feito via WhatsApp.",
        },
    )
    assert resp_status.status_code == 302
    lead.refresh_from_db()
    assert lead.status == InteresseGC.Status.DIRECIONADO
    assert lead.grupo_escolhido_id == novo_gc.id
