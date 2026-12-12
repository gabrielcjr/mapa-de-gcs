"""
Modelos principais do Mapa de GCs (GC Maps — Feira de Santana - BA e Região).

Projetado com proteção LGPD desde a origem:
- Endereços residenciais privados ficam restritos ao campo `endereco_privado` (uso pastoral/staff).
- Campos públicos são validados contra inclusão acidental de CPF.
- Formulários de interesse exigem consentimento explícito LGPD.
"""

import re
from datetime import time
from decimal import Decimal
from urllib.parse import quote

from django.core.exceptions import ValidationError
from django.core.validators import MaxValueValidator, MinValueValidator
from django.db import models
from django.utils.text import slugify

CPF_REGEX = re.compile(r"\b\d{3}\.?\d{3}\.?\d{3}-?\d{2}\b")
COR_HEX_REGEX = re.compile(r"^#[0-9A-Fa-f]{6}$")


def validar_sem_cpf(valor: str):
    """Impede a gravação acidental de números de CPF em campos públicos."""
    if valor and CPF_REGEX.search(valor):
        raise ValidationError(
            "Por conformidade com a LGPD, não informe números de CPF nos campos públicos."
        )


def validar_cor_hex(valor: str):
    """Valida cor hexadecimal no formato #RRGGBB."""
    if valor and not COR_HEX_REGEX.match(valor):
        raise ValidationError("Informe uma cor hexadecimal válida no formato #RRGGBB.")


def gerar_slug_unico(
    model_cls, texto_base: str, pk_atual=None, max_len: int = 150
) -> str:
    """Gera slug único com sufixo numérico incremental em caso de colisão."""
    base = slugify(texto_base)[: max_len - 10] or "item"
    candidato = base
    contador = 2
    qs = model_cls.objects.all()
    if pk_atual:
        qs = qs.exclude(pk=pk_atual)
    while qs.filter(slug=candidato).exists():
        candidato = f"{base}-{contador}"
        contador += 1
    return candidato


class CategoriaGC(models.Model):
    nome = models.CharField("Nome da Categoria", max_length=80, unique=True)
    slug = models.SlugField("Slug", max_length=100, unique=True, blank=True)
    subtitulo = models.CharField(
        "Subtítulo Curto",
        max_length=80,
        blank=True,
        help_text="Ex.: GC MISTO, FAMÍLIAS, NEXT, GC PINK.",
    )
    cor_hex = models.CharField(
        "Cor de Destaque (Hex)",
        max_length=7,
        default="#FF7A00",
        validators=[validar_cor_hex],
    )
    descricao = models.CharField(
        "Descrição Curta",
        max_length=220,
        blank=True,
        validators=[validar_sem_cpf],
    )
    ordem = models.PositiveSmallIntegerField("Ordem na Lista", default=0)
    ativa = models.BooleanField("Ativa", default=True, db_index=True)

    class Meta:
        ordering = ["ordem", "nome"]
        verbose_name = "Categoria de GC"
        verbose_name_plural = "Categorias de GC"

    def __str__(self):
        return self.nome

    def save(self, *args, **kwargs):
        if not self.slug:
            self.slug = gerar_slug_unico(CategoriaGC, self.nome, self.pk, max_len=100)
        super().save(*args, **kwargs)


class GrupoCrescimento(models.Model):
    class Regiao(models.TextChoices):
        CENTRO = "CENTRO", "Centro"
        NORTE = "NORTE", "Zona Norte"
        SUL = "SUL", "Zona Sul"
        LESTE = "LESTE", "Zona Leste"
        OESTE = "OESTE", "Zona Oeste"
        METROPOLITANA = "METROPOLITANA", "Região Metropolitana"

    class DiaSemana(models.TextChoices):
        SEGUNDA = "SEGUNDA", "Segunda-feira"
        TERCA = "TERCA", "Terça-feira"
        QUARTA = "QUARTA", "Quarta-feira"
        QUINTA = "QUINTA", "Quinta-feira"
        SEXTA = "SEXTA", "Sexta-feira"
        SABADO = "SABADO", "Sábado"
        DOMINGO = "DOMINGO", "Domingo"

    class Modalidade(models.TextChoices):
        PRESENCIAL = "PRESENCIAL", "Presencial"
        HIBRIDO = "HIBRIDO", "Híbrido"
        ONLINE = "ONLINE", "Online"

    nome = models.CharField(
        "Nome do GC",
        max_length=140,
        validators=[validar_sem_cpf],
    )
    slug = models.SlugField("Slug", max_length=160, unique=True, blank=True)
    categoria = models.ForeignKey(
        CategoriaGC,
        on_delete=models.PROTECT,
        related_name="grupos",
        verbose_name="Categoria",
    )
    cidade = models.CharField(
        "Cidade",
        max_length=100,
        default="Feira de Santana",
        db_index=True,
    )
    bairro = models.CharField("Bairro", max_length=100, db_index=True)
    regiao = models.CharField(
        "Região",
        max_length=20,
        choices=Regiao.choices,
        default=Regiao.CENTRO,
    )
    ponto_referencia_publico = models.CharField(
        "Ponto de Referência Público",
        max_length=180,
        validators=[validar_sem_cpf],
        help_text=(
            "Ex.: Próximo à Av. Getúlio Vargas ou praça principal do bairro. "
            "Nunca informe endereço residencial completo."
        ),
    )
    endereco_privado = models.CharField(
        "Endereço Privado do Anfitrião (Uso Interno/LGPD)",
        max_length=240,
        blank=True,
        help_text="Restrito à liderança no painel. Nunca exibido publicamente no mapa.",
    )
    cep_aproximado = models.CharField(
        "CEP Aproximado do Bairro",
        max_length=12,
        blank=True,
    )
    latitude = models.DecimalField(
        "Latitude",
        max_digits=9,
        decimal_places=6,
        validators=[
            MinValueValidator(Decimal("-90")),
            MaxValueValidator(Decimal("90")),
        ],
    )
    longitude = models.DecimalField(
        "Longitude",
        max_digits=9,
        decimal_places=6,
        validators=[
            MinValueValidator(Decimal("-180")),
            MaxValueValidator(Decimal("180")),
        ],
    )
    dia_semana = models.CharField(
        "Dia da Semana",
        max_length=12,
        choices=DiaSemana.choices,
        default=DiaSemana.QUINTA,
        db_index=True,
    )
    horario = models.TimeField("Horário", default=time(20, 0))
    modalidade = models.CharField(
        "Modalidade",
        max_length=15,
        choices=Modalidade.choices,
        default=Modalidade.PRESENCIAL,
    )
    lideres_publicos = models.CharField(
        "Líderes (Nome Público)",
        max_length=120,
        validators=[validar_sem_cpf],
        help_text="Ex.: Lucas & Mariana",
    )
    whatsapp_contato = models.CharField(
        "WhatsApp de Contato",
        max_length=25,
        blank=True,
        help_text="DDD + número (ex.: 75999990000).",
    )
    vagas_abertas = models.BooleanField("Vagas Abertas", default=True)
    ativo = models.BooleanField("Ativo no Mapa", default=True, db_index=True)
    criado_em = models.DateTimeField("Criado em", auto_now_add=True)
    atualizado_em = models.DateTimeField("Atualizado em", auto_now=True)

    class Meta:
        ordering = ["cidade", "bairro", "nome"]
        verbose_name = "Grupo de Crescimento (GC)"
        verbose_name_plural = "Grupos de Crescimento (GCs)"
        indexes = [
            models.Index(fields=["ativo", "categoria"]),
            models.Index(fields=["cidade", "bairro"]),
        ]

    def __str__(self):
        return f"{self.nome} ({self.bairro} · {self.cidade})"

    def save(self, *args, **kwargs):
        if not self.slug:
            self.slug = gerar_slug_unico(
                GrupoCrescimento,
                f"{self.nome}-{self.bairro}",
                self.pk,
                max_len=160,
            )
        super().save(*args, **kwargs)

    def whatsapp_url(self) -> str:
        """Monta URL oficial wa.me com mensagem amigável para o visitante."""
        digitos = re.sub(r"\D", "", self.whatsapp_contato or "")
        if not digitos:
            return ""
        if len(digitos) in (10, 11):
            digitos = f"55{digitos}"
        texto = (
            f"Olá! Vi o {self.nome} no Mapa de GCs (bairro {self.bairro}, "
            f"{self.cidade}) e gostaria de saber mais para visitar."
        )
        return f"https://wa.me/{digitos}?text={quote(texto)}"


class InteresseGC(models.Model):
    class Status(models.TextChoices):
        NOVO = "NOVO", "Novo"
        EM_CONTATO = "EM_CONTATO", "Em contato"
        DIRECIONADO = "DIRECIONADO", "Direcionado"
        INTEGRADO = "INTEGRADO", "Integrado"
        ARQUIVADO = "ARQUIVADO", "Arquivado"

    nome = models.CharField(
        "Nome",
        max_length=140,
        validators=[validar_sem_cpf],
    )
    telefone_whatsapp = models.CharField("WhatsApp", max_length=25)
    email = models.EmailField("E-mail (opcional)", blank=True)
    cidade = models.CharField("Cidade", max_length=100, default="Feira de Santana")
    bairro_preferencia = models.CharField("Bairro de Preferência", max_length=100)
    categoria_preferencia = models.ForeignKey(
        CategoriaGC,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="interessados",
        verbose_name="Categoria de Preferência",
    )
    grupo_escolhido = models.ForeignKey(
        GrupoCrescimento,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="interessados",
        verbose_name="GC Escolhido",
    )
    melhor_dia = models.CharField(
        "Melhor Dia",
        max_length=12,
        choices=GrupoCrescimento.DiaSemana.choices,
        blank=True,
    )
    mensagem = models.TextField(
        "Mensagem (opcional)",
        max_length=500,
        blank=True,
        validators=[validar_sem_cpf],
    )
    consentimento_lgpd = models.BooleanField(
        "Autorizo o contato da equipe de GCs (LGPD)",
        default=False,
    )
    status = models.CharField(
        "Status",
        max_length=16,
        choices=Status.choices,
        default=Status.NOVO,
        db_index=True,
    )
    notas_internas = models.TextField("Notas Internas", blank=True)
    criado_em = models.DateTimeField("Recebido em", auto_now_add=True)
    atualizado_em = models.DateTimeField("Atualizado em", auto_now=True)

    class Meta:
        ordering = ["-criado_em"]
        verbose_name = "Interessado em GC"
        verbose_name_plural = "Interessados em GCs"

    def __str__(self):
        return f"{self.nome} — {self.bairro_preferencia} ({self.get_status_display()})"

    def clean(self):
        super().clean()
        digitos = re.sub(r"\D", "", self.telefone_whatsapp or "")
        if len(digitos) < 10:
            raise ValidationError(
                {
                    "telefone_whatsapp": (
                        "Informe um número de WhatsApp válido com DDD (mínimo 10 dígitos)."
                    )
                }
            )
        if not self.consentimento_lgpd:
            raise ValidationError(
                {
                    "consentimento_lgpd": (
                        "É necessário autorizar o contato da equipe conforme a LGPD."
                    )
                }
            )

    def whatsapp_acolhimento_url(self) -> str:
        """Link WhatsApp para a equipe pastoral acolher o visitante."""
        digitos = re.sub(r"\D", "", self.telefone_whatsapp or "")
        if len(digitos) < 10:
            return ""
        if len(digitos) in (10, 11):
            digitos = f"55{digitos}"
        texto = (
            f"Olá {self.nome}! Recebemos seu cadastro no Mapa de GCs para o bairro "
            f"{self.bairro_preferencia}. Vamos conectar você a um grupo!"
        )
        return f"https://wa.me/{digitos}?text={quote(texto)}"
