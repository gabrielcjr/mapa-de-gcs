"""Configuração do Django Admin em Português para o Mapa de GCs."""

from django.contrib import admin

from mapa.models import CategoriaGC, GrupoCrescimento, InteresseGC


@admin.register(CategoriaGC)
class CategoriaGCAdmin(admin.ModelAdmin):
    list_display = ("nome", "subtitulo", "cor_hex", "ordem", "ativa")
    list_filter = ("ativa",)
    search_fields = ("nome", "subtitulo")
    prepopulated_fields = {"slug": ("nome",)}
    ordering = ("ordem", "nome")


@admin.register(GrupoCrescimento)
class GrupoCrescimentoAdmin(admin.ModelAdmin):
    list_display = (
        "nome",
        "categoria",
        "bairro",
        "cidade",
        "dia_semana",
        "horario",
        "vagas_abertas",
        "ativo",
    )
    list_filter = (
        "ativo",
        "vagas_abertas",
        "categoria",
        "cidade",
        "dia_semana",
        "regiao",
    )
    search_fields = (
        "nome",
        "bairro",
        "cidade",
        "lideres_publicos",
        "ponto_referencia_publico",
    )
    prepopulated_fields = {"slug": ("nome",)}
    fieldsets = (
        (
            "Dados Públicos no Mapa",
            {
                "fields": (
                    "nome",
                    "slug",
                    "categoria",
                    "cidade",
                    "bairro",
                    "regiao",
                    "ponto_referencia_publico",
                    "cep_aproximado",
                    "latitude",
                    "longitude",
                    "dia_semana",
                    "horario",
                    "modalidade",
                    "lideres_publicos",
                    "whatsapp_contato",
                    "vagas_abertas",
                    "ativo",
                )
            },
        ),
        (
            "Dados Internos / LGPD (Restritos à Liderança)",
            {
                "fields": ("endereco_privado",),
                "description": (
                    "Este endereço residencial nunca é exibido no mapa público ou API."
                ),
            },
        ),
    )


@admin.register(InteresseGC)
class InteresseGCAdmin(admin.ModelAdmin):
    list_display = (
        "nome",
        "bairro_preferencia",
        "cidade",
        "categoria_preferencia",
        "status",
        "consentimento_lgpd",
        "criado_em",
    )
    list_filter = ("status", "cidade", "categoria_preferencia", "consentimento_lgpd")
    search_fields = ("nome", "bairro_preferencia", "telefone_whatsapp", "email")
    readonly_fields = ("criado_em", "atualizado_em")
