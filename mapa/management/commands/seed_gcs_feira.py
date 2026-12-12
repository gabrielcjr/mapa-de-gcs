"""
Comando `python manage.py seed_gcs_feira`:
Popula categorias, Grupos de Crescimento (GCs) em Feira de Santana - BA e região
metropolitana (São Gonçalo dos Campos e Conceição do Jacuípe) e leads demonstrativos.
"""

from datetime import time
from decimal import Decimal

from django.core.management.base import BaseCommand
from django.db import transaction

from mapa.geo import BAIRROS_FEIRA_REGIAO
from mapa.models import CategoriaGC, GrupoCrescimento, InteresseGC

CATEGORIAS_PADRAO = [
    {
        "nome": "Para Todos",
        "slug": "para-todos",
        "subtitulo": "GC MISTO",
        "cor_hex": "#FF7A00",
        "descricao": "Grupos abertos para toda a família, vizinhos e visitantes.",
        "ordem": 1,
    },
    {
        "nome": "Casais",
        "slug": "casais",
        "subtitulo": "FAMÍLIAS",
        "cor_hex": "#F59E0B",
        "descricao": "Encontros voltados para casamento, lar e vida em família.",
        "ordem": 2,
    },
    {
        "nome": "Jovens",
        "slug": "jovens",
        "subtitulo": "NEXT",
        "cor_hex": "#38BDF8",
        "descricao": "Comunhão, propósito e amizade para jovens e universitários.",
        "ordem": 3,
    },
    {
        "nome": "Mulheres",
        "slug": "mulheres",
        "subtitulo": "GC PINK",
        "cor_hex": "#EC4899",
        "descricao": "Ambiente acolhedor de cuidado, oração e encorajamento entre mulheres.",
        "ordem": 4,
    },
    {
        "nome": "Homens",
        "slug": "homens",
        "subtitulo": "GC MAXIMUS",
        "cor_hex": "#10B981",
        "descricao": "Irmandade, discipulado e mentoria prática para homens.",
        "ordem": 5,
    },
    {
        "nome": "Adolescentes",
        "slug": "adolescentes",
        "subtitulo": "GC TEEN",
        "cor_hex": "#A855F7",
        "descricao": "Conexão dinâmica e discipulado para adolescentes de 13 a 17 anos.",
        "ordem": 6,
    },
]

DENSIDADE_POR_BAIRRO = {
    "Santa Mônica": 8,
    "SIM": 8,
    "Kalilândia": 6,
    "Sobradinho": 5,
    "Cidade Nova": 5,
    "Tomba": 5,
    "Mangabeira": 5,
    "Capuchinhos": 5,
    "Ponto Central": 5,
    "Brasília": 4,
    "Papagaio": 4,
    "Feira X": 4,
    "Muchila": 4,
    "Campo Limpo": 4,
    "Centro": 4,
    "Parque Getúlio Vargas": 4,
    "Queimadinha": 3,
    "Caseb": 3,
    "Feira VI": 3,
    "Jardim Cruzeiro": 3,
    "Conceição": 3,
    "Santo Antônio dos Prazeres": 3,
    "Serraria Brasil": 2,
    "Lagoa Grande": 2,
    "Parque Ipê": 2,
    "Chácara São Cosme": 2,
    "Parque Lagoa Subaé": 2,
    "Rua Nova": 2,
    "Baraúnas": 2,
    "Novo Horizonte": 1,
    "Jardim Acácia": 1,
    "Calumbi": 1,
    "Campo do Gado Novo": 1,
    "George Américo": 1,
    "Centro (São Gonçalo)": 2,
    "Boa Vista": 1,
    "Murilo Leite": 1,
    "Centro (Berimbau)": 2,
    "Baldez": 1,
}

TEMAS_GC = [
    "Novos Começos",
    "Esperança",
    "Aliança",
    "Vida em Comum",
    "Raízes",
    "Conexão",
    "Propósito",
    "Graça",
    "Farol",
    "Caminho",
    "Mesa Viva",
    "Renovo",
    "Paz",
    "Comunhão",
]

LIDERES_CASAL = [
    "Lucas & Mariana",
    "Rafael & Camila",
    "Tiago & Juliana",
    "Matheus & Rebeca",
    "Daniel & Larissa",
    "Pedro & Fernanda",
    "André & Beatriz",
    "Felipe & Amanda",
    "Gabriel & Ana Clara",
    "João & Vitória",
    "Bruno & Letícia",
    "Vinícius & Débora",
]

LIDERES_MULHERES = [
    "Camila & Priscila",
    "Juliana & Ester",
    "Larissa & Raquel",
    "Fernanda & Aline",
    "Beatriz & Helena",
]

LIDERES_HOMENS = [
    "Tiago & Rodrigo",
    "Matheus & Paulo",
    "Daniel & Henrique",
    "Rafael & Marcos",
    "André & Eduardo",
]

REFERENCIAS_POR_BAIRRO = {
    "Santa Mônica": "Próximo à Av. Maria Quitéria / Parque da Cidade",
    "SIM": "Região da Av. Artêmia Pires / Condomínios do SIM",
    "Kalilândia": "Próximo à Av. Getúlio Vargas / Rua São Domingos",
    "Sobradinho": "Próximo à Praça do Sobradinho / Av. José Falcão",
    "Cidade Nova": "Próximo à Av. João Durval / Posto Cidade Nova",
    "Tomba": "Próximo à Praça do Tomba / Av. Transnordestina",
    "Mangabeira": "Região da Av. Iguatemi / Próximo ao Mercado de Mangabeira",
    "Capuchinhos": "Próximo à Igreja dos Capuchinhos / Av. Frei Félix",
    "Ponto Central": "Próximo à Av. João Durval / Shopping Boulevard",
    "Brasília": "Próximo à Praça da Brasília / Av. Eduardo Fróes",
    "Papagaio": "Região da Av. Ayrton Senna / Expansão do Papagaio",
    "Feira X": "Próximo à Praça Principal do Feira X",
    "Muchila": "Próximo à Av. de Canal / Praça do Muchila",
    "Campo Limpo": "Próximo à Praça do Campo Limpo / UEFS Sul",
    "Centro": "Próximo à Praça da Matriz / Av. Senhor dos Passos",
    "Parque Getúlio Vargas": "Próximo à Av. Getúlio Vargas / Parque da Lagoa",
    "Feira VI": "Próximo ao Campus da UEFS / Praça do Feira VI",
    "Centro (São Gonçalo)": "Próximo à Praça da Matriz de São Gonçalo",
    "Centro (Berimbau)": "Próximo à Praça Manoel Teixeira / Centro",
}

DIAS_SEMANA = [
    GrupoCrescimento.DiaSemana.TERCA,
    GrupoCrescimento.DiaSemana.QUARTA,
    GrupoCrescimento.DiaSemana.QUINTA,
    GrupoCrescimento.DiaSemana.SEXTA,
    GrupoCrescimento.DiaSemana.SABADO,
]

HORARIOS = [
    time(19, 30),
    time(20, 0),
    time(20, 0),
    time(19, 0),
    time(17, 0),
]

OFFSETS = [
    (0.0000, 0.0000),
    (0.0021, -0.0018),
    (-0.0019, 0.0024),
    (0.0032, 0.0019),
    (-0.0028, -0.0021),
    (0.0014, 0.0035),
    (-0.0034, 0.0011),
    (0.0027, -0.0033),
]


class Command(BaseCommand):
    help = (
        "Carrega categorias e Grupos de Crescimento (GCs) de Feira de Santana - BA "
        "e região metropolitana (São Gonçalo dos Campos e Conceição do Jacuípe)."
    )

    def add_arguments(self, parser):
        parser.add_argument(
            "--refresh",
            action="store_true",
            help="Remove registros anteriores antes de recarregar a base inicial.",
        )

    @transaction.atomic
    def handle(self, *args, **options):
        if options["refresh"]:
            InteresseGC.objects.all().delete()
            GrupoCrescimento.objects.all().delete()
            CategoriaGC.objects.all().delete()
            self.stdout.write(
                self.style.WARNING("Registros anteriores removidos (--refresh).")
            )

        categorias_map = {}
        for item in CATEGORIAS_PADRAO:
            cat, _ = CategoriaGC.objects.update_or_create(
                slug=item["slug"],
                defaults={
                    "nome": item["nome"],
                    "subtitulo": item["subtitulo"],
                    "cor_hex": item["cor_hex"],
                    "descricao": item["descricao"],
                    "ordem": item["ordem"],
                    "ativa": True,
                },
            )
            categorias_map[cat.slug] = cat

        cats_lista = [categorias_map[c["slug"]] for c in CATEGORIAS_PADRAO]
        total_criados_ou_atualizados = 0
        indice_global = 0

        for bairro, cidade, regiao, lat_base, lng_base, cep in BAIRROS_FEIRA_REGIAO:
            qtd = DENSIDADE_POR_BAIRRO.get(bairro, 2)
            ref_base = REFERENCIAS_POR_BAIRRO.get(
                bairro, f"Região central do bairro {bairro} ({cidade})"
            )

            for i in range(qtd):
                cat = cats_lista[(indice_global + i) % len(cats_lista)]
                tema = TEMAS_GC[(indice_global + i) % len(TEMAS_GC)]
                d_lat, d_lng = OFFSETS[i % len(OFFSETS)]
                lat = Decimal(f"{lat_base + d_lat:.6f}")
                lng = Decimal(f"{lng_base + d_lng:.6f}")

                if cat.slug == "mulheres":
                    lideres = LIDERES_MULHERES[indice_global % len(LIDERES_MULHERES)]
                elif cat.slug == "homens":
                    lideres = LIDERES_HOMENS[indice_global % len(LIDERES_HOMENS)]
                else:
                    lideres = LIDERES_CASAL[indice_global % len(LIDERES_CASAL)]

                dia = DIAS_SEMANA[indice_global % len(DIAS_SEMANA)]
                horario = HORARIOS[indice_global % len(HORARIOS)]
                if cat.slug == "adolescentes":
                    dia = GrupoCrescimento.DiaSemana.SABADO
                    horario = time(17, 0)

                sufixo_num = "" if i == 0 else f" {i + 1}"
                nome_gc = f"GC {tema} — {bairro}{sufixo_num}"
                slug_fixo = f"gc-{cat.slug}-{indice_global + 1:03d}"
                whatsapp = f"75991{100000 + indice_global * 137:06d}"[:11]

                GrupoCrescimento.objects.update_or_create(
                    slug=slug_fixo,
                    defaults={
                        "nome": nome_gc,
                        "categoria": cat,
                        "cidade": cidade,
                        "bairro": bairro,
                        "regiao": regiao,
                        "ponto_referencia_publico": ref_base,
                        "endereco_privado": (
                            f"Rua Interna Reservada {100 + indice_global}, "
                            f"{bairro} (uso exclusivo pastoral)"
                        ),
                        "cep_aproximado": cep,
                        "latitude": lat,
                        "longitude": lng,
                        "dia_semana": dia,
                        "horario": horario,
                        "modalidade": GrupoCrescimento.Modalidade.PRESENCIAL,
                        "lideres_publicos": lideres,
                        "whatsapp_contato": whatsapp,
                        "vagas_abertas": (indice_global % 15 != 14),
                        "ativo": True,
                    },
                )
                total_criados_ou_atualizados += 1
                indice_global += 1

        # Leads demonstrativos iniciais apenas se a tabela estiver vazia
        if InteresseGC.objects.count() == 0:
            gc_santa_monica = GrupoCrescimento.objects.filter(
                bairro="Santa Mônica", ativo=True
            ).first()
            InteresseGC.objects.create(
                nome="Mariana Alves",
                telefone_whatsapp="(75) 99123-4567",
                cidade="Feira de Santana",
                bairro_preferencia="Santa Mônica",
                categoria_preferencia=categorias_map["casais"],
                grupo_escolhido=gc_santa_monica,
                melhor_dia=GrupoCrescimento.DiaSemana.QUINTA,
                mensagem="Eu e meu esposo gostaríamos de visitar nesta semana.",
                consentimento_lgpd=True,
                status=InteresseGC.Status.NOVO,
            )
            InteresseGC.objects.create(
                nome="Mateus Cerqueira",
                telefone_whatsapp="(75) 98845-1209",
                cidade="Feira de Santana",
                bairro_preferencia="SIM",
                categoria_preferencia=categorias_map["jovens"],
                melhor_dia=GrupoCrescimento.DiaSemana.SEXTA,
                mensagem="Procuro um GC jovem perto da Artêmia Pires.",
                consentimento_lgpd=True,
                status=InteresseGC.Status.EM_CONTATO,
            )
            InteresseGC.objects.create(
                nome="Carla Ribeiro",
                telefone_whatsapp="(75) 99210-3344",
                cidade="São Gonçalo dos Campos",
                bairro_preferencia="Centro (São Gonçalo)",
                categoria_preferencia=categorias_map["mulheres"],
                melhor_dia=GrupoCrescimento.DiaSemana.QUARTA,
                consentimento_lgpd=True,
                status=InteresseGC.Status.INTEGRADO,
            )

        bairros_ativos = (
            GrupoCrescimento.objects.filter(ativo=True)
            .values("cidade", "bairro")
            .distinct()
            .count()
        )
        cidades_ativas = (
            GrupoCrescimento.objects.filter(ativo=True)
            .values("cidade")
            .distinct()
            .count()
        )
        self.stdout.write(
            self.style.SUCCESS(
                f"Seed concluído: {CategoriaGC.objects.count()} categorias, "
                f"{total_criados_ou_atualizados} GCs em {bairros_ativos} bairros "
                f"e {cidades_ativas} cidades."
            )
        )
