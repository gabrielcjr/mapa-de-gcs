"""
Camada de serviços do Mapa de GCs:
- Serialização pública estrita (sem `endereco_privado` — conformidade LGPD).
- Filtros de busca, KPIs agregados e ordenação geoespacial por proximidade.
"""

from django.db.models import Avg, Count

from mapa.geo import haversine_km, normalizar_texto, resolver_cep_ou_bairro
from mapa.models import CategoriaGC, GrupoCrescimento, InteresseGC


def serializar_gc_publico(
    gc: GrupoCrescimento, distancia_km: float | None = None
) -> dict:
    """
    Retorna apenas os campos públicos seguros de um GC.
    `endereco_privado` NUNCA deve ser incluído neste dicionário.
    """
    dados = {
        "id": gc.id,
        "nome": gc.nome,
        "slug": gc.slug,
        "categoria_slug": gc.categoria.slug,
        "categoria_nome": gc.categoria.nome,
        "categoria_subtitulo": gc.categoria.subtitulo,
        "cor_hex": gc.categoria.cor_hex,
        "cidade": gc.cidade,
        "bairro": gc.bairro,
        "regiao": gc.regiao,
        "regiao_label": gc.get_regiao_display(),
        "ponto_referencia_publico": gc.ponto_referencia_publico,
        "latitude": float(gc.latitude),
        "longitude": float(gc.longitude),
        "dia_semana": gc.dia_semana,
        "dia_semana_label": gc.get_dia_semana_display(),
        "horario": gc.horario.strftime("%H:%M"),
        "modalidade": gc.modalidade,
        "modalidade_label": gc.get_modalidade_display(),
        "lideres_publicos": gc.lideres_publicos,
        "whatsapp_url": gc.whatsapp_url(),
        "vagas_abertas": gc.vagas_abertas,
    }
    if distancia_km is not None:
        dados["distancia_km"] = round(distancia_km, 2)
    return dados


def filtrar_gcs_publicos(
    categoria: str | None = None,
    cidade: str | None = None,
    bairro: str | None = None,
    dia: str | None = None,
    q: str | None = None,
):
    """Filtra grupos ativos no mapa mantendo apenas categorias ativas."""
    qs = GrupoCrescimento.objects.select_related("categoria").filter(
        ativo=True, categoria__ativa=True
    )

    if categoria and categoria not in ("todos", "all"):
        qs = qs.filter(categoria__slug=categoria.strip())

    if cidade:
        qs = qs.filter(cidade__iexact=cidade.strip())

    if dia:
        qs = qs.filter(dia_semana=dia.strip().upper())

    if bairro:
        termo_bairro = normalizar_texto(bairro)
        ids_match = [gc.id for gc in qs if termo_bairro in normalizar_texto(gc.bairro)]
        qs = qs.filter(id__in=ids_match)

    if q:
        termo = normalizar_texto(q)
        if termo:
            ids_match = [
                gc.id
                for gc in qs
                if (
                    termo in normalizar_texto(gc.nome)
                    or termo in normalizar_texto(gc.bairro)
                    or termo in normalizar_texto(gc.cidade)
                    or termo in normalizar_texto(gc.ponto_referencia_publico)
                    or termo in normalizar_texto(gc.lideres_publicos)
                    or termo in normalizar_texto(gc.categoria.nome)
                )
            ]
            qs = qs.filter(id__in=ids_match)

    return qs


def obter_estatisticas_mapa(qs=None) -> dict:
    """Calcula KPIs de GCs, bairros, cidades, contagens por categoria e ticker."""
    base_qs = (
        qs
        if qs is not None
        else GrupoCrescimento.objects.select_related("categoria").filter(
            ativo=True, categoria__ativa=True
        )
    )

    total_gcs = base_qs.count()
    total_bairros = base_qs.values("cidade", "bairro").distinct().count()
    total_cidades = base_qs.values("cidade").distinct().count()

    contagens_por_cat = dict(
        base_qs.values("categoria_id")
        .annotate(total=Count("id"))
        .values_list("categoria_id", "total")
    )

    categorias = []
    for cat in CategoriaGC.objects.filter(ativa=True).order_by("ordem", "nome"):
        categorias.append(
            {
                "id": cat.id,
                "nome": cat.nome,
                "slug": cat.slug,
                "subtitulo": cat.subtitulo,
                "cor_hex": cat.cor_hex,
                "total": contagens_por_cat.get(cat.id, 0),
            }
        )

    bairros_ticker = []
    bairros_agregados = (
        base_qs.values("bairro", "cidade")
        .annotate(
            total=Count("id"),
            lat=Avg("latitude"),
            lng=Avg("longitude"),
        )
        .order_by("-total", "bairro")
    )
    for item in bairros_agregados:
        bairros_ticker.append(
            {
                "bairro": item["bairro"],
                "cidade": item["cidade"],
                "total": item["total"],
                "lat": float(item["lat"]) if item["lat"] is not None else -12.259720,
                "lng": float(item["lng"]) if item["lng"] is not None else -38.964720,
            }
        )

    cidades = list(
        base_qs.values_list("cidade", flat=True).distinct().order_by("cidade")
    )

    return {
        "total_gcs": total_gcs,
        "total_bairros": total_bairros,
        "total_cidades": total_cidades,
        "categorias": categorias,
        "bairros_ticker": bairros_ticker,
        "cidades": cidades,
    }


def resolver_origem_busca(termo: str = "", cep: str = "", lat=None, lng=None):
    """
    Tenta determinar uma coordenada de referência (lat, lng, label) a partir
    de GPS explícito, CEP, catálogo de bairros ou média dos GCs no banco.
    """
    if lat is not None and lng is not None:
        try:
            return float(lat), float(lng), "Sua localização atual (GPS)"
        except (TypeError, ValueError):
            pass

    consulta = (cep or termo or "").strip()
    if not consulta:
        return None

    resolvido = resolver_cep_ou_bairro(consulta)
    if resolvido:
        return resolvido

    # Fallback para bairros cadastrados dinamicamente no banco
    alvo = normalizar_texto(consulta)
    if alvo:
        candidatos = [
            gc
            for gc in GrupoCrescimento.objects.filter(ativo=True)
            if alvo in normalizar_texto(gc.bairro) or alvo in normalizar_texto(gc.nome)
        ]
        if candidatos:
            media_lat = sum(float(g.latitude) for g in candidatos) / len(candidatos)
            media_lng = sum(float(g.longitude) for g in candidatos) / len(candidatos)
            return media_lat, media_lng, candidatos[0].bairro

    return None


def buscar_gcs_proximos(
    lat: float,
    lng: float,
    categoria_slug: str | None = None,
    dia: str | None = None,
    cidade: str | None = None,
    limite: int = 12,
) -> list[dict]:
    """Retorna os GCs ativos ordenados pela menor distância Haversine."""
    qs = filtrar_gcs_publicos(categoria=categoria_slug, cidade=cidade, dia=dia)
    calculados = []
    for gc in qs:
        distancia = haversine_km(lat, lng, float(gc.latitude), float(gc.longitude))
        calculados.append((distancia, gc))

    calculados.sort(key=lambda item: (item[0], item[1].nome))
    return [
        serializar_gc_publico(gc, distancia_km=dist) for dist, gc in calculados[:limite]
    ]


def sugerir_gcs_para_interesse(interesse: InteresseGC, limite: int = 3) -> list[dict]:
    """Sugere GCs compatíveis após o envio do formulário 'Quero Conhecer um GC'."""
    if interesse.grupo_escolhido and interesse.grupo_escolhido.ativo:
        return [serializar_gc_publico(interesse.grupo_escolhido)]

    qs = GrupoCrescimento.objects.select_related("categoria").filter(
        ativo=True, categoria__ativa=True, vagas_abertas=True
    )
    if interesse.cidade:
        qs_cidade = qs.filter(cidade__iexact=interesse.cidade.strip())
        if qs_cidade.exists():
            qs = qs_cidade

    if interesse.categoria_preferencia_id:
        qs_cat = qs.filter(categoria_id=interesse.categoria_preferencia_id)
        if qs_cat.exists():
            qs = qs_cat

    alvo_bairro = normalizar_texto(interesse.bairro_preferencia)
    if alvo_bairro:
        do_bairro = [gc for gc in qs if alvo_bairro in normalizar_texto(gc.bairro)]
        if do_bairro:
            return [serializar_gc_publico(gc) for gc in do_bairro[:limite]]

        origem = resolver_cep_ou_bairro(interesse.bairro_preferencia)
        if origem:
            lat, lng, _label = origem
            cat_slug = (
                interesse.categoria_preferencia.slug
                if interesse.categoria_preferencia
                else None
            )
            return buscar_gcs_proximos(lat, lng, categoria_slug=cat_slug, limite=limite)

    return [serializar_gc_publico(gc) for gc in qs[:limite]]
