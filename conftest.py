"""Fixtures compartilhadas de testes do Mapa de GCs."""

from datetime import time
from decimal import Decimal

import pytest
from django.contrib.auth import get_user_model

from mapa.models import CategoriaGC, GrupoCrescimento

User = get_user_model()


@pytest.fixture
def usuario_admin(db):
    return User.objects.create_user(
        username="gestor_gcs",
        email="gestor@mapadegcs.org.br",
        password="SenhaSeguraAdmin!2026",
        is_staff=True,
    )


@pytest.fixture
def usuario_comum(db):
    return User.objects.create_user(
        username="visitante_comum",
        email="visitante@exemplo.org",
        password="SenhaVisitante!2026",
        is_staff=False,
    )


@pytest.fixture
def client_admin(client, usuario_admin):
    client.force_login(usuario_admin)
    return client


@pytest.fixture
def cat_casais(db):
    return CategoriaGC.objects.create(
        nome="Casais",
        slug="casais",
        subtitulo="FAMÍLIAS",
        cor_hex="#F59E0B",
        ordem=2,
        ativa=True,
    )


@pytest.fixture
def cat_jovens(db):
    return CategoriaGC.objects.create(
        nome="Jovens",
        slug="jovens",
        subtitulo="NEXT",
        cor_hex="#38BDF8",
        ordem=3,
        ativa=True,
    )


@pytest.fixture
def gc_santa_monica(db, cat_casais):
    return GrupoCrescimento.objects.create(
        nome="GC Aliança Santa Mônica",
        categoria=cat_casais,
        cidade="Feira de Santana",
        bairro="Santa Mônica",
        regiao=GrupoCrescimento.Regiao.LESTE,
        ponto_referencia_publico="Próximo à Av. Maria Quitéria",
        endereco_privado="Rua Secreta do Anfitrião, Casa 999",
        cep_aproximado="44077-000",
        latitude=Decimal("-12.248500"),
        longitude=Decimal("-38.941800"),
        dia_semana=GrupoCrescimento.DiaSemana.QUINTA,
        horario=time(20, 0),
        lideres_publicos="Lucas & Mariana",
        whatsapp_contato="(75) 99123-4567",
        vagas_abertas=True,
        ativo=True,
    )


@pytest.fixture
def gc_sim(db, cat_jovens):
    return GrupoCrescimento.objects.create(
        nome="GC Next SIM",
        categoria=cat_jovens,
        cidade="Feira de Santana",
        bairro="SIM",
        regiao=GrupoCrescimento.Regiao.LESTE,
        ponto_referencia_publico="Próximo à Av. Artêmia Pires",
        endereco_privado="Condomínio Reservado Bloco C, 402",
        cep_aproximado="44085-000",
        latitude=Decimal("-12.238200"),
        longitude=Decimal("-38.930800"),
        dia_semana=GrupoCrescimento.DiaSemana.SEXTA,
        horario=time(20, 0),
        lideres_publicos="Rafael & Camila",
        whatsapp_contato="75988776655",
        vagas_abertas=True,
        ativo=True,
    )


@pytest.fixture
def gc_sao_goncalo(db, cat_casais):
    return GrupoCrescimento.objects.create(
        nome="GC Esperança São Gonçalo",
        categoria=cat_casais,
        cidade="São Gonçalo dos Campos",
        bairro="Centro (São Gonçalo)",
        regiao=GrupoCrescimento.Regiao.METROPOLITANA,
        ponto_referencia_publico="Próximo à Praça da Matriz",
        endereco_privado="Rua Privada da Matriz, 45",
        cep_aproximado="44330-000",
        latitude=Decimal("-12.429200"),
        longitude=Decimal("-38.965100"),
        dia_semana=GrupoCrescimento.DiaSemana.QUARTA,
        horario=time(19, 30),
        lideres_publicos="Pedro & Fernanda",
        whatsapp_contato="75999887766",
        vagas_abertas=True,
        ativo=True,
    )
