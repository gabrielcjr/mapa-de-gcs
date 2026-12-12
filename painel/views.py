"""Views administrativas do Painel Gestor (acesso exclusivo para `is_staff=True`)."""

from functools import wraps

from django.conf import settings
from django.contrib import messages
from django.contrib.auth import authenticate, login, logout
from django.contrib.auth.forms import AuthenticationForm
from django.core.exceptions import PermissionDenied
from django.db.models import Count, Q
from django.shortcuts import get_object_or_404, redirect, render
from django.urls import reverse
from django.views.decorators.http import require_POST

from mapa.models import CategoriaGC, GrupoCrescimento, InteresseGC
from mapa.services import obter_estatisticas_mapa
from painel.forms import CategoriaGCForm, GrupoCrescimentoForm, StatusInteresseForm


def staff_required(view_func):
    """Redireciona anônimos para login e bloqueia com 403 usuários sem `is_staff`."""

    @wraps(view_func)
    def _wrapped(request, *args, **kwargs):
        if not request.user.is_authenticated:
            login_url = reverse("painel:login")
            return redirect(f"{login_url}?next={request.get_full_path()}")
        if not request.user.is_staff:
            raise PermissionDenied(
                "Acesso restrito exclusivamente à equipe administrativa (staff)."
            )
        return view_func(request, *args, **kwargs)

    return _wrapped


def login_view(request):
    """Tela de autenticação para a equipe pastoral/gestora."""
    if request.user.is_authenticated and request.user.is_staff:
        return redirect("painel:dashboard")

    form = AuthenticationForm(request, data=request.POST or None)
    if request.method == "POST" and form.is_valid():
        usuario = authenticate(
            request,
            username=form.cleaned_data["username"],
            password=form.cleaned_data["password"],
        )
        if usuario is not None and usuario.is_staff:
            login(request, usuario)
            destino = request.POST.get("next") or request.GET.get("next")
            return redirect(destino or "painel:dashboard")
        messages.error(
            request,
            "Conta sem permissão administrativa (`is_staff`).",
        )

    return render(
        request,
        "painel/login.html",
        {
            "form": form,
            "next": request.GET.get("next", ""),
        },
    )


@require_POST
def logout_view(request):
    logout(request)
    return redirect("mapa:index")


@staff_required
def dashboard(request):
    """Resumo executivo de GCs, bairros, categorias e fila de acolhimento."""
    stats = obter_estatisticas_mapa()
    total_inativos = GrupoCrescimento.objects.filter(ativo=False).count()
    leads_novos = InteresseGC.objects.filter(status=InteresseGC.Status.NOVO).count()
    leads_total = InteresseGC.objects.count()
    ultimos_leads = InteresseGC.objects.select_related(
        "categoria_preferencia", "grupo_escolhido"
    ).order_by("-criado_em")[:8]

    return render(
        request,
        "painel/dashboard.html",
        {
            "stats": stats,
            "total_inativos": total_inativos,
            "leads_novos": leads_novos,
            "leads_total": leads_total,
            "ultimos_leads": ultimos_leads,
        },
    )


@staff_required
def gcs_lista(request):
    """Listagem administrativa com filtro e acesso seguro ao `endereco_privado`."""
    q = (request.GET.get("q") or "").strip()
    cat_slug = (request.GET.get("categoria") or "").strip()
    cidade = (request.GET.get("cidade") or "").strip()
    status_ativo = (request.GET.get("ativo") or "").strip()

    qs = GrupoCrescimento.objects.select_related("categoria").all()
    if q:
        qs = qs.filter(
            Q(nome__icontains=q)
            | Q(bairro__icontains=q)
            | Q(lideres_publicos__icontains=q)
            | Q(ponto_referencia_publico__icontains=q)
        )
    if cat_slug:
        qs = qs.filter(categoria__slug=cat_slug)
    if cidade:
        qs = qs.filter(cidade__iexact=cidade)
    if status_ativo == "1":
        qs = qs.filter(ativo=True)
    elif status_ativo == "0":
        qs = qs.filter(ativo=False)

    categorias = CategoriaGC.objects.all().order_by("ordem", "nome")
    cidades = (
        GrupoCrescimento.objects.values_list("cidade", flat=True)
        .distinct()
        .order_by("cidade")
    )

    return render(
        request,
        "painel/gcs_lista.html",
        {
            "gcs": qs.order_by("-ativo", "cidade", "bairro", "nome"),
            "categorias": categorias,
            "cidades": cidades,
            "q": q,
            "cat_slug": cat_slug,
            "cidade": cidade,
            "status_ativo": status_ativo,
        },
    )


@staff_required
def gc_criar(request):
    """Cadastro de novo GC com mini-mapa Leaflet click-to-pin."""
    initial = {
        "cidade": "Feira de Santana",
        "latitude": f"{settings.FEIRA_DE_SANTANA_LAT:.6f}",
        "longitude": f"{settings.FEIRA_DE_SANTANA_LNG:.6f}",
    }
    form = GrupoCrescimentoForm(request.POST or None, initial=initial)
    if request.method == "POST" and form.is_valid():
        gc = form.save()
        messages.success(request, f"GC '{gc.nome}' cadastrado com sucesso!")
        return redirect("painel:gcs_lista")

    return render(
        request,
        "painel/gc_form.html",
        {
            "form": form,
            "titulo": "Novo Grupo de Crescimento (GC)",
            "feira_lat": settings.FEIRA_DE_SANTANA_LAT,
            "feira_lng": settings.FEIRA_DE_SANTANA_LNG,
        },
    )


@staff_required
def gc_editar(request, pk: int):
    """Edição de GC existente mantendo proteção LGPD do endereço privado."""
    gc = get_object_or_404(GrupoCrescimento, pk=pk)
    form = GrupoCrescimentoForm(request.POST or None, instance=gc)
    if request.method == "POST" and form.is_valid():
        gc = form.save()
        messages.success(request, f"GC '{gc.nome}' atualizado com sucesso!")
        return redirect("painel:gcs_lista")

    return render(
        request,
        "painel/gc_form.html",
        {
            "form": form,
            "gc": gc,
            "titulo": f"Editar GC · {gc.nome}",
            "feira_lat": float(gc.latitude),
            "feira_lng": float(gc.longitude),
        },
    )


@staff_required
@require_POST
def gc_alternar_ativo(request, pk: int):
    gc = get_object_or_404(GrupoCrescimento, pk=pk)
    gc.ativo = not gc.ativo
    gc.save(update_fields=["ativo", "atualizado_em"])
    estado = "ativado" if gc.ativo else "pausado"
    messages.info(request, f"GC '{gc.nome}' {estado} no mapa.")
    return redirect("painel:gcs_lista")


@staff_required
def categorias_lista(request):
    categorias = CategoriaGC.objects.annotate(total_gcs=Count("grupos")).order_by(
        "ordem", "nome"
    )
    return render(
        request,
        "painel/categorias_lista.html",
        {"categorias": categorias},
    )


@staff_required
def categoria_criar(request):
    form = CategoriaGCForm(request.POST or None)
    if request.method == "POST" and form.is_valid():
        cat = form.save()
        messages.success(request, f"Categoria '{cat.nome}' criada com sucesso!")
        return redirect("painel:categorias_lista")
    return render(
        request,
        "painel/categoria_form.html",
        {"form": form, "titulo": "Nova Categoria de GC"},
    )


@staff_required
def categoria_editar(request, pk: int):
    cat = get_object_or_404(CategoriaGC, pk=pk)
    form = CategoriaGCForm(request.POST or None, instance=cat)
    if request.method == "POST" and form.is_valid():
        cat = form.save()
        messages.success(request, f"Categoria '{cat.nome}' atualizada!")
        return redirect("painel:categorias_lista")
    return render(
        request,
        "painel/categoria_form.html",
        {"form": form, "cat": cat, "titulo": f"Editar Categoria · {cat.nome}"},
    )


@staff_required
def interessados_lista(request):
    """Fila de acolhimento de interessados vindos do formulário 'Quero Conhecer um GC'."""
    status_filtro = (request.GET.get("status") or "").strip()
    q = (request.GET.get("q") or "").strip()

    qs = InteresseGC.objects.select_related(
        "categoria_preferencia", "grupo_escolhido"
    ).all()
    if status_filtro:
        qs = qs.filter(status=status_filtro)
    if q:
        qs = qs.filter(
            Q(nome__icontains=q)
            | Q(bairro_preferencia__icontains=q)
            | Q(telefone_whatsapp__icontains=q)
        )

    grupos_ativos = GrupoCrescimento.objects.filter(ativo=True).order_by(
        "bairro", "nome"
    )

    return render(
        request,
        "painel/interessados_lista.html",
        {
            "interessados": qs.order_by("-criado_em"),
            "status_choices": InteresseGC.Status.choices,
            "grupos_ativos": grupos_ativos,
            "status_filtro": status_filtro,
            "q": q,
        },
    )


@staff_required
@require_POST
def interessado_atualizar_status(request, pk: int):
    interesse = get_object_or_404(InteresseGC, pk=pk)
    form = StatusInteresseForm(request.POST, instance=interesse)
    if form.is_valid():
        form.save()
        messages.success(
            request,
            f"Acolhimento de '{interesse.nome}' atualizado para {interesse.get_status_display()}.",
        )
    else:
        messages.error(request, "Não foi possível atualizar o registro.")
    return redirect("painel:interessados_lista")
