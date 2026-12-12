"""Formulários do Painel Gestor (exclusivos para equipe staff)."""

from django import forms

from mapa.models import CategoriaGC, GrupoCrescimento, InteresseGC

INPUT_DARK_CLS = (
    "w-full rounded-xl border border-slate-700 bg-slate-900 px-3 py-2 "
    "text-sm text-white placeholder:text-slate-500 focus:border-[#FF7A00] focus:outline-none"
)
CHECKBOX_DARK_CLS = "h-4 w-4 rounded border-slate-600 accent-[#FF7A00]"


class CategoriaGCForm(forms.ModelForm):
    class Meta:
        model = CategoriaGC
        fields = ["nome", "subtitulo", "cor_hex", "descricao", "ordem", "ativa"]
        widgets = {
            "nome": forms.TextInput(attrs={"class": INPUT_DARK_CLS}),
            "subtitulo": forms.TextInput(attrs={"class": INPUT_DARK_CLS}),
            "cor_hex": forms.TextInput(
                attrs={"class": INPUT_DARK_CLS, "type": "color"}
            ),
            "descricao": forms.TextInput(attrs={"class": INPUT_DARK_CLS}),
            "ordem": forms.NumberInput(attrs={"class": INPUT_DARK_CLS}),
            "ativa": forms.CheckboxInput(attrs={"class": CHECKBOX_DARK_CLS}),
        }


class GrupoCrescimentoForm(forms.ModelForm):
    class Meta:
        model = GrupoCrescimento
        fields = [
            "nome",
            "categoria",
            "cidade",
            "bairro",
            "regiao",
            "ponto_referencia_publico",
            "endereco_privado",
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
        ]
        widgets = {
            "nome": forms.TextInput(attrs={"class": INPUT_DARK_CLS}),
            "categoria": forms.Select(attrs={"class": INPUT_DARK_CLS}),
            "cidade": forms.TextInput(attrs={"class": INPUT_DARK_CLS}),
            "bairro": forms.TextInput(attrs={"class": INPUT_DARK_CLS}),
            "regiao": forms.Select(attrs={"class": INPUT_DARK_CLS}),
            "ponto_referencia_publico": forms.TextInput(
                attrs={"class": INPUT_DARK_CLS}
            ),
            "endereco_privado": forms.TextInput(
                attrs={
                    "class": INPUT_DARK_CLS,
                    "placeholder": "Endereço completo (restrito ao painel/staff — LGPD)",
                }
            ),
            "cep_aproximado": forms.TextInput(attrs={"class": INPUT_DARK_CLS}),
            "latitude": forms.NumberInput(
                attrs={"class": INPUT_DARK_CLS, "step": "0.000001"}
            ),
            "longitude": forms.NumberInput(
                attrs={"class": INPUT_DARK_CLS, "step": "0.000001"}
            ),
            "dia_semana": forms.Select(attrs={"class": INPUT_DARK_CLS}),
            "horario": forms.TimeInput(
                attrs={"class": INPUT_DARK_CLS, "type": "time"}, format="%H:%M"
            ),
            "modalidade": forms.Select(attrs={"class": INPUT_DARK_CLS}),
            "lideres_publicos": forms.TextInput(attrs={"class": INPUT_DARK_CLS}),
            "whatsapp_contato": forms.TextInput(attrs={"class": INPUT_DARK_CLS}),
            "vagas_abertas": forms.CheckboxInput(attrs={"class": CHECKBOX_DARK_CLS}),
            "ativo": forms.CheckboxInput(attrs={"class": CHECKBOX_DARK_CLS}),
        }


class StatusInteresseForm(forms.ModelForm):
    class Meta:
        model = InteresseGC
        fields = ["status", "grupo_escolhido", "notas_internas"]
        widgets = {
            "status": forms.Select(attrs={"class": INPUT_DARK_CLS}),
            "grupo_escolhido": forms.Select(attrs={"class": INPUT_DARK_CLS}),
            "notas_internas": forms.Textarea(
                attrs={"class": INPUT_DARK_CLS, "rows": 2}
            ),
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields["grupo_escolhido"].queryset = GrupoCrescimento.objects.filter(
            ativo=True
        ).order_by("bairro", "nome")
        self.fields["grupo_escolhido"].empty_label = "Sem grupo definido ainda"
