"""
Formato de aviso más claro (`Profile.mensaje_claro`, spec 004, a prueba).

Lo que arregla del formato de siempre, visto en los mensajes de oct-dic 2026:
- el mismo hecho llegaba hasta tres veces (boletín, ficha y sede): los avisos de
  un mismo proceso (`Profile.mismo_proceso`) salen juntos en uno;
- nombres internos («CM_FICHA_ENFERMERIA», «[snapshot a0f2f73a2d]»);
- títulos oficiales de 500 caracteres;
- cierres ya pasados («cerrado hace 491 días») junto a un plazo abierto;
- lo urgente iba donde cayera: ahora, primero lo que antes cierra.

Desde la spec 006 la primera línea dice si puede apuntarse, con las mismas palabras
que el panel (`vigia/porque.py`). Si de un aviso no hay veredicto, sale como antes.
Y cada uno lleva dentro «¿Por qué me llega?», con las tres frases del panel.
"""
from __future__ import annotations

import json
import re
from collections import Counter
from datetime import date
from pathlib import Path
from typing import Optional

from vigia import motivos
from vigia import no_encaja
from vigia import notifier as n
from vigia import porque
from vigia import procesos
from vigia import sueldo
from vigia.config import normalize
from vigia.profile import get_active_profile
from vigia.storage import Item

MAX_TITULO = 180
MAX_ENLACES = 5
# Avisos que están en el panel (id_hash[:10]), y el proceso de cada uno si tiene
# veredicto. Los rellena main con `leer_panel` tras exportarlo.
EN_PANEL: set = set()
PROCESOS: dict = {}
ICONOS = {"si": "🟢", "nolose": "🟡"}  # lo demás, ⚪️: no es para apuntarse

_TIPOS = {**n.PROCESS_TYPE_LABEL, "lectorado": "Lectorado", "auxiliar":
          "Auxiliar de conversación", "privada": "Colegio privado o concertado",
          "ele": "Español para extranjeros"}

_SNAPSHOT_RE = re.compile(r"\s*\[snapshot [0-9a-f]+\]")
# «– Resolución de 30 de septiembre de 2026, de la Dirección General de Función
# Pública, mediante la que se publica…» → «Se publica…». El organismo ya va
# en su línea.
_PREAMBULO_RE = re.compile(
    r"^[\s–—-]*(?:Resolución|Orden|Acuerdo|Anuncio|Decreto|Real Decreto)\b.{0,400}?"
    r",\s*(?:por|mediante)\s+(?:la|el)\s+(?:que|cual)\s+",
    re.IGNORECASE | re.DOTALL,
)
_REFERENTE_RE = re.compile(
    r"^[\s–—-]*Resolución\b.{0,300}?,\s*referente a la\s+", re.IGNORECASE | re.DOTALL,
)


def leer_panel(carpeta) -> None:
    """El mensaje sale de lo que ha escrito el panel: dicen lo mismo, y solo se enlaza
    lo que de verdad está allí."""
    global EN_PANEL, PROCESOS
    vivos, cerrados = (
        json.loads((Path(carpeta) / f"{f}.json").read_text(encoding="utf-8"))
        for f in ("procesos", "cerrados"))
    EN_PANEL = {i for p in vivos for i in p["ids"]}
    PROCESOS = {i: p for p in vivos + cerrados if p["dice"] != porque.FALLO
                for i in p["ids"]}


def titulo_corto(titulo: str) -> str:
    t = _SNAPSHOT_RE.sub("", titulo).strip()
    for preambulo in (_PREAMBULO_RE, _REFERENTE_RE):
        resto = preambulo.sub("", t, count=1)
        if resto != t:
            t = resto[:1].upper() + resto[1:]
            break
    t = re.sub(r"\s+", " ", t).strip(" –—-")
    if len(t) > MAX_TITULO:
        t = t[:MAX_TITULO].rsplit(" ", 1)[0].rstrip(",;") + "…"
    return t


def _dias(item: Item, today: date) -> Optional[int]:
    try:
        return (date.fromisoformat(item.deadline_inscripcion) - today).days
    except (TypeError, ValueError):
        return None


def _abierto(item: Item, today: date) -> bool:
    dias = _dias(item, today)
    return dias is not None and dias >= 0


def agrupar(items: list[Item], today: date) -> list[tuple[Optional[str], list[Item]]]:
    """Junta los avisos de un mismo proceso y ordena: primero lo que antes
    cierra; lo que no tiene plazo abierto, detrás y en el orden en que llegó.
    Devuelve (nombre del proceso o None, avisos). Lo que está en el panel se junta
    como allí, que tiene más reglas."""
    reglas = [(re.compile(p), nombre)
              for nombre, p in get_active_profile().mismo_proceso]
    grupos: dict = {}
    for item in items:
        p = PROCESOS.get(item.id_hash[:10])
        if p:
            grupos.setdefault(p["id"], (p["titulo"], []))[1].append(item)
            continue
        texto = normalize(f"{item.titulo} {item.url}")
        nombre = next((nombre for r, nombre in reglas if r.search(texto)), None)
        grupos.setdefault(nombre or item.id_hash, (nombre, []))[1].append(item)
    for _, grupo in grupos.values():
        # Manda el que trae un plazo abierto; a igualdad, el alta sobre el cambio.
        grupo.sort(key=lambda i: (not _abierto(i, today), i.change_substantive is True))
    return sorted(
        grupos.values(),
        key=lambda g: _dias(g[1][0], today) if _abierto(g[1][0], today) else 10 ** 6,
    )


def _fuente(item: Item) -> str:
    return get_active_profile().nombres_fuente.get(
        item.source, item.source.replace("_", " ").title())


def bloque(nombre: Optional[str], grupo: list[Item], today: date) -> list[str]:
    e = n._escape
    item = grupo[0]
    # Si no se ha podido explicar el cambio de una página ya avisada (sin clave
    # de la IA, o falló): al menos, que no parezca una novedad.
    sin_explicar = (item.extra or {}).get("detected_by") == "detail_watcher"
    icono = "🟡" if item.change_substantive is True or sin_explicar else "🟢"
    out = [f"{icono} <b>{e(nombre or titulo_corto(item.titulo))}</b>"]
    if item.organismo:
        out.append(f"🏛️ {e(item.organismo)}")
    # Del grupo, un solo «qué ha cambiado»: casi siempre es la misma frase.
    cambio = next((i.change_summary for i in grupo if i.change_summary), None)
    if cambio:
        out.append(f"🔄 {e(cambio)}")
    elif sin_explicar:
        out.append("🔄 La página de esta convocatoria, que ya conocías, ha cambiado")
    if _abierto(item, today):
        cierre = n._format_countdown(
            item.deadline_inscripcion, today, estimated=bool(item.deadline_estimated))
        out.append(f"⏰ {e(cierre)}")
    if item.next_action:
        out.append(f"🎯 {e(item.next_action)}")

    datos = []
    if item.process_type:
        datos.append(_TIPOS.get(item.process_type, item.process_type))
    if item.plazas:
        datos.append("1 plaza" if item.plazas == 1 else f"{item.plazas} plazas")
    if item.fase and item.fase not in ("convocatoria", "otro"):
        datos.append(n.FASE_LABEL.get(item.fase, item.fase))
    if item.tasas_eur:
        datos.append(n._format_eur(item.tasas_eur) + " de tasa")
    state = (item.extra or {}).get("state")
    if state:
        datos.append(state)
    if datos:
        out.append("📊 " + e(" · ".join(datos)))
    # En un cambio de algo ya avisado, los requisitos y el resumen ya se dijeron.
    if item.change_substantive is not True:
        reqs = " · ".join(r for r in item.requisitos_clave or [] if r)
        if reqs:
            out.append(f"📋 {e(n._truncate(reqs, 220))}")
        if item.summary:
            out.append(f"<i>{e(item.summary)}</i>")

    out.append(_enlaces(grupo, item.url_bases))
    return out


def _enlaces(grupo: list[Item], bases: Optional[str]) -> str:
    e, item = n._escape, grupo[0]
    if item.process_type in procesos.OFERTAS and bases == item.url_inscripcion:
        bases = None  # como en el panel: es la dirección para apuntarse
    enlaces: dict = {item.url: _fuente(item)}
    # Bases e inscripción, solo las del principal: las demás del grupo pueden ser
    # de otra administración.
    for texto, url in (("Bases", bases), ("Inscripción", item.url_inscripcion)):
        if url:
            enlaces.setdefault(url, texto)
    for i in grupo[1:]:
        enlaces.setdefault(i.url, _fuente(i))
    pintados, usados = [], Counter()
    for url, texto in list(enlaces.items())[:MAX_ENLACES]:
        usados[texto] += 1
        if usados[texto] > 1:
            texto = f"{texto} ({usados[texto]})"
        pintados.append('<a href="{}">{}</a>'.format(e(url).replace('"', "&quot;"), e(texto)))
    if len(enlaces) > MAX_ENLACES:
        pintados.append(f"y {len(enlaces) - MAX_ENLACES} más en el panel")
    en_panel = next((i.id_hash[:10] for i in grupo if i.id_hash[:10] in EN_PANEL), None)
    if en_panel:
        pintados.append(_al_panel(en_panel, "Ver en el panel"))
    return "🔗 " + " · ".join(pintados)


def _al_panel(donde: str, texto: str) -> str:
    base = n._escape(get_active_profile().dashboard_url).replace('"', "&quot;")
    return f'<a href="{base}#p/{donde}">{n._escape(texto)}</a>'


# ---------------------------------------------------------------------------
# Con veredicto (spec 006)
# ---------------------------------------------------------------------------

def _veredicto(grupo: list[Item], today: date) -> Optional[tuple]:
    """(proceso, lo que se dice de él hoy), o None si no hay veredicto."""
    p = PROCESOS.get(grupo[0].id_hash[:10])
    return (p, porque.tramo(p["dice"], today)) if p else None


def _es_nuevo(p: dict, items: list[Item]) -> bool:
    """¿Todo lo que se sabe de este proceso ha llegado hoy?"""
    return set(p["ids"]) <= {i.id_hash[:10] for i in items}


def _ya_cerrado(p: dict, t: dict, items: list[Item]) -> bool:
    """Cerrado la primera vez que se ve: una línea al final, no un aviso más."""
    return t["k"] == "no" and _es_nuevo(p, items)


def _sin_leer(p: dict) -> str:
    """Nunca se hace como que se han leído las bases: por qué no y dónde están."""
    texto = n._escape(p["sin_leer"]["t"])
    if "u" in p["sin_leer"]:
        url = n._escape(p["sin_leer"]["u"]).replace('"', "&quot;")
        texto = f'<a href="{url}">{texto}</a>'
    return f"📄 <b>Lee las bases antes de apuntarte:</b> {texto}."


def _cita(p: dict, t: dict, today: date) -> list[str]:
    """«¿Por qué me llega?», con las tres frases del panel. Telegram la enseña plegada, a
    tres líneas: el motivo se lee sin tocar nada. Si falla, el aviso llega sin ella."""
    try:
        q = p["porque"]
        frases = map(n._escape, (q["p"], motivos.que_dia(q["h"], today), t["n"]))
        # Solo si hay palabras que encender: un portal de un solo tema no las tiene.
        prueba = [_al_panel(f"{p['id']}/porque", "Enséñamelo en el anuncio")] if any(
            "m" in c for c in q["c"]) else []
        return ["<blockquote expandable>" + "\n".join(
            ["<b>¿Por qué me llega?</b>", *frases, *prueba]) + "</blockquote>"]
    except Exception as exc:
        n.logger.error("Sin «¿Por qué me llega?» en el aviso de %s: %r", p.get("url"), exc)
        return []


def _cobra(p: dict, t: dict, grupo: list[Item]) -> list[str]:
    """Qué tipo de plaza es y cuánto se cobra, con las palabras del panel. Solo si se puede
    pedir y con el aviso que la convoca: los pasos siguientes no lo repiten. Si falla, el
    aviso llega sin ella."""
    try:
        c = p.get("cobra")
        if not c or t["k"] not in ICONOS or c["de"] not in {i.id_hash[:10] for i in grupo}:
            return []
        texto = n._escape(sueldo.linea(c))
        if "u" in c["sueldo"]:
            url = n._escape(c["sueldo"]["u"]).replace('"', "&quot;")
            texto = texto.replace(sueldo.EN_SU_WEB, f'<a href="{url}">{sueldo.EN_SU_WEB}</a>')
        return [f"💶 {texto}"]
    except Exception as exc:
        n.logger.error("Sin el sueldo en el aviso de %s: %r", p.get("url"), exc)
        return []


def _aviso(p: dict, t: dict, grupo: list[Item], today: date, nuevo: bool) -> list[str]:
    e, item, leido = n._escape, grupo[0], p.get("leido", {})
    # Un cambio que no se ha podido explicar no se da por bueno ni por malo.
    sin_explicar = not any(i.change_summary for i in grupo) and any(
        (i.extra or {}).get("detected_by") == "detail_watcher" for i in grupo)
    icono = "🟡" if sin_explicar else ICONOS.get(t["k"], "⚪️")
    out = [f"{icono} <b>{e(t['d'][0])}</b> {e(t['d'][1])}", f"<b>{e(p['titulo'])}</b>"]
    quien = p.get("quien") or item.organismo
    if quien:
        out.append(f"🏛️ {e(quien)}")
    out += _cobra(p, t, grupo)

    novedad = next((i.change_summary for i in grupo if i.change_summary), None)
    if sin_explicar:
        novedad = "La página de esta convocatoria, que ya conocías, ha cambiado"
    elif not novedad and not nuevo:
        direcciones = {i.url for i in grupo}
        novedad = next((x["t"] for x in p["pasos"] if x.get("u") in direcciones), None)
    if novedad and novedad != p["titulo"]:
        out.append(f"🔄 {e(novedad)}")
    if p.get("ojo") and t["k"] == "si":
        out.append(f"⚠️ {e(p['ojo'])}")
    fechas = {t["f"]} if "f" in t else set()
    accion = next((i.next_action for i in grupo if i.next_action
                   and porque.cuadra(i.next_action, fechas, today.isoformat())), None)
    if leido or p.get("sin_leer"):
        accion = porque.donde_se_pide(leido, t["k"]) or porque.sin_las_bases(accion)
    if accion and "a" in t:
        out.append(f"🎯 {e(porque.para_quien(t['a'], accion))}")
    elif t["k"] in ("info", "nolose") and item.summary and porque.leido(item):
        out.append(f"<i>{e(item.summary)}</i>")  # para decidir si merece abrirlo

    # En un paso más de algo ya avisado, esto ya se dijo.
    if nuevo or t["k"] == "si":
        datos = []
        if item.process_type:
            datos.append(_TIPOS.get(item.process_type, item.process_type))
        if item.plazas:
            datos.append("1 plaza" if item.plazas == 1 else f"{item.plazas} plazas")
        tasa = leido["tasa"]["e"] if "tasa" in leido else item.tasas_eur
        if tasa:  # el importe no se parte en dos líneas
            datos.append(n._format_eur(tasa).replace("€", "\u00a0€") + " de tasa")
        if (item.extra or {}).get("state"):
            datos.append(item.extra["state"])
        if datos:
            out.append("📊 " + e(" · ".join(datos)))
    bases = p.get("bases") if leido else item.url_bases
    if p.get("sin_leer") and t["k"] in ("si", "nolose"):
        out.append(_sin_leer(p))
        bases = None if "u" in p["sin_leer"] else bases
    out.append(_enlaces(grupo, bases))
    return out


def _linea_final(p: dict, t: dict) -> str:
    e = n._escape
    corto = "" if p["corto"] in p["titulo"] else f" ({e(p['corto'])})"
    por_que = " · " + _al_panel(f"{p['id']}/porque", "¿Por qué me llega?") if "porque" in p else ""
    return (f"⚪️ <b>{e(t['d'][0])}</b> {e(t['d'][1])} "
            f"{_al_panel(p['id'], p['titulo'])}{corto}{por_que}")


def _no_encaja(grupo: list[Item], v: Optional[tuple]) -> Optional[str]:
    """Por qué no encaja con quien lo lee (spec 010), o None. Ante un fallo, None."""
    try:
        item, p = grupo[0], v[0] if v else {}
        reqs = next((i.requisitos_clave for i in grupo if i.requisitos_clave), None)
        donde = f"{item.organismo or ''} {item.centro or ''} {item.summary or ''}"
        return no_encaja.motivo(titulo_corto(item.titulo), reqs or p.get("requisitos") or [],
                                item.process_type, donde)
    except Exception as exc:
        n.logger.error("No se pudo mirar si encaja un aviso: %s", type(exc).__name__)
        return None


def _linea_no_encaja(por: str, grupo: list[Item], v: Optional[tuple]) -> str:
    e, item = n._escape, grupo[0]
    titulo = v[0]["titulo"] if v else titulo_corto(item.titulo)
    quien = (v[0].get("quien") if v else None) or item.organismo
    url = e(item.url).replace('"', "&quot;")
    return (f'· <a href="{url}">{e(titulo)}</a>' + (f" ({e(quien)})" if quien else "")
            + f" — {e(por)}")


def _orden(grupo: list[Item], v: Optional[tuple], today: date) -> tuple:
    """Primero lo que se puede pedir y antes cierra; luego lo que no se sabe."""
    if not v:
        return (0, grupo[0].deadline_inscripcion) if _abierto(grupo[0], today) else (3, "9999")
    t = v[1]
    return ({"si": 0, "nolose": 1}.get(t["k"], 2 if "f" in t else 3), t.get("f", "9999"))


def solo_ya_cerrados(items: list[Item], today: date) -> bool:
    """¿Es lo único del día algo que ya estaba cerrado? No merece que suene."""
    vs = [_veredicto(grupo, today) for _, grupo in agrupar(items, today)]
    return bool(vs) and all(v and _ya_cerrado(*v, items) for v in vs)


def recordatorio(rem, p: dict, today: date) -> bool:
    """Pone en un recordatorio la fecha y el veredicto de su proceso. False si ya no
    hay ninguna fecha que recordar."""
    t = porque.tramo(p["dice"], today)
    if "f" not in t:
        return False
    rem.deadline_inscripcion, rem.titulo = t["f"], p["titulo"]
    rem.organismo = p.get("quien") or rem.organismo
    rem.veredicto = (ICONOS.get(t["k"], "⚪️"), *t["d"])
    rem.porque = "".join(_cita(p, t, today))
    return True


def bloques(items: list[Item], today: date, con_porque: bool = False) -> list[list[str]]:
    """Las líneas de cada aviso y, al final, las de lo ya cerrado. `con_porque`: cada uno
    con su «¿Por qué me llega?», como van en el mensaje."""
    out, cerrados, no_encajan = [], [], []
    grupos = [(nombre, grupo, _veredicto(grupo, today))
              for nombre, grupo in agrupar(items, today)]
    for nombre, grupo, v in sorted(grupos, key=lambda g: _orden(g[1], g[2], today)):
        try:
            if v and _ya_cerrado(*v, items):
                cerrados.append(_linea_final(*v))
                continue
            if v:
                aviso = _aviso(*v, grupo, today, _es_nuevo(v[0], items))
                aviso = aviso + _cita(*v, today) if con_porque else aviso
            else:
                aviso = bloque(nombre, grupo, today)
            por = _no_encaja(grupo, v)
            if por:
                no_encajan.append(no_encaja.apuntar(_linea_no_encaja(por, grupo, v), aviso))
            else:
                out.append(aviso)
        except Exception as exc:
            n.logger.error("No se pudo formatear el grupo de %s: %s", grupo[0].url, exc)
            out.extend(n._safe_block(n._format_item, i, today) for i in grupo)
    if no_encajan:
        out.append([no_encaja.CABECERA] + no_encajan)
    return out + ([cerrados] if cerrados else [])
