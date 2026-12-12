/**
 * Controlador interativo do Mapa de GCs (Leaflet + Filtros + GPS + Modo Totem).
 */
(function () {
  "use strict";

  function lerJsonScript(id, fallback) {
    const el = document.getElementById(id);
    if (!el) return fallback;
    try {
      return JSON.parse(el.textContent);
    } catch {
      return fallback;
    }
  }

  function escaparHtml(str) {
    const div = document.createElement("div");
    div.textContent = str == null ? "" : String(str);
    return div.innerHTML;
  }

  function parseCoord(valor, fallback) {
    if (valor === null || valor === undefined || valor === "") return fallback;
    const n = parseFloat(String(valor).replace(",", "."));
    return Number.isFinite(n) ? n : fallback;
  }

  document.addEventListener("DOMContentLoaded", function () {
    const mapContainer = document.getElementById("gc-map");
    if (!mapContainer || typeof L === "undefined") return;

    const allGcs = lerJsonScript("gcs-initial-data", []);
    const bairrosTicker = lerJsonScript("bairros-ticker-data", []);
    const tileUrl =
      document.body.dataset.tileUrl ||
      "https://{s}.basemaps.cartocdn.com/dark_all/{z}/{x}/{y}{r}.png";

    const defaultLat = parseCoord(mapContainer.dataset.lat, -12.25972);
    const defaultLng = parseCoord(mapContainer.dataset.lng, -38.96472);
    const defaultZoom = parseInt(mapContainer.dataset.zoom || "13", 10);

    const map = L.map("gc-map", {
      zoomControl: false,
      attributionControl: true,
    }).setView([defaultLat, defaultLng], defaultZoom);

    L.control.zoom({ position: "topright" }).addTo(map);

    let fallbackTilesAtivo = false;
    const primaryTileLayer = L.tileLayer(tileUrl, {
      maxZoom: 19,
      subdomains: "abcd",
      attribution: "&copy; OpenStreetMap &copy; CARTO",
    }).addTo(map);

    primaryTileLayer.on("tileerror", function () {
      if (fallbackTilesAtivo) return;
      fallbackTilesAtivo = true;
      map.removeLayer(primaryTileLayer);
      mapContainer.classList.remove("gc-map-dark");
      mapContainer.classList.add("gc-map-osm-dark");
      L.tileLayer("https://{s}.tile.openstreetmap.org/{z}/{x}/{y}.png", {
        maxZoom: 19,
        attribution: "&copy; OpenStreetMap contributors",
      }).addTo(map);
    });

    if (typeof ResizeObserver !== "undefined") {
      const ro = new ResizeObserver(() => map.invalidateSize());
      ro.observe(mapContainer);
    }

    const markersLayer = L.layerGroup().addTo(map);
    let userLocationLayer = null;
    const markerById = new Map();

    const state = {
      categoria: mapContainer.dataset.initialCategory || "todos",
      cidade: mapContainer.dataset.initialCity || "",
      dia: mapContainer.dataset.initialDay || "",
      bairro: "",
      totem: document.body.classList.contains("totem-active"),
    };

    const kpiGcsEl = document.getElementById("kpi-total-gcs");
    const kpiBairrosEl = document.getElementById("kpi-total-bairros");
    const kpiCidadesEl = document.getElementById("kpi-total-cidades");

    const badgeKickerEl = document.getElementById("badge-cat-kicker");
    const badgeTitleEl = document.getElementById("badge-cat-title");
    const badgeSubtitleEl = document.getElementById("badge-cat-subtitle");
    const badgeCircleEl = document.getElementById("badge-cat-circle");

    const cityFilterEl = document.getElementById("filter-city");
    const dayFilterEl = document.getElementById("filter-day");
    const activeChipEl = document.getElementById("active-filter-chip");
    const activeChipTextEl = document.getElementById("active-filter-text");
    const resetFilterBtn = document.getElementById("btn-reset-filters");

    function criarPopupHtml(gc) {
      const cor = escaparHtml(gc.cor_hex || "#FF7A00");
      const modalUrl = `/quero-conhecer/?grupo_id=${encodeURIComponent(gc.id)}`;
      const vagasBadge = gc.vagas_abertas
        ? '<span class="inline-flex items-center gap-1 rounded-full bg-emerald-500/15 px-2 py-0.5 text-[10px] font-bold uppercase tracking-wider text-emerald-300 border border-emerald-500/30">Vagas abertas</span>'
        : '<span class="inline-flex items-center gap-1 rounded-full bg-amber-500/15 px-2 py-0.5 text-[10px] font-bold uppercase tracking-wider text-amber-300 border border-amber-500/30">Lista de espera</span>';

      const whatsBtn = gc.whatsapp_url
        ? `<a href="${escaparHtml(gc.whatsapp_url)}" target="_blank" rel="noopener noreferrer"
              class="inline-flex items-center justify-center rounded-xl border border-emerald-500/40 bg-emerald-500/15 px-3 py-2 text-xs font-bold text-emerald-300 hover:bg-emerald-500/25 transition">
              WhatsApp
           </a>`
        : "";

      return `
        <div class="p-4 text-slate-100">
          <div class="flex items-center justify-between gap-2 mb-2">
            <span class="inline-flex items-center gap-1.5 text-[10px] font-extrabold uppercase tracking-wider px-2.5 py-0.5 rounded-full bg-slate-800 border border-slate-700" style="color:${cor}">
              <span class="w-2 h-2 rounded-full" style="background:${cor}"></span>
              ${escaparHtml(gc.categoria_nome)}
            </span>
            ${vagasBadge}
          </div>
          <h3 class="text-sm font-extrabold text-white leading-snug mb-1">${escaparHtml(gc.nome)}</h3>
          <p class="text-xs font-semibold text-orange-400 mb-2">${escaparHtml(gc.bairro)} · ${escaparHtml(gc.cidade)}</p>
          <div class="space-y-1.5 text-xs text-slate-300 border-t border-slate-800 pt-2.5 mb-3">
            <p><span class="text-slate-400">Encontro:</span> <strong class="text-white">${escaparHtml(gc.dia_semana_label)} às ${escaparHtml(gc.horario)}</strong> (${escaparHtml(gc.modalidade_label)})</p>
            <p><span class="text-slate-400">Líderes:</span> <strong class="text-slate-100">${escaparHtml(gc.lideres_publicos)}</strong></p>
            <p><span class="text-slate-400">Referência:</span> ${escaparHtml(gc.ponto_referencia_publico)}</p>
          </div>
          <div class="flex items-center gap-2">
            <button type="button"
                    data-open-gc-modal="${escaparHtml(modalUrl)}"
                    class="flex-1 inline-flex items-center justify-center gap-1.5 rounded-xl bg-gradient-to-r from-[#FF7A00] to-amber-500 px-3 py-2 text-xs font-black uppercase tracking-wide text-slate-950 hover:brightness-110 transition cursor-pointer">
              Quero visitar →
            </button>
            ${whatsBtn}
          </div>
        </div>
      `;
    }

    function criarIconePin(corHex, destaque) {
      const cor = corHex || "#FF7A00";
      const size = destaque ? 20 : 16;
      return L.divIcon({
        className: "gc-div-icon",
        iconSize: [size, size],
        iconAnchor: [size / 2, size / 2],
        html: `
          <div class="gc-pin-wrapper" style="width:${size}px;height:${size}px;">
            <span class="gc-pin-halo" style="background:${cor};"></span>
            <span class="gc-pin-core" style="background:${cor};box-shadow:0 0 14px ${cor};"></span>
          </div>
        `,
      });
    }

    function atualizarBadgesEContadores(filtrados) {
      const bairrosUnicos = new Set(filtrados.map((g) => `${g.cidade}::${g.bairro}`));
      const cidadesUnicas = new Set(filtrados.map((g) => g.cidade));

      if (kpiGcsEl) kpiGcsEl.textContent = String(filtrados.length);
      if (kpiBairrosEl) kpiBairrosEl.textContent = String(bairrosUnicos.size);
      if (kpiCidadesEl) kpiCidadesEl.textContent = String(cidadesUnicas.size);

      const catBtn = document.querySelector(
        `.gc-cat-btn[data-category="${CSS.escape(state.categoria)}"]`
      );
      if (badgeTitleEl && badgeKickerEl && badgeSubtitleEl) {
        if (state.categoria === "todos" || !catBtn) {
          badgeKickerEl.textContent = "TODOS OS GRUPOS";
          badgeTitleEl.textContent = state.bairro
            ? `BAIRRO ${state.bairro.toUpperCase()}`
            : "MAPA DE GCs";
          if (badgeCircleEl) {
            badgeCircleEl.style.background =
              "linear-gradient(135deg, #FF7A00 0%, #F59E0B 100%)";
          }
        } else {
          const nome = catBtn.dataset.name || "GRUPOS";
          const sub = catBtn.dataset.subtitle || nome;
          const cor = catBtn.dataset.color || "#FF7A00";
          badgeKickerEl.textContent = sub;
          badgeTitleEl.textContent = `GC ${nome}`;
          if (badgeCircleEl) {
            badgeCircleEl.style.background = cor;
          }
        }
        badgeSubtitleEl.textContent = `${filtrados.length} GCs esperando por você em ${bairrosUnicos.size} bairros`;
      }

      if (activeChipEl && activeChipTextEl) {
        const partes = [];
        if (state.cidade) partes.push(state.cidade);
        if (state.bairro) partes.push(state.bairro);
        if (state.dia) partes.push(state.dia);
        if (partes.length > 0 || state.categoria !== "todos") {
          activeChipEl.classList.remove("hidden");
          activeChipTextEl.textContent =
            partes.length > 0
              ? `Filtro: ${partes.join(" · ")} (${filtrados.length})`
              : `Categoria selecionada (${filtrados.length})`;
        } else {
          activeChipEl.classList.add("hidden");
        }
      }
    }

    function renderizarMarcadores(ajustarZoom) {
      markersLayer.clearLayers();
      markerById.clear();

      const filtrados = allGcs.filter((gc) => {
        if (state.categoria !== "todos" && gc.categoria_slug !== state.categoria) {
          return false;
        }
        if (state.cidade && gc.cidade.toLowerCase() !== state.cidade.toLowerCase()) {
          return false;
        }
        if (state.dia && gc.dia_semana !== state.dia) {
          return false;
        }
        if (
          state.bairro &&
          gc.bairro.toLowerCase() !== state.bairro.toLowerCase()
        ) {
          return false;
        }
        return true;
      });

      const coords = [];
      filtrados.forEach((gc) => {
        const lat = parseCoord(gc.latitude, null);
        const lng = parseCoord(gc.longitude, null);
        if (lat === null || lng === null) return;
        const marker = L.marker([lat, lng], {
          icon: criarIconePin(gc.cor_hex, state.bairro !== ""),
          title: gc.nome,
        });
        marker.bindPopup(criarPopupHtml(gc), { maxWidth: 320 });
        marker.addTo(markersLayer);
        markerById.set(gc.id, marker);
        coords.push([lat, lng]);
      });

      atualizarBadgesEContadores(filtrados);

      if (ajustarZoom && coords.length > 0) {
        if (coords.length === 1) {
          map.flyTo(coords[0], 15, { duration: 0.7 });
        } else {
          map.flyToBounds(L.latLngBounds(coords), {
            padding: [48, 48],
            maxZoom: 15,
            duration: 0.7,
          });
        }
      }
    }

    function selecionarCategoria(slug, ajustarZoom) {
      state.categoria = slug || "todos";
      document.querySelectorAll(".gc-cat-btn").forEach((btn) => {
        btn.classList.toggle("is-active", btn.dataset.category === state.categoria);
      });
      renderizarMarcadores(Boolean(ajustarZoom));
    }

    document.querySelectorAll(".gc-cat-btn").forEach((btn) => {
      btn.addEventListener("click", function () {
        const slug = btn.dataset.category || "todos";
        selecionarCategoria(slug, state.cidade !== "" || state.bairro !== "");
      });
    });

    if (cityFilterEl) {
      cityFilterEl.addEventListener("change", function () {
        state.cidade = cityFilterEl.value;
        state.bairro = "";
        renderizarMarcadores(true);
      });
    }

    if (dayFilterEl) {
      dayFilterEl.addEventListener("change", function () {
        state.dia = dayFilterEl.value;
        renderizarMarcadores(false);
      });
    }

    if (resetFilterBtn) {
      resetFilterBtn.addEventListener("click", function () {
        resetarTudo();
      });
    }

    function resetarTudo() {
      state.categoria = "todos";
      state.cidade = "";
      state.dia = "";
      state.bairro = "";
      if (cityFilterEl) cityFilterEl.value = "";
      if (dayFilterEl) dayFilterEl.value = "";
      const proxPanel = document.getElementById("resultados-proximos-panel");
      if (proxPanel) proxPanel.innerHTML = "";
      selecionarCategoria("todos", false);
      map.flyTo([defaultLat, defaultLng], defaultZoom, { duration: 0.7 });
    }

    // Cliques no ticker inferior de bairros
    document.addEventListener("click", function (ev) {
      const tickerBtn = ev.target.closest("[data-ticker-bairro]");
      if (tickerBtn) {
        const bairroNome = tickerBtn.dataset.tickerBairro || "";
        const lat = parseCoord(tickerBtn.dataset.lat, NaN);
        const lng = parseCoord(tickerBtn.dataset.lng, NaN);
        state.bairro = state.bairro === bairroNome ? "" : bairroNome;
        renderizarMarcadores(false);
        if (!Number.isNaN(lat) && !Number.isNaN(lng)) {
          map.flyTo([lat, lng], state.bairro ? 15 : defaultZoom, { duration: 0.75 });
        }
        return;
      }

      // Botões "Quero visitar" dentro de popups Leaflet ou drawer de resultados
      const openModalBtn = ev.target.closest("[data-open-gc-modal]");
      if (openModalBtn) {
        const url = openModalBtn.dataset.openGcModal;
        abrirModalInteresseUrl(url);
        return;
      }

      // Focar marcador específico a partir da lista de próximos
      const focusGcBtn = ev.target.closest("[data-focus-gc-id]");
      if (focusGcBtn) {
        const gcId = parseInt(focusGcBtn.dataset.focusGcId, 10);
        const lat = parseCoord(focusGcBtn.dataset.lat, NaN);
        const lng = parseCoord(focusGcBtn.dataset.lng, NaN);
        if (!Number.isNaN(lat) && !Number.isNaN(lng)) {
          map.flyTo([lat, lng], 16, { duration: 0.7 });
          const marker = markerById.get(gcId);
          if (marker) {
            setTimeout(() => marker.openPopup(), 450);
          }
        }
        if (window.innerWidth < 1024) {
          alternarAbaMobile("mapa");
        }
      }
    });

    // Modal "Quero Conhecer um GC"
    const modalContainer = document.getElementById("modal-interesse");
    const modalContent = document.getElementById("modal-interesse-content");

    window.abrirModalInteresseUrl = function (url) {
      if (!modalContainer || !modalContent) return;
      modalContainer.classList.remove("hidden");
      modalContainer.classList.add("flex");
      if (window.htmx) {
        window.htmx.ajax("GET", url || "/quero-conhecer/", {
          target: "#modal-interesse-content",
          swap: "innerHTML",
        });
      }
    };

    window.fecharModalInteresse = function () {
      if (!modalContainer) return;
      modalContainer.classList.add("hidden");
      modalContainer.classList.remove("flex");
    };

    document.addEventListener("keydown", function (ev) {
      if (ev.key === "Escape") {
        window.fecharModalInteresse();
      }
    });

    // Botão GPS "Perto de Mim"
    const gpsBtn = document.getElementById("btn-gps-perto");
    if (gpsBtn) {
      gpsBtn.addEventListener("click", function () {
        if (!navigator.geolocation) {
          alert("Geolocalização não suportada neste navegador. Digite seu bairro ou CEP!");
          return;
        }
        const textoOriginal = gpsBtn.innerHTML;
        gpsBtn.disabled = true;
        gpsBtn.textContent = "Localizando...";

        navigator.geolocation.getCurrentPosition(
          function (pos) {
            const lat = pos.coords.latitude;
            const lng = pos.coords.longitude;
            if (userLocationLayer) {
              map.removeLayer(userLocationLayer);
            }
            userLocationLayer = L.circleMarker([lat, lng], {
              radius: 9,
              color: "#ffffff",
              weight: 3,
              fillColor: "#38bdf8",
              fillOpacity: 1,
            })
              .bindPopup('<div class="p-3 text-xs font-bold text-white">Você está aqui</div>')
              .addTo(map);
            map.flyTo([lat, lng], 14, { duration: 0.8 });

            const params = new URLSearchParams({
              lat: lat.toFixed(6),
              lng: lng.toFixed(6),
            });
            if (state.categoria !== "todos") {
              params.set("categoria", state.categoria);
            }
            if (window.htmx) {
              window.htmx.ajax("GET", `/buscar-proximos/?${params.toString()}`, {
                target: "#resultados-proximos-panel",
                swap: "innerHTML",
              });
            }
            gpsBtn.disabled = false;
            gpsBtn.innerHTML = textoOriginal;
          },
          function () {
            gpsBtn.disabled = false;
            gpsBtn.innerHTML = textoOriginal;
            alert("Não foi possível obter sua localização. Busque pelo nome do seu bairro ou CEP.");
          },
          { enableHighAccuracy: true, timeout: 8000 }
        );
      });
    }

    // Alternância Mapa / Lista no Mobile
    const sidebarEl = document.getElementById("gc-sidebar");
    const mapPanelEl = document.getElementById("gc-map-panel");
    const mobileTabMapa = document.getElementById("mobile-tab-mapa");
    const mobileTabLista = document.getElementById("mobile-tab-lista");

    function alternarAbaMobile(aba) {
      if (!sidebarEl || !mapPanelEl) return;
      if (aba === "mapa") {
        sidebarEl.classList.add("hidden");
        sidebarEl.classList.remove("flex");
        mapPanelEl.classList.remove("hidden");
        mapPanelEl.classList.add("flex");
        setTimeout(() => map.invalidateSize(), 150);
        if (mobileTabMapa && mobileTabLista) {
          mobileTabMapa.classList.add("bg-[#FF7A00]", "text-slate-950");
          mobileTabMapa.classList.remove("text-slate-300");
          mobileTabLista.classList.remove("bg-[#FF7A00]", "text-slate-950");
          mobileTabLista.classList.add("text-slate-300");
        }
      } else {
        sidebarEl.classList.remove("hidden");
        sidebarEl.classList.add("flex");
        mapPanelEl.classList.add("hidden");
        mapPanelEl.classList.remove("flex");
        if (mobileTabMapa && mobileTabLista) {
          mobileTabLista.classList.add("bg-[#FF7A00]", "text-slate-950");
          mobileTabLista.classList.remove("text-slate-300");
          mobileTabMapa.classList.remove("bg-[#FF7A00]", "text-slate-950");
          mobileTabMapa.classList.add("text-slate-300");
        }
      }
    }

    if (mobileTabMapa) {
      mobileTabMapa.addEventListener("click", () => alternarAbaMobile("mapa"));
    }
    if (mobileTabLista) {
      mobileTabLista.addEventListener("click", () => alternarAbaMobile("lista"));
    }

    // Modo Totem (Fullscreen + Reset por inatividade de 90s)
    const totemBtn = document.getElementById("btn-toggle-totem");
    let idleTimer = null;

    function agendarResetTotem() {
      if (idleTimer) clearTimeout(idleTimer);
      if (!state.totem) return;
      idleTimer = setTimeout(() => {
        window.fecharModalInteresse();
        resetarTudo();
      }, 90000);
    }

    if (totemBtn) {
      totemBtn.addEventListener("click", function () {
        state.totem = !state.totem;
        document.body.classList.toggle("totem-active", state.totem);
        const adminLinks = document.querySelectorAll(".non-totem-only");
        adminLinks.forEach((el) => el.classList.toggle("hidden", state.totem));
        if (state.totem) {
          if (document.documentElement.requestFullscreen) {
            document.documentElement.requestFullscreen().catch(() => {});
          }
          agendarResetTotem();
        } else if (document.fullscreenElement && document.exitFullscreen) {
          document.exitFullscreen().catch(() => {});
        }
        setTimeout(() => map.invalidateSize(), 250);
      });
    }

    ["pointerdown", "keydown", "touchstart"].forEach((evt) => {
      document.addEventListener(evt, agendarResetTotem, { passive: true });
    });

    // Sincroniza busca por CEP/bairro com centralização do mapa
    document.body.addEventListener("htmx:afterSwap", function (ev) {
      if (ev.detail && ev.detail.target && ev.detail.target.id === "resultados-proximos-panel") {
        const originMeta = ev.detail.target.querySelector("[data-origin-lat]");
        if (originMeta) {
          const oLat = parseCoord(originMeta.dataset.originLat, NaN);
          const oLng = parseCoord(originMeta.dataset.originLng, NaN);
          if (!Number.isNaN(oLat) && !Number.isNaN(oLng)) {
            map.flyTo([oLat, oLng], 14, { duration: 0.75 });
          }
        }
      }
    });

    // Renderização inicial
    selecionarCategoria(state.categoria, false);
    if (bairrosTicker.length === 0) {
      renderizarMarcadores(false);
    }
    setTimeout(() => map.invalidateSize(), 200);
    if (state.totem) {
      agendarResetTotem();
    }
  });
})();
