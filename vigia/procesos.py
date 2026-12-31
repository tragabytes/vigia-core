"""
Procesos del panel (spec 005): junta los avisos de una misma convocatoria y dice
en qué estado está. Alimenta `procesos.json` (lo vivo) y `cerrados.json`.

Reglas aprendidas con los datos de producción del 22/12/2026
(`specs/005-panel-movil/plan.md` §2):
- ante la duda no se junta: es peor mezclar dos procesos que ver uno repetido;
- tener un plazo vivo no es poder pedirla: puede ser para quien ya aprobó;
- cada proceso viaja con lo que se dice de él hasta cada día (`vigia/porque.py`),
  no con lo de hoy: un panel abierto el domingo no enseña los días del viernes.
"""
from __future__ import annotations

import logging
import re
from collections import Counter
from datetime import date, datetime, timedelta
from typing import Optional
from urllib.parse import urlsplit

from vigia import motivos, porque, sueldo
from vigia.bases import NO_DICE
from vigia.config import normalize
from vigia.profile import get_active_profile
from vigia.storage import Item, Storage

logger = logging.getLogger(__name__)

DIAS_POR_FASE = {        # cuánto se sigue un proceso desde su último movimiento
    "convocatoria": 365, "admitidos_provisional": 365, "admitidos_definitivo": 365,
    "examen": 365, "calificacion": 365, "propuesta_nombramiento": 45, "otro": 120,
}
DIAS_OEP = 730           # plaza aprobada sin convocar
DIAS_ESPERA = 120        # bases publicadas con el plazo sin abrir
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
OFERTAS = ("ele", "privada", "temporal")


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


def _con_el_plazo_de_las_bases(pide: Optional[str], calculada: bool, comprobada: bool,
                               cierre: str) -> tuple:
    """`(plazo, si está contado, qué decir si no coinciden)`. Con dos plazos distintos,
    el que antes acaba. Pero una fecha escrita vale más que contar los días: un festivo
    de allí los alarga, y los profesores visitantes habrían vuelto del 28 al 24."""
    if not pide or (calculada and not comprobada):  # contó la IA
        return cierre, True, None
    dias = abs((date.fromisoformat(pide) - date.fromisoformat(cierre)).days)
    if not dias or (not calculada and dias <= porque.DIAS_FESTIVOS):
        return pide, calculada, None
    aviso = (f"El anuncio pone hasta el {porque.dia_y_mes(pide)} y las bases, hasta el "
             f"{porque.dia_y_mes(cierre)}: cuenta con la fecha más temprana.")
    return (pide, calculada, aviso) if pide < cierre else (cierre, True, aviso)


# Lo que piden sin poder decirlo en corto. «puesto» va detrás de «solo si ya eres».
_SIN_NOMBRE = {"carne": "el carné que piden", "idioma": "el idioma que piden",
               "experiencia": "la experiencia que piden", "titulo": "otra titulación que piden",
               "puesto": "personal de la Administración"}


def _se_da_por_hecho(x: dict) -> bool:
    dato = f"{x['c']}: {normalize(x.get('t') or ' '.join(x['f']))}"
    return any(re.search(p, dato) for p in get_active_profile().se_da_por_hecho)


def _condiciones(exige: list) -> tuple:
    """`(solo si ya eres…, (si tienes…,))` para la primera línea. Lo que piden solo en
    algunas plazas no se nombra: quien quiera otra no lo necesita."""
    todas = [x for x in exige if "s" not in x]
    ya_eres = next((x.get("t", _SIN_NOMBRE["puesto"]) for x in todas if x["c"] == "puesto"), "")
    piden = [x for x in todas if x["c"] != "puesto" and not _se_da_por_hecho(x)]
    tienes = [x.get("t") or _SIN_NOMBRE[x["c"]] for x in piden if "t" in x or x["c"] != "otro"]
    if len(todas) < len(exige):
        tienes.append("lo que pide cada plaza")
    elif len(tienes) < len(piden):
        tienes.append("lo demás que piden" if tienes else "lo que piden")
    return ya_eres, tuple(dict.fromkeys(tienes))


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
    publico = tipo_ia not in OFERTAS
    cerrada = next((porque.marcas_de(i) for i in reversed(grupo) if porque.marcas_de(i)),
                   {}).get("cerrada", False)
    # Solo las ofertas de empresas y colegios. Un proceso público sigue vivo con
    # el plazo cerrado, y la IA llama «caducado» a eso (Canal, Cádiz, Ceuta…).
    if ficha.get("caducado") and not publico and not cerrada:
        return None
    fase = next((i.fase for i in reversed(grupo) if i.fase), "otro")
    movido = max(p["f"] for p in pasos)

    # Plazos. `pide` = para apuntarse; `tramite` = para quien ya está dentro. El que
    # el programa ha visto en el anuncio vale aunque ya vayan por otra fase.
    para_pedir = [i for i in grupo if not publico or i.fase == "convocatoria"
                  or porque.marcas_de(i).get("pide")]
    # Las páginas vigiladas repiten el plazo de apuntarse años después: un plazo que
    # ya había pasado al verlo no es un trámite, y tapaba el bueno (15/10/2026).
    otros = [i for i in grupo if i not in para_pedir
             and (_iso(i.deadline_inscripcion) or "9999") >= _visto(i).date().isoformat()]
    pide, tramite = _mejor_plazo(para_pedir), _mejor_plazo(otros)
    f_pide = _iso(pide.deadline_inscripcion) if pide else None
    f_tramite = _iso(tramite.deadline_inscripcion) if tramite else None
    c_pide, c_tramite = (bool(x and x.deadline_estimated) for x in (pide, tramite))
    # Vuelven a convocar con el mismo nombre y sin fecha: la vieja no dice nada.
    if f_pide and any(
            i.fase == "convocatoria" and not i.deadline_inscripcion
            and "[snapshot" not in i.titulo and _visto(i).date().isoformat() > f_pide
            for i in grupo):
        f_pide = None
    # Si el último trámite es de hace mucho, no dice nada.
    if f_tramite and f_tramite < movido:
        f_tramite = None
    vistas = {porque.marcas_de(pide).get("pide")} if pide else set()  # por el programa
    leido, ojo = next((i.extra["bases"] for i in grupo if "bases" in (i.extra or {})), {}), None
    datos = leido.get("datos") or {}
    if leido.get("cierre") and fase in ("convocatoria", "otro"):
        f_pide, c_pide, ojo = _con_el_plazo_de_las_bases(
            f_pide, c_pide, f_pide in vistas, leido["cierre"])
        vistas.add(leido["cierre"])
    ya_eres, exige = _condiciones(datos.get("exige", ()))
    # La IA ve también el plazo calculado y a veces lo copia: esa no es escrita.
    calculadas = {_iso(i.deadline_inscripcion) for i in grupo if i.deadline_estimated}
    escrita = _iso(ficha.get("fecha_limite"))
    if escrita in calculadas:
        escrita = None
    if f_tramite and c_tramite:
        escrita = _hasta_escrito(pasos) or escrita
    if escrita and escrita >= movido and (f_pide or "") < movido and (
            not f_tramite or c_tramite):
        if publico:
            f_tramite, c_tramite = escrita, False
        else:  # en una oferta no hay nadie «dentro»
            f_pide, c_pide = escrita, False

    oep = _mas_comun([i.categoria for i in grupo]) == "oep"
    espera = next((porque.marcas_de(i)["espera"] for i in reversed(grupo)
                   if porque.marcas_de(i).get("espera")), None)
    if oep or f_pide or fase not in ("convocatoria", "otro"):
        espera = "oep" if oep and not f_pide else None
    # Cada aviso por separado, para que `$` sea el final de la dirección.
    sin_cierre = any(re.search(p, normalize(f"{i.titulo} {i.url}").strip())
                     for p in conf.get("sin_cierre", ()) for i in grupo)
    if oep:
        vive = _mas(movido, DIAS_OEP)
    elif espera:
        vive = _mas(movido, DIAS_ESPERA)
    elif publico:
        vive = _mas(movido, DIAS_POR_FASE.get(fase, 120))
    else:
        vive = f_pide or movido
    vive = max(filter(None, (vive, f_tramite)))
    # Los cambios que no cuentan nada no cuentan tampoco como «lo último».
    ultimo_dicho = next((i for i in reversed(grupo) if i.change_substantive is not False), ultimo)
    nuevos = [i for i in grupo if _cuenta(i, grupo)]
    visto, interna = max(map(_visto, nuevos)), any(porque.es_interna(i) for i in grupo)
    try:
        dice = porque.calendario(porque.Hechos(
            movido=movido, vive=vive, visto=visto.date().isoformat(), publico=publico,
            fase=next((i.fase for i in reversed(grupo) if i.fase not in (None, "otro")),
                      next((i.fase for i in grupo if i.fase), None)),
            pide=f_pide, calculada=c_pide,
            comprobada=bool(f_pide and f_pide in vistas),
            tramite=f_tramite, tramite_calculado=c_tramite,
            leido=any(porque.leido(i) for i in grupo),
            sin_leer=not (ultimo_dicho.enriched_version or ultimo_dicho.fase
                          or porque.marcas_de(ultimo_dicho).get("pide")),
            la_ia_dice_no=ficha.get("se_puede_pedir") is False or bool(ficha.get("caducado")),
            interna=interna,
            ya_eres=ya_eres, exige=exige,
            cerrada=cerrada, siempre=sin_cierre, espera=espera,
        ))
    except Exception as exc:  # no saberlo no puede ser quitarla del panel
        logger.error("panel: sin veredicto para %s: %s", ultimo.url, exc)
        dice = porque.FALLO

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
    bases = _http(leido.get("url")) or next(
        (_http(i.url_bases) for i in reversed(grupo) if _http(i.url_bases)), None)
    sin_leer = {"t": leido.get("motivo"), "u": _http(leido.get("url"))}
    por_que_no = sin_leer["t"]
    # La IA vio una dirección, y no es la del anuncio que ya se ha leído.
    if sin_leer["t"] == NO_DICE and bases and bases not in {i.url for i in grupo}:
        sin_leer, por_que_no = {"t": "puede que estén aquí", "u": bases}, ""
    inscripcion = next(
        (_http(i.url_inscripcion) for i in reversed(grupo) if _http(i.url_inscripcion)), None)
    # En una oferta no hay bases: si es la misma dirección, es la de apuntarse.
    repetida = inscripcion == url or (publico and inscripcion == bases)
    requisitos = next((i.requisitos_clave for i in reversed(grupo) if i.requisitos_clave), [])
    # Qué hacer, con para quién es, en los días en que se puede hacer.
    fechas = {t["f"] for t in dice if "f" in t}
    accion = next((i.next_action for i in reversed(grupo) if i.next_action
                   and porque.cuadra(i.next_action, fechas, movido)), None)
    if leido:
        accion = porque.sin_las_bases(accion)
    for t in dice:
        manda = porque.donde_se_pide(datos, t["k"]) or accion
        if manda and "a" in t and ("f" in t or t["e"] == "sinfecha"):
            t["m"] = porque.para_quien(t["a"], manda)
    explica = None
    try:
        # Todo lo que se avisó, también el cambio que no se supo explicar.
        avisados = [i for i in grupo if i is grupo[0] or i.change_substantive is not False]
        explica = motivos.explica(grupo, avisados, tipo_ia, {f_pide, f_tramite}, datos)
        solo = ("quien ya trabaja allí" if interna else f"quien ya es {ya_eres}" if ya_eres else "")
        if dice is not porque.FALLO:
            for t in dice:
                t["n"] = motivos.ahora(t, publico, datos, por_que_no or "", solo)
    except Exception as exc:  # tampoco: se queda sin explicación, no sin convocatoria
        logger.error("panel: sin el porqué de %s: %s", ultimo.url, exc)
    cobra = None
    try:
        if grupo[0].extra.get("sueldo") and perfil.sueldos is not None:
            cobra = sueldo.cobra(grupo[0].extra["sueldo"], perfil.sueldos)
    except Exception as exc:  # ni sin convocatoria: solo sin ese dato
        logger.error("panel: sin el sueldo de %s: %s", ultimo.url, exc)
    p = {
        "id": grupo[0].id_hash[:10],
        "ids": sorted({i.id_hash[:10] for i in grupo}),
        "titulo": titulo,
        "corto": corto,
        "quien": ficha.get("quien") or organismo,
        "lugar": ficha.get("lugar"),
        "tipo": conf.get("tipos", {}).get(tipo_ia, conf.get("tipo_defecto", "")),
        "encaje": ficha.get("encaje") or [],
        "dice": dice,
        "porque": explica,
        "pide": f_pide,
        "tramite": f_tramite,
        "calculado": c_pide if f_pide else bool(f_tramite and c_tramite),
        "sin_cierre": sin_cierre,
        "movido": movido,
        "visto": visto.isoformat(timespec="seconds") + "Z",
        "plazas": _mas_comun([i.plazas for i in grupo]),
        "tasa": datos["tasa"]["e"] if "tasa" in datos else next(
            (i.tasas_eur for i in reversed(grupo) if i.tasas_eur is not None), None),
        "cobra": cobra,
        "requisitos": [r for r in requisitos if r][:5],
        "leido": datos,
        "sin_leer": sin_leer["t"] and {k: v for k, v in sin_leer.items() if v},
        "generales": leido.get("generales"),
        "ojo": ojo,
        "resumen": ficha["detalle"] if "detalle" in ficha else (ultimo.summary or None),
        "sigue": SIGUIENTE.get(fase) if tipo_ia == "oposicion" and not oep else None,
        "url": _http(url),
        "bases": bases if bases != url else None,
        "inscripcion": None if repetida else inscripcion,
        "pasos": [{k: v for k, v in x.items() if v} for x in reversed(pasos)],
    }
    return {k: v for k, v in p.items() if v not in (None, [], {}, "", False)}


def anuncio_de(grupo: list) -> Optional[Item]:
    """El último del BOE o del BOCM que habla de apuntarse: el que trae o cita las bases."""
    return next((i for i in reversed(grupo) if i.source in ("boe", "bocm")
                 and (i.fase in (None, "convocatoria") or porque.marcas_de(i).get("pide"))), None)


def del_colegio(grupo: list) -> Optional[Item]:
    """Si no sale en un boletín, la última noticia del Colegio de Enfermería que la convoca:
    también puede enlazar unas bases."""
    return None if anuncio_de(grupo) else next(
        (i for i in _convocan(grupo) if i.source == "codem"), None)


def la_que_convoca(grupo: list) -> Optional[Item]:
    """De qué aviso se leen el sueldo y el tipo de plaza."""
    return anuncio_de(grupo) or del_colegio(grupo) or next(_convocan(grupo), None)


def _convocan(grupo: list):
    """Del más nuevo al más antiguo. Un cambio en una página no es otra convocatoria."""
    return (i for i in reversed(grupo)
            if "[snapshot" not in i.titulo and i.fase in (None, "convocatoria"))


def _cuenta(item: Item, grupo: list) -> bool:
    """¿Es una novedad de verdad, o solo otra copia de la misma página?"""
    return item is grupo[0] or "[snapshot" not in item.titulo or bool(item.change_summary)


def estado(p: dict, hoy: date) -> str:
    return porque.tramo(p["dice"], hoy)["e"]


# ---------------------------------------------------------------------------
# Salida
# ---------------------------------------------------------------------------

def cargar(storage: Storage) -> list:
    """Grupos de avisos relevantes, del más antiguo al más nuevo, cada uno con lo que
    el programa ha comprobado en su texto y lo que se ha leído en sus bases."""
    items = [i for i in storage.iter_full_items() if i.is_relevant is not False]
    vistos, citas = storage.get_porques(), storage.get_citas()
    for i in items:
        # De las páginas vigiladas se guarda el texto: se puede mirar ahora.
        i.extra["porque"] = vistos.get(i.id_hash) or porque.marcas(i, i.raw_text or "")
        i.extra["citas"] = citas.get(i.id_hash)
    grupos, bases, sueldos = juntar(items), storage.get_bases(), storage.get_sueldos()
    for grupo in grupos:
        anuncio, leido = anuncio_de(grupo) or del_colegio(grupo), bases.get(grupo[0].id_hash)
        # Lo de otro anuncio no vale para este: sería otro plazo y quizá otra plaza. Y una
        # oferta del Colegio puede no tener bases: entonces no se dice nada de ellas.
        if anuncio and leido and leido["de"] == anuncio.id_hash and leido.keys() & {"datos", "motivo"}:
            anuncio.extra["bases"] = leido
        convoca, cobra = la_que_convoca(grupo), sueldos.get(grupo[0].id_hash)
        if convoca and cobra and cobra["de"] == convoca.id_hash and "sueldo" in cobra:
            grupo[0].extra["sueldo"] = cobra
    return grupos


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
            p["dice"] = [t for t in p["dice"] if t.get("h", "9999") >= hoy.isoformat()]
    for lista in (vivos, cerrados):
        lista.sort(key=lambda p: p["visto"], reverse=True)
    return vivos, cerrados


def configuracion(storage: Storage, ahora: datetime) -> dict:
    """`panel.json`: lo propio de cada bot y si se ha podido leer todo."""
    perfil, conf = get_active_profile(), _panel()
    nombres = perfil.nombres_fuente
    # `faltan`: los días del BOE o del BOCM que no se han podido leer.
    rachas = {**storage.get_rachas("lectura"), **storage.boletines_sin_leer(ahora.date())}
    fallan = [
        {"nombre": nombres.get(n, n.replace("_", " ").title()), "dias": r["dias"],
         "desde": r["desde"], **({"faltan": r["faltan"]} if "faltan" in r else {})}
        for n, r in rachas.items() if n in perfil.sources_enabled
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
