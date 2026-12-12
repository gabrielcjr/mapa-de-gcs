"""Formulários públicos do Mapa de GCs com validação LGPD."""

from django import forms

from mapa.models import CategoriaGC, GrupoCrescimento, InteresseGC


class InteresseGCForm(forms.ModelForm):
    consentimento_lgpd = forms.BooleanField(
        required=True,
        label=(
            "Autorizo a equipe de acolhimento a entrar em contato pelo meu WhatsApp "
            "para me conectar a um GC (LGPD)."
        ),
        error_messages={
            "required": "Você precisa autorizar o contato para enviarmos o convite do GC."
        },
    )

    class Meta:
        model = InteresseGC
        fields = [
            "nome",
            "telefone_whatsapp",
            "email",
            "cidade",
            "bairro_preferencia",
            "categoria_preferencia",
            "grupo_escolhido",
            "melhor_dia",
            "mensagem",
            "consentimento_lgpd",
        ]
        widgets = {
            "nome": forms.TextInput(
                attrs={
                    "placeholder": "Seu nome completo",
                    "autocomplete": "name",
                }
            ),
            "telefone_whatsapp": forms.TextInput(
                attrs={
                    "placeholder": "(75) 99999-0000",
                    "autocomplete": "tel",
                }
            ),
            "email": forms.EmailInput(
                attrs={
                    "placeholder": "voce@exemplo.com (opcional)",
                    "autocomplete": "email",
                }
            ),
            "cidade": forms.TextInput(
                attrs={
                    "placeholder": "Feira de Santana",
                }
            ),
            "bairro_preferencia": forms.TextInput(
                attrs={
                    "placeholder": "Ex.: Santa Mônica, Kalilândia, SIM...",
                }
            ),
            "mensagem": forms.Textarea(
                attrs={
                    "rows": 2,
                    "placeholder": "Conte se procura para casal, jovens, dia específico...",
                }
            ),
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields["categoria_preferencia"].queryset = CategoriaGC.objects.filter(
            ativa=True
        ).order_by("ordem", "nome")
        self.fields["categoria_preferencia"].empty_label = "Qualquer categoria"
        self.fields["grupo_escolhido"].queryset = (
            GrupoCrescimento.objects.select_related("categoria")
            .filter(ativo=True)
            .order_by("bairro", "nome")
        )
        self.fields["grupo_escolhido"].empty_label = (
            "Me indique o melhor GC perto de mim"
        )
        self.fields["melhor_dia"].choices = [
            ("", "Qualquer dia da semana"),
            *GrupoCrescimento.DiaSemana.choices,
        ]
