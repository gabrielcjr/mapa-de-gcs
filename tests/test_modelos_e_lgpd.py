"""Testes de modelos, validações geográficas e conformidade LGPD."""

from decimal import Decimal

import pytest
from django.core.exceptions import ValidationError

from mapa.forms import InteresseGCForm
from mapa.models import CategoriaGC, GrupoCrescimento, InteresseGC


@pytest.mark.django_db
def test_criacao_modelos_e_whatsapp_url(cat_casais, gc_santa_monica):
    assert cat_casais.slug == "casais"
    assert gc_santa_monica.slug.startswith("gc-alianca-santa-monica")

    url_wa = gc_santa_monica.whatsapp_url()
    assert url_wa.startswith("https://wa.me/5575991234567?text=")
    assert "Santa%20M%C3%B4nica" in url_wa


@pytest.mark.django_db
@pytest.mark.parametrize(
    "campo,valor_cpf",
    [
        ("nome", "GC Teste CPF 123.456.789-00"),
        ("ponto_referencia_publico", "Perto da praça 12345678900"),
        ("lideres_publicos", "João 123.456.789-00"),
    ],
)
def test_bloqueio_cpf_campos_publicos_gc(cat_casais, campo, valor_cpf):
    dados = {
        "nome": "GC Seguro",
        "categoria": cat_casais,
        "cidade": "Feira de Santana",
        "bairro": "Kalilândia",
        "ponto_referencia_publico": "Próximo à Av. Getúlio Vargas",
        "latitude": Decimal("-12.255400"),
        "longitude": Decimal("-38.953900"),
        "lideres_publicos": "Lucas & Mariana",
    }
    dados[campo] = valor_cpf
    gc = GrupoCrescimento(**dados)
    with pytest.raises(ValidationError):
        gc.full_clean()


@pytest.mark.django_db
def test_validacao_coordenadas_e_cor_hex(cat_casais):
    cat_invalida = CategoriaGC(nome="Inválida", cor_hex="laranja")
    with pytest.raises(ValidationError):
        cat_invalida.full_clean()

    gc_lat_invalida = GrupoCrescimento(
        nome="GC Fora do Mapa",
        categoria=cat_casais,
        cidade="Feira de Santana",
        bairro="Centro",
        ponto_referencia_publico="Praça da Matriz",
        latitude=Decimal("-95.000000"),
        longitude=Decimal("-38.964720"),
        lideres_publicos="Tiago & Juliana",
    )
    with pytest.raises(ValidationError):
        gc_lat_invalida.full_clean()


@pytest.mark.django_db
def test_interesse_exige_consentimento_lgpd_e_bloqueia_cpf():
    interesse_sem_lgpd = InteresseGC(
        nome="Visitante Teste",
        telefone_whatsapp="(75) 99111-2233",
        cidade="Feira de Santana",
        bairro_preferencia="Santa Mônica",
        consentimento_lgpd=False,
    )
    with pytest.raises(ValidationError) as exc_info:
        interesse_sem_lgpd.full_clean()
    assert "consentimento_lgpd" in exc_info.value.message_dict

    form_cpf = InteresseGCForm(
        data={
            "nome": "Visitante",
            "telefone_whatsapp": "(75) 99111-2233",
            "cidade": "Feira de Santana",
            "bairro_preferencia": "SIM",
            "mensagem": "Meu CPF é 123.456.789-00",
            "consentimento_lgpd": True,
        }
    )
    assert not form_cpf.is_valid()
    assert "mensagem" in form_cpf.errors
