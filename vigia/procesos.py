"""
Procesos del panel (spec 005): junta los avisos de una misma convocatoria y dice
en qué estado está. Alimenta `procesos.json` (lo vivo) y `cerrados.json`.

Reglas aprendidas con los datos de producción del 22/12/2026
(`specs/005-panel-movil/plan.md` §2):
- ante la duda no se junta: es peor mezclar dos procesos que ver uno repetido;
- tener un plazo vivo no es poder pedirla: puede ser para quien ya aprobó;
- aquí van fechas, no estados: el estado lo calcula el teléfono con el día de
  hoy, para que un panel abierto el domingo no enseñe los días del viernes.
"""
from __future__ import annotations

import logging
import re
from collections import Counter
from datetime import date, datetime, timedelta
from typing import Optional
from urllib.parse import urlsplit

from vigia.config import normalize
from vigia.profile import get_active_profile
from vigia.storage import Item, Storage

logger = logging.getLogger(__name__)

DIAS_SIN_FECHA = 45      # oferta sin fecha de cierre: cuánto se da por viva
DIAS_POR_FASE = {        # cuánto se sigue un proceso desde su último movimiento
    "convocatoria": 365, "admitidos_provisional": 365, "admitidos_definitivo": 365,
    "examen": 365, "calificacion": 365, "propuesta_nombramiento": 45, "otro": 120,
}
DIAS_OEP = 730           # plaza aprobada sin convocar
MAX_PASOS = 12

# Lo que suele venir después. Solo en oposiciones: un concurso de méritos o una
# oferta no siguen este orden.
SIGUIENTE = {
    "convocatoria": "Lista provisional de admitidos",
    "admitidos_provisional": "Lista definitiva de admitidos",
    "admitidos_definitivo": "Examen",
    "examen": "Notas",
    "calificacion": "Propuesta de nombramiento",
}

_SNAPSHOT_RE = re.compile(r"\s*\[snapshot [0-9a-f]+\]")
# `<listado>#<sha1[:12]>`: cada ancla es un anuncio distinto (ver detail_watcher).
_ANCLA_SINTETICA_RE = re.compile(r"#[0-9a-f]{12}$")
# Una página que vuelve a una versión anterior y se corrige sola no es noticia.
_MARCHA_ATRAS_RE = re.compile(
    r"retrocede|desaparecen?\b|se eliminan?\b|vuelve a (?:mostrar|una version)")
# «Ayuntamiento de Getafe» → «Getafe»: en una etiqueta, lo que distingue.
_GENERICO_RE = re.compile(
    r"^(?:(?:Excmo\. )?Ayuntamiento|Universidad|Comunidad(?: Autónoma)?|Ciudad Autónoma|"
    r"Conseller?[ií]a|Ministerio|Departamento|Dirección General|Secretaría de Estado|"
    r"Department)(?: de la| de los| del| de| of)? ")
_OFERTAS = ("ele", "privada", "temporal")


def _plano(texto: Optional[str]) -> str:
    return " ".join(normalize(texto or "").split())


def sin_snapshot(titulo: str) -> str:
    return _SNAPSHOT_RE.sub("", titulo).strip()


def _pagina(url: str) -> str:
    return url if _ANCLA_SINTETICA_RE.search(url) else url.split("#")[0]


def _http(url: Optional[str]) -> Optional[str]:
    try:
        return url if url and urlsplit(url).scheme in ("http", "https") else None
    except ValueError:
        return None


def _visto(item: Item) -> datetime:
    """Cuándo se vio por primera vez, en UTC y sin zona, como se guarda."""
    return item.first_seen_at.replace(tzinfo=None)


def _iso(valor: Optional[str]) -> Optional[str]:
    try:
        return date.fromisoformat((valor or "")[:10]).isoformat()
    except ValueError:
        return None


def _panel() -> dict:
    return get_active_profile().panel


# ---------------------------------------------------------------------------
# Juntar
# ---------------------------------------------------------------------------

def _claves(item: Item, reglas: list) -> list:
    """Dos avisos que comparten una clave son del mismo proceso."""
    conf = _panel()
    titulo = _plano(sin_snapshot(item.titulo))
    organismo = _plano(item.centro or item.organismo)
    texto = normalize(f"{item.titulo} {item.url}")
    pagina = _pagina(item.url)
    claves = [("titulo", pagina, titulo)]
    for nombre, patron in reglas:
        if patron.search(texto):
            claves.append(("regla", nombre))
            break
    portal = item.source in conf.get("portales", ())
    if portal or item.source in conf.get("juntar_pagina", ()):
        claves.append(("pagina", pagina))
    if portal and organismo:
        # TodoELE y TES publican la misma oferta con el mismo título.
        claves.append(("oferta", organismo[:28], titulo))
    elif organismo and len(titulo) > 30:
        # El mismo anuncio en dos direcciones de una misma fuente.
        claves.append(("fuente", item.source, organismo, titulo))
    return claves


def juntar(items: list) -> list:
    """Grupos de avisos, cada uno del más antiguo al más nuevo."""
    reglas = [(n, re.compile(p)) for n, p in get_active_profile().mismo_proceso]
    padre = list(range(len(items)))

    def raiz(i: int) -> int:
        while padre[i] != i:
            padre[i] = padre[padre[i]]
            i = padre[i]
        return i

    vistas: dict = {}
    for i, item in enumerate(items):
        for clave in _claves(item, reglas):
            if clave in vistas:
                a, b = sorted((raiz(vistas[clave]), raiz(i)))
                padre[b] = a
            else:
                vistas[clave] = i
    grupos: dict = {}
    for i, item in enumerate(items):
        grupos.setdefault(raiz(i), []).append(item)
    return list(grupos.values())


# ---------------------------------------------------------------------------
# Un proceso
# ---------------------------------------------------------------------------

def _pasos(grupo: list) -> list:
    """Lo que ha pasado de verdad, del más antiguo al más nuevo."""
    from vigia.mensaje_claro import titulo_corto

    pasos, paginas, textos = [], set(), {}
    for item in grupo:
        pagina, visto = _pagina(item.url), _visto(item).date().isoformat()
        cambio = "[snapshot" in item.titulo and pagina in paginas
        nueva = pagina not in paginas
        paginas.add(pagina)
        if cambio and not item.change_summary:
            continue
        if item.change_substantive is False and not nueva:
            continue
        texto = item.change_summary or titulo_corto(item.titulo)
        plano = _plano(texto)
        if cambio and _MARCHA_ATRAS_RE.search(plano):
            continue
        dia = visto if cambio else min(item.fecha.isoformat(), visto)
        previo = textos.get(plano)
        if previo and abs((date.fromisoformat(dia) - date.fromisoformat(previo)).days) <= 45:
            continue
        textos[plano] = dia
        pasos.append({"f": dia, "t": texto, "u": _http(item.url)})
    pasos.sort(key=lambda p: p["f"])
    return pasos[-MAX_PASOS:]


def _mas_comun(valores: list):
    valores = [v for v in valores if v]
    return Counter(valores).most_common(1)[0][0] if valores else None


def _mejor_plazo(items: list) -> Optional[Item]:
    """El más reciente, y la fecha escrita antes que la calculada."""
    con = [i for i in items if _iso(i.deadline_inscripcion)]
    escritas = [i for i in con if not i.deadline_estimated]
    if not con:
        return None
    ultima, escrita = con[-1], escritas[-1] if escritas else None
    if escrita and escrita.deadline_inscripcion >= ultima.first_seen_at.date().isoformat():
        return escrita
    return ultima


_MESES = ("enero febrero marzo abril mayo junio julio agosto septiembre octubre "
          "noviembre diciembre").split()
_HASTA_RE = re.compile(rf"\b(?:al|hasta el) (\d{{1,2}}) de ({'|'.join(_MESES)}) de (\d{{4}})\b")


def _hasta_escrito(pasos: list) -> Optional[str]:
    """El final de plazo que cuenta el último paso que escriba uno («del 14 al 28
    de diciembre de 2026»). Sin año no vale."""
    for paso in sorted(pasos, key=lambda p: p["f"], reverse=True):
        fechas = []
        for d, mes, a in _HASTA_RE.findall((paso["t"] or "").lower()):
            try:
                fechas.append(date(int(a), _MESES.index(mes) + 1, int(d)).isoformat())
            except ValueError:  # 31 de febrero
                continue
        if fechas:
            return max(fechas)
    return None


def _mas(dia: str, dias: int) -> str:
    return (date.fromisoformat(dia) + timedelta(days=dias)).isoformat()


def montar(grupo: list, ficha: Optional[dict] = None) -> Optional[dict]:
    """El proceso tal como lo lee el panel. None = no se enseña."""
    from vigia.mensaje_claro import titulo_corto

    perfil, conf, ficha = get_active_profile(), _panel(), ficha or {}
    if any(i.process_type in perfil.excluded_process_types for i in grupo):
        return None
    pasos = _pasos(grupo)
    if not pasos:
        return None
    ultimo = grupo[-1]
    tipo_ia = _mas_comun([i.process_type for i in grupo]) or "otro"
    publico = tipo_ia not in _OFERTAS
    # Solo las ofertas de empresas y colegios. Un proceso público sigue vivo con
    # el plazo cerrado, y la IA llama «caducado» a eso (Canal, Cádiz, Ceuta…).
    if ficha.get("caducado") and not publico:
        return None
    fase = next((i.fase for i in reversed(grupo) if i.fase), "otro")
    movido = max(p["f"] for p in pasos)

    # Plazos. `pide` = para apuntarse; `tramite` = para quien ya está dentro.
    para_pedir = [i for i in grupo if not publico or i.fase == "convocatoria"]
    otros = [i for i in grupo if i not in para_pedir]
    if ficha.get("se_puede_pedir") is False:
        para_pedir, otros = [], grupo
    pide, tramite = _mejor_plazo(para_pedir), _mejor_plazo(otros)
    f_pide = _iso(pide.deadline_inscripcion) if pide else None
    f_tramite = _iso(tramite.deadline_inscripcion) if tramite else None
    calculado = bool((pide or tramite) and (pide or tramite).deadline_estimated)
    # Si el último trámite es de hace mucho, no dice nada.
    if f_tramite and f_tramite < movido:
        f_tramite = None
    # La IA ve también el plazo calculado y a veces lo copia: esa no es escrita.
    calculadas = {_iso(i.deadline_inscripcion) for i in grupo if i.deadline_estimated}
    escrita = _iso(ficha.get("fecha_limite"))
    if escrita in calculadas:
        escrita = None
    if f_tramite and calculado:
        escrita = _hasta_escrito(pasos) or escrita
    if escrita and not f_pide and escrita >= movido and (not f_tramite or calculado):
        f_tramite, calculado = escrita, False

    oep = _mas_comun([i.categoria for i in grupo]) == "oep"
    # Cada aviso por separado, para que `$` sea el final de la dirección.
    sin_cierre = any(re.search(p, normalize(f"{i.titulo} {i.url}").strip())
                     for p in conf.get("sin_cierre", ()) for i in grupo)
    sin_fecha_hasta = None
    if sin_cierre:
        sin_fecha_hasta = "9999-12-31"
    elif not f_pide and not f_tramite and not oep and fase == "convocatoria" and (
            ficha.get("se_puede_pedir") is not False):
        sin_fecha_hasta = _mas(movido, DIAS_SIN_FECHA)
    if oep:
        vive = _mas(movido, DIAS_OEP)
    elif publico:
        vive = _mas(movido, DIAS_POR_FASE.get(fase, 120))
    else:
        vive = f_pide or movido
    vive = max(filter(None, (vive, f_tramite)))

    nombre = next((n for n, p in perfil.mismo_proceso
                   if any(re.search(p, normalize(f"{i.titulo} {i.url}")) for i in grupo)), None)
    organismo = _mas_comun([i.centro for i in grupo] if not publico else []) or (
        _mas_comun([i.organismo for i in grupo]) or "")
    organismo = re.split(r"\s+[–—-]\s+|\s*[(;]", organismo)[0].strip()
    titulo = ficha.get("titulo") or nombre or titulo_corto(ultimo.titulo)
    corto = ficha.get("corto") or _GENERICO_RE.sub("", organismo) or titulo
    if len(corto) > 16:
        corto = corto[:15].rsplit(" ", 1)[0].rstrip(" ,.") + "…"

    textos_ia = ficha.get("pasos") or []
    if len(textos_ia) == len(pasos):
        pasos = [dict(p, t=t) for p, t in zip(pasos, textos_ia) if t]
    paginas = Counter(_pagina(i.url) for i in grupo)
    tope = max(paginas.values())
    url = next(i.url for i in reversed(grupo) if paginas[_pagina(i.url)] == tope)
    abierto = next((i for i in reversed(grupo) if i.next_action), None)
    bases = next((_http(i.url_bases) for i in reversed(grupo) if _http(i.url_bases)), None)
    inscripcion = next(
        (_http(i.url_inscripcion) for i in reversed(grupo) if _http(i.url_inscripcion)), None)
    requisitos = next((i.requisitos_clave for i in reversed(grupo) if i.requisitos_clave), [])
    visto = max(_visto(i) for i in grupo if _cuenta(i, grupo))
    p = {
        "id": grupo[0].id_hash[:10],
        "ids": sorted({i.id_hash[:10] for i in grupo}),
        "titulo": titulo,
        "corto": corto,
        "quien": ficha.get("quien") or organismo,
        "lugar": ficha.get("lugar"),
        "tipo": conf.get("tipos", {}).get(tipo_ia, conf.get("tipo_defecto", "")),
        "encaje": ficha.get("encaje") or [],
        "publico": publico,
        "pide": f_pide,
        "tramite": f_tramite,
        "calculado": calculado and bool(f_pide or f_tramite),
        "sin_fecha_hasta": sin_fecha_hasta,
        "sin_cierre": sin_cierre,
        "oep": oep,
        "vive": vive,
        "movido": movido,
        "visto": visto.isoformat(timespec="seconds") + "Z",
        "plazas": _mas_comun([i.plazas for i in grupo]),
        "tasa": next((i.tasas_eur for i in reversed(grupo) if i.tasas_eur is not None), None),
        "requisitos": [r for r in requisitos if r][:5],
        "resumen": ficha["detalle"] if "detalle" in ficha else (ultimo.summary or None),
        "accion": abierto.next_action if abierto and (f_pide or sin_fecha_hasta) else None,
        "sigue": SIGUIENTE.get(fase) if tipo_ia == "oposicion" and not oep else None,
        "url": _http(url),
        "bases": bases if bases != url else None,
        "inscripcion": inscripcion if inscripcion not in (url, bases) else None,
        "pasos": [{k: v for k, v in x.items() if v} for x in reversed(pasos)],
    }
    return {k: v for k, v in p.items() if v not in (None, [], "", False)}


def _cuenta(item: Item, grupo: list) -> bool:
    """¿Es una novedad de verdad, o solo otra copia de la misma página?"""
    return item is grupo[0] or "[snapshot" not in item.titulo or bool(item.change_summary)


def estado(p: dict, hoy: date) -> str:
    """Lo mismo que `estado()` en `panel/panel.js`: si cambia uno, cambia el otro."""
    dia = hoy.isoformat()
    if p.get("pide", "") >= dia:
        return "abierta"
    if p.get("sin_fecha_hasta", "") >= dia:
        return "sinfecha"
    if p.get("oep") and p["vive"] >= dia:
        return "venir"
    return "marcha" if p["vive"] >= dia and (p.get("publico") or p.get("tramite")) else "cerrada"


# ---------------------------------------------------------------------------
# Salida
# ---------------------------------------------------------------------------

def cargar(storage: Storage) -> list:
    """Grupos de avisos relevantes, del más antiguo al más nuevo."""
    return juntar([i for i in storage.iter_full_items() if i.is_relevant is not False])


def procesos(storage: Storage, hoy: date) -> tuple:
    """(vivos, cerrados), con lo último que se movió primero."""
    fichas = storage.get_fichas()
    vivos, cerrados = [], []
    for grupo in cargar(storage):
        try:
            p = montar(grupo, (fichas.get(grupo[0].id_hash) or {}).get("datos"))
        except Exception as exc:  # un dato raro no deja sin panel a los demás
            logger.error("panel: no se pudo montar %s: %s", grupo[-1].url, exc)
            continue
        if p:
            (cerrados if estado(p, hoy) == "cerrada" else vivos).append(p)
    for lista in (vivos, cerrados):
        lista.sort(key=lambda p: p["visto"], reverse=True)
    return vivos, cerrados


def configuracion(storage: Storage, ahora: datetime) -> dict:
    """`panel.json`: lo propio de cada bot y si se ha podido leer todo."""
    perfil, conf = get_active_profile(), _panel()
    nombres = perfil.nombres_fuente
    fallan = [
        {"nombre": nombres.get(n, n.replace("_", " ").title()), "dias": r["dias"],
         "desde": r["desde"]}
        for n, r in storage.get_rachas("lectura").items() if n in perfil.sources_enabled
    ]
    fallan.sort(key=lambda f: -f["dias"])
    nombre = conf.get("nombre", perfil.display_name)
    return {
        "nombre": nombre,
        "errata": conf.get("errata", nombre),
        "queda": conf.get("queda", nombre),
        "pregunta": conf.get("pregunta"),
        "opciones": [{"k": k, "t": t} for k, t in conf.get("opciones", ())],
        "leido": storage.ultima_lectura(),
        "fuentes": len(perfil.sources_enabled),
        "fallan": fallan,
        "hecho": ahora.isoformat(timespec="seconds"),
    }
