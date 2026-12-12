"""Testes do fluxo HTMX 'Quero Conhecer um GC'."""

import pytest
from django.urls import reverse

from mapa.models import InteresseGC


@pytest.mark.django_db
def test_modal_quero_conhecer_get_pre_selecao(client, cat_casais, gc_santa_monica):
    resp = client.get(
        reverse("mapa:quero_conhecer"),
        {"grupo_id": gc_santa_monica.id, "categoria": cat_casais.slug},
        HTTP_HX_REQUEST="true",
    )
    assert resp.status_code == 200
    html = resp.content.decode("utf-8")
    assert "Quero Conhecer um GC" in html
    assert "Santa Mônica" in html


@pytest.mark.django_db
def test_submissao_interesse_valida_cria_lead_e_sugere_gcs(
    client, cat_casais, gc_santa_monica
):
    resp = client.post(
        reverse("mapa:quero_conhecer"),
        {
            "nome": "Fernanda Souza",
            "telefone_whatsapp": "(75) 99222-3344",
            "cidade": "Feira de Santana",
            "bairro_preferencia": "Santa Mônica",
            "categoria_preferencia": cat_casais.id,
            "melhor_dia": "QUINTA",
            "mensagem": "Quero participar com meu marido.",
            "consentimento_lgpd": "on",
        },
        HTTP_HX_REQUEST="true",
    )
    assert resp.status_code == 200
    html = resp.content.decode("utf-8")
    assert "Cadastro recebido, Fernanda Souza!" in html
    assert gc_santa_monica.nome in html

    lead = InteresseGC.objects.get(nome="Fernanda Souza")
    assert lead.status == InteresseGC.Status.NOVO
    assert lead.consentimento_lgpd is True


@pytest.mark.django_db
def test_submissao_interesse_rejeita_sem_consentimento_ou_com_cpf(client):
    resp_sem_lgpd = client.post(
        reverse("mapa:quero_conhecer"),
        {
            "nome": "Visitante Sem Consentimento",
            "telefone_whatsapp": "75999998888",
            "cidade": "Feira de Santana",
            "bairro_preferencia": "Centro",
        },
        HTTP_HX_REQUEST="true",
    )
    assert resp_sem_lgpd.status_code == 200
    assert InteresseGC.objects.count() == 0

    resp_com_cpf = client.post(
        reverse("mapa:quero_conhecer"),
        {
            "nome": "Visitante CPF 123.456.789-00",
            "telefone_whatsapp": "75999998888",
            "cidade": "Feira de Santana",
            "bairro_preferencia": "Centro",
            "consentimento_lgpd": "on",
        },
        HTTP_HX_REQUEST="true",
    )
    assert resp_com_cpf.status_code == 200
    assert InteresseGC.objects.count() == 0
