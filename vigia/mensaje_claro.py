"""
Formato de aviso más claro (`Profile.mensaje_claro`, spec 004, a prueba).

Lo que arregla del formato de siempre, visto en los mensajes de oct-dic 2026:
- el mismo hecho llegaba hasta tres veces (boletín, ficha y sede): los avisos de
  un mismo proceso (`Profile.mismo_proceso`) salen juntos en uno;
- nombres internos («CM_FICHA_ENFERMERIA», «[snapshot a0f2f73a2d]»);
- títulos oficiales de 500 caracteres;
- cierres ya pasados («cerrado hace 491 días») junto a un plazo abierto;
- lo urgente iba donde cayera: ahora, primero lo que antes cierra.
"""
from __future__ import annotations

import re
from datetime import date
from typing import Optional

from vigia import notifier as n
from vigia.config import normalize
from vigia.profile import get_active_profile
from vigia.storage import Item

MAX_TITULO = 180
MAX_ENLACES = 5
# Avisos que están en el panel (id_hash[:10]); lo rellena main tras exportarlo.
EN_PANEL: set = set()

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
    Devuelve (nombre del proceso o None, avisos)."""
    reglas = [(re.compile(p), nombre)
              for nombre, p in get_active_profile().mismo_proceso]
    grupos: dict = {}
    for item in items:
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

    enlaces: dict = {item.url: _fuente(item)}
    # Bases e inscripción, solo las del principal: las demás del grupo pueden ser
    # de otra administración.
    for texto, url in (("Bases", item.url_bases), ("Inscripción", item.url_inscripcion)):
        if url:
            enlaces.setdefault(url, texto)
    for i in grupo[1:]:
        enlaces.setdefault(i.url, _fuente(i))
    pintados = [
        '<a href="{}">{}</a>'.format(e(url).replace('"', "&quot;"), e(texto))
        for url, texto in list(enlaces.items())[:MAX_ENLACES]
    ]
    if len(enlaces) > MAX_ENLACES:
        pintados.append(f"y {len(enlaces) - MAX_ENLACES} más en el panel")
    en_panel = next((i.id_hash[:10] for i in grupo if i.id_hash[:10] in EN_PANEL), None)
    if en_panel:
        base = e(get_active_profile().dashboard_url).replace('"', "&quot;")
        pintados.append(f'<a href="{base}#p/{en_panel}">Ver en el panel</a>')
    out.append("🔗 " + " · ".join(pintados))
    return out


def bloques(items: list[Item], today: date) -> list[list[str]]:
    out = []
    for nombre, grupo in agrupar(items, today):
        try:
            out.append(bloque(nombre, grupo, today))
        except Exception as exc:
            n.logger.error("No se pudo formatear el grupo de %s: %s", grupo[0].url, exc)
            out.extend(n._safe_block(n._format_item, i, today) for i in grupo)
    return out
