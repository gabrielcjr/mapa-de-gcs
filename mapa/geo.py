"""
Utilitários geoespaciais offline para Feira de Santana - BA e Região Metropolitana.

Inclui cálculo de distância Haversine e catálogo determinístico de bairros/CEPs
de Feira de Santana, São Gonçalo dos Campos e Conceição do Jacuípe.
"""

import math
import re
import unicodedata

# Cada entrada: (bairro, cidade, regiao, lat, lng, cep_exemplo)
BAIRROS_FEIRA_REGIAO = [
    # Feira de Santana — Centro e Eixo Central
    ("Centro", "Feira de Santana", "CENTRO", -12.259720, -38.964720, "44001-000"),
    ("Kalilândia", "Feira de Santana", "CENTRO", -12.255400, -38.953900, "44001-200"),
    (
        "Ponto Central",
        "Feira de Santana",
        "CENTRO",
        -12.250800,
        -38.957100,
        "44075-000",
    ),
    (
        "Serraria Brasil",
        "Feira de Santana",
        "CENTRO",
        -12.264900,
        -38.969800,
        "44003-000",
    ),
    ("Brasília", "Feira de Santana", "CENTRO", -12.267200, -38.951800, "44088-000"),
    ("Capuchinhos", "Feira de Santana", "CENTRO", -12.261900, -38.947600, "44076-000"),
    ("Queimadinha", "Feira de Santana", "SUL", -12.273800, -38.961500, "44050-000"),
    # Feira de Santana — Zona Leste / Vetor de Crescimento
    ("Santa Mônica", "Feira de Santana", "LESTE", -12.248500, -38.941800, "44077-000"),
    ("SIM", "Feira de Santana", "LESTE", -12.238200, -38.930800, "44085-000"),
    (
        "Parque Getúlio Vargas",
        "Feira de Santana",
        "LESTE",
        -12.252900,
        -38.939000,
        "44076-400",
    ),
    ("Caseb", "Feira de Santana", "LESTE", -12.250600, -38.949100, "44052-000"),
    ("Lagoa Grande", "Feira de Santana", "LESTE", -12.251800, -38.932500, "44052-500"),
    ("Conceição", "Feira de Santana", "LESTE", -12.247400, -38.926100, "44066-000"),
    ("Mangabeira", "Feira de Santana", "LESTE", -12.238900, -38.919500, "44056-000"),
    ("Papagaio", "Feira de Santana", "LESTE", -12.221500, -38.935500, "44059-000"),
    (
        "Santo Antônio dos Prazeres",
        "Feira de Santana",
        "LESTE",
        -12.215900,
        -38.912200,
        "44071-000",
    ),
    (
        "Chácara São Cosme",
        "Feira de Santana",
        "LESTE",
        -12.269200,
        -38.941200,
        "44088-500",
    ),
    (
        "Parque Lagoa Subaé",
        "Feira de Santana",
        "LESTE",
        -12.276400,
        -38.934800,
        "44079-000",
    ),
    # Feira de Santana — Zona Norte
    ("Sobradinho", "Feira de Santana", "NORTE", -12.242100, -38.972100, "44021-000"),
    ("Cidade Nova", "Feira de Santana", "NORTE", -12.233500, -38.964200, "44053-000"),
    ("Parque Ipê", "Feira de Santana", "NORTE", -12.233900, -38.948200, "44054-000"),
    ("Campo Limpo", "Feira de Santana", "NORTE", -12.225900, -38.973500, "44032-000"),
    (
        "Jardim Cruzeiro",
        "Feira de Santana",
        "NORTE",
        -12.238900,
        -38.972700,
        "44024-000",
    ),
    ("Feira VI", "Feira de Santana", "NORTE", -12.201500, -38.966500, "44036-000"),
    (
        "Novo Horizonte",
        "Feira de Santana",
        "NORTE",
        -12.207200,
        -38.979200,
        "44038-000",
    ),
    # Feira de Santana — Zona Sul & Oeste
    ("Muchila", "Feira de Santana", "SUL", -12.275200, -38.958200, "44006-000"),
    ("Tomba", "Feira de Santana", "SUL", -12.288200, -38.963900, "44090-000"),
    ("Feira X", "Feira de Santana", "SUL", -12.283200, -38.947800, "44092-000"),
    ("Jardim Acácia", "Feira de Santana", "SUL", -12.279400, -38.977600, "44004-000"),
    ("Calumbi", "Feira de Santana", "OESTE", -12.281500, -38.986200, "44009-000"),
    ("Rua Nova", "Feira de Santana", "OESTE", -12.246100, -38.976500, "44023-000"),
    ("Baraúnas", "Feira de Santana", "OESTE", -12.253400, -38.983500, "44020-000"),
    (
        "Campo do Gado Novo",
        "Feira de Santana",
        "OESTE",
        -12.222500,
        -38.985200,
        "44034-000",
    ),
    (
        "George Américo",
        "Feira de Santana",
        "OESTE",
        -12.218200,
        -38.993100,
        "44042-000",
    ),
    # São Gonçalo dos Campos (Região Metropolitana)
    (
        "Centro (São Gonçalo)",
        "São Gonçalo dos Campos",
        "METROPOLITANA",
        -12.429200,
        -38.965100,
        "44330-000",
    ),
    (
        "Boa Vista",
        "São Gonçalo dos Campos",
        "METROPOLITANA",
        -12.423500,
        -38.958400,
        "44330-100",
    ),
    (
        "Murilo Leite",
        "São Gonçalo dos Campos",
        "METROPOLITANA",
        -12.435100,
        -38.970800,
        "44330-200",
    ),
    # Conceição do Jacuípe (Região Metropolitana)
    (
        "Centro (Berimbau)",
        "Conceição do Jacuípe",
        "METROPOLITANA",
        -12.316400,
        -38.765200,
        "44245-000",
    ),
    (
        "Baldez",
        "Conceição do Jacuípe",
        "METROPOLITANA",
        -12.323800,
        -38.758100,
        "44245-100",
    ),
]

# Mapeamento determinístico de prefixos de CEP (5 dígitos) para bairros
PREFIXOS_CEP = {
    "44001": ("Centro / Kalilândia", -12.257500, -38.959300),
    "44002": ("Centro", -12.259720, -38.964720),
    "44003": ("Serraria Brasil", -12.264900, -38.969800),
    "44004": ("Jardim Acácia", -12.279400, -38.977600),
    "44005": ("Centro", -12.261000, -38.966000),
    "44006": ("Muchila", -12.275200, -38.958200),
    "44009": ("Calumbi", -12.281500, -38.986200),
    "44020": ("Baraúnas", -12.253400, -38.983500),
    "44021": ("Sobradinho", -12.242100, -38.972100),
    "44023": ("Rua Nova", -12.246100, -38.976500),
    "44024": ("Jardim Cruzeiro", -12.238900, -38.972700),
    "44032": ("Campo Limpo", -12.225900, -38.973500),
    "44034": ("Campo do Gado Novo", -12.222500, -38.985200),
    "44036": ("Feira VI", -12.201500, -38.966500),
    "44038": ("Novo Horizonte", -12.207200, -38.979200),
    "44042": ("George Américo", -12.218200, -38.993100),
    "44050": ("Queimadinha", -12.273800, -38.961500),
    "44052": ("Caseb", -12.250600, -38.949100),
    "44053": ("Cidade Nova", -12.233500, -38.964200),
    "44054": ("Parque Ipê", -12.233900, -38.948200),
    "44056": ("Mangabeira", -12.238900, -38.919500),
    "44059": ("Papagaio", -12.221500, -38.935500),
    "44066": ("Conceição", -12.247400, -38.926100),
    "44071": ("Santo Antônio dos Prazeres", -12.215900, -38.912200),
    "44075": ("Ponto Central", -12.250800, -38.957100),
    "44076": ("Capuchinhos", -12.261900, -38.947600),
    "44077": ("Santa Mônica", -12.248500, -38.941800),
    "44079": ("Parque Lagoa Subaé", -12.276400, -38.934800),
    "44085": ("SIM", -12.238200, -38.930800),
    "44088": ("Brasília", -12.267200, -38.951800),
    "44090": ("Tomba", -12.288200, -38.963900),
    "44092": ("Feira X", -12.283200, -38.947800),
    "44245": ("Conceição do Jacuípe", -12.316400, -38.765200),
    "44330": ("São Gonçalo dos Campos", -12.429200, -38.965100),
}


def normalizar_texto(texto: str) -> str:
    """Remove acentos e normaliza espaços/caixa para buscas determinísticas."""
    decomp = unicodedata.normalize("NFKD", texto or "")
    sem_acento = "".join(ch for ch in decomp if not unicodedata.combining(ch))
    return " ".join(sem_acento.lower().split())


def normalizar_cep(valor: str) -> str:
    """Extrai dígitos de um CEP informado pelo usuário."""
    return re.sub(r"\D", "", valor or "")


def haversine_km(lat1: float, lng1: float, lat2: float, lng2: float) -> float:
    """Calcula distância ortodrômica (em km) entre dois pontos geográficos."""
    raio_terra_km = 6371.0
    phi1 = math.radians(float(lat1))
    phi2 = math.radians(float(lat2))
    delta_phi = math.radians(float(lat2) - float(lat1))
    delta_lambda = math.radians(float(lng2) - float(lng1))

    a = (
        math.sin(delta_phi / 2) ** 2
        + math.cos(phi1) * math.cos(phi2) * math.sin(delta_lambda / 2) ** 2
    )
    c = 2 * math.atan2(math.sqrt(a), math.sqrt(1 - a))
    return raio_terra_km * c


def resolver_cep_ou_bairro(termo: str):
    """
    Resolve offline um CEP (ex.: 44077-000) ou nome de bairro/cidade em
    (latitude, longitude, label_legivel). Retorna None se não reconhecido.
    """
    limpo = (termo or "").strip()
    if not limpo:
        return None

    digitos = normalizar_cep(limpo)
    if len(digitos) >= 5 and digitos.startswith("44"):
        prefixo5 = digitos[:5]
        if prefixo5 in PREFIXOS_CEP:
            nome, lat, lng = PREFIXOS_CEP[prefixo5]
            cep_fmt = f"{digitos[:5]}-{digitos[5:8]}" if len(digitos) == 8 else prefixo5
            return lat, lng, f"CEP {cep_fmt} ({nome})"
        if digitos.startswith(("440", "441")):
            return -12.259720, -38.964720, f"CEP {digitos[:5]} (Feira de Santana)"
        if digitos.startswith("4433"):
            return -12.429200, -38.965100, f"CEP {digitos[:5]} (São Gonçalo dos Campos)"
        if digitos.startswith("4424"):
            return -12.316400, -38.765200, f"CEP {digitos[:5]} (Conceição do Jacuípe)"

    alvo = normalizar_texto(limpo)
    if not alvo:
        return None

    # Prioridade 1: correspondência exata no bairro
    for bairro, cidade, _regiao, lat, lng, _cep in BAIRROS_FEIRA_REGIAO:
        if normalizar_texto(bairro) == alvo:
            return lat, lng, f"{bairro} · {cidade}"

    # Prioridade 2: correspondência parcial no bairro ou cidade
    for bairro, cidade, _regiao, lat, lng, _cep in BAIRROS_FEIRA_REGIAO:
        if alvo in normalizar_texto(bairro):
            return lat, lng, f"{bairro} · {cidade}"

    for bairro, cidade, _regiao, lat, lng, _cep in BAIRROS_FEIRA_REGIAO:
        if alvo in normalizar_texto(cidade):
            return lat, lng, cidade

    return None
