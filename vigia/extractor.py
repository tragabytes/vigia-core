"""
Motor de extracción: aplica las reglas del plan (sección 3) sobre RawItem
y devuelve Item si hay match, None si no.

Es la única fuente de verdad de las reglas de matching y clasificación.
El flujo es:
    sources/*.py  →  extractor.py  →  [enricher.py futuro]  →  notifier.py

Para interponer enricher.py bastará con añadir en main.py:
    items = [enricher.enrich(i) for i in items]   # sin tocar este módulo
"""
from __future__ import annotations

import logging
import re
from datetime import date
from typing import Optional

from vigia.config import (
    CATEGORY_HINTS,
    FALSE_POSITIVE_PATTERNS,
    STRONG_PATTERNS,
    WEAK_CONTEXT_PATTERNS,
    normalize,
)
from vigia.profile import get_active_profile
from vigia.sources.base import RawItem
from vigia.storage import Item

logger = logging.getLogger(__name__)

# Pre-compilar patrones para rendimiento
_STRONG_RE = [re.compile(p) for p in STRONG_PATTERNS]
_FP_RE = [re.compile(p) for p in FALSE_POSITIVE_PATTERNS]
_WEAK_RE = [(re.compile(a), re.compile(b)) for a, b in WEAK_CONTEXT_PATTERNS]

# Marcador de items snapshot (hash-watchers + DetailWatcher). Cuando aparece
# en el título, persistimos `item.raw_text` para que el diff_summarizer
# pueda comparar futuros snapshots contra esta versión.
_SNAPSHOT_TITLE_RE = re.compile(r"\[snapshot [0-9a-f]+\]")

# Cap del raw_text persistido. 32 KB chars es ~2-10x el tamaño real de los
# bodies hash-watcher actuales (cm_ficha 3.5 KB, isciii ~10 KB, calendario
# 167 bytes). Defensivo para evitar inflar la BD en casos patológicos.
_RAW_TEXT_PERSIST_CAP = 32 * 1024


def extract(raw: RawItem) -> Optional[Item]:
    """
    Aplica las reglas sobre un RawItem.

    1. Normaliza título + texto
    2. Descarta falsos positivos
    3. Comprueba match fuerte
    4. Comprueba match débil (requiere contexto)
    5. Clasifica y devuelve Item, o None si no hay match
    """
    combined = normalize(f"{raw.title} {raw.text}")

    amplio = get_active_profile().matching_amplio

    # 1. Falsos positivos → descartar antes de cualquier check
    if _es_falso_positivo(raw, combined, amplio):
        return None

    matched = False

    # 2. Match fuerte
    for strong_re in _STRONG_RE:
        if strong_re.search(combined):
            matched = True
            logger.info("Match fuerte [%s]: %s", raw.source, raw.title[:80])
            break

    # 3. Match débil: par (contexto, confirmador)
    if not matched:
        for ctx_re, conf_re in _WEAK_RE:
            if _debil_confirmado(ctx_re, conf_re, combined, todas=amplio):
                matched = True
                logger.info("Match débil [%s]: %s", raw.source, raw.title[:80])
                break

    if not matched:
        return None

    categoria = _classify(combined)

    # Pasamos el texto del RawItem al Item.extra para que el enricher
    # (vigia/enricher.py) tenga contexto adicional sin necesidad de
    # re-descargar el cuerpo. No se persiste en SQL — solo vive durante
    # el run. Antes truncábamos a 2KB pero los items BOE pueden tener el
    # listado de plazas relevantes a partir del char 8000+ (caso real:
    # BOE-A-2026-795 Policía Nacional, plazas T012-T016 de Enfermería en
    # PRL fuera de los primeros 2KB). El enricher decide cuánto inyectar
    # al prompt vía MAX_TEXT_CHARS.
    extra: dict = {}
    if raw.text:
        extra["raw_text"] = raw.text

    # Propagamos el estado declarado por la fuente (hoy solo UAM:
    # Resuelta/Abierta/Cerrada/Próxima apertura) para que el notifier/enricher
    # lo tengan. Efímero como raw_text: vive solo durante el run, no se persiste.
    if raw.extra and raw.extra.get("state"):
        extra["state"] = raw.extra["state"]
    if raw.extra and raw.extra.get("detected_by"):
        extra["detected_by"] = raw.extra["detected_by"]
    if raw.extra and raw.extra.get("previous_body"):
        extra["previous_body"] = raw.extra["previous_body"]
    if raw.extra and raw.extra.get("volver_a_resumir"):
        extra["volver_a_resumir"] = raw.extra["volver_a_resumir"]
    if raw.extra and raw.extra.get("porque"):
        extra["porque"] = raw.extra["porque"]
    if raw.extra and raw.extra.get("departamento"):
        extra["departamento"] = raw.extra["departamento"]
    if raw.extra and raw.extra.get("citas"):
        extra["citas"] = raw.extra["citas"]

    # Para items snapshot (hash-watchers + DetailWatcher) persistimos el
    # cuerpo a `item.raw_text` para que el diff_summarizer (Análisis B)
    # pueda comparar futuras versiones. Para el resto de items dejamos
    # NULL y no engordamos la BD con bodies BOE/BOCM que no se diffean.
    raw_text_persist: Optional[str] = None
    if raw.text and _SNAPSHOT_TITLE_RE.search(raw.title):
        raw_text_persist = raw.text[:_RAW_TEXT_PERSIST_CAP]

    return Item(
        source=raw.source,
        url=raw.url,
        titulo=raw.title,
        fecha=raw.date,
        categoria=categoria,
        raw_text=raw_text_persist,
        extra=extra,
    )


def _es_falso_positivo(raw: RawItem, combined: str, amplio: bool) -> bool:
    fp = next((m for m in (p.search(combined) for p in _FP_RE) if m), None)
    if fp is None:
        return False
    if any(p.search(combined) for p in _STRONG_RE):
        # Que se vea: aquí se perdió la plaza de Enfermería del Trabajo del
        # Gómez Ulla (BOE-A-2026-25212), porque el mismo anuncio traía también
        # plazas de matrona. Con el criterio amplio manda el título.
        titulo = normalize(raw.title)
        if amplio and (
            not any(p.search(titulo) for p in _FP_RE)
            or any(p.search(titulo) for p in _STRONG_RE)
        ):
            return False
        logger.info(
            "Descartado por «%s» pese a una coincidencia fuerte: [%s] %s — %s",
            fp.group(0)[:60], raw.source, raw.title[:80], raw.url,
        )
        return True
    logger.debug("FP descartado: [%s] %s", raw.source, raw.title[:60])
    return True


def _debil_confirmado(ctx_re, conf_re, combined: str, todas: bool) -> bool:
    """¿El confirmador («enfermer») sale a menos de 100 caracteres del contexto?
    Mira la primera aparición del contexto, o todas."""
    for ctx in ctx_re.finditer(combined):
        if conf_re.search(combined[max(0, ctx.start() - 100):ctx.end() + 100]):
            return True
        if not todas:
            return False
    return False


def _classify(text: str) -> str:
    """Infiere categoría a partir del texto normalizado."""
    for cat_key, hints in CATEGORY_HINTS.items():
        for hint in hints:
            if hint in text:
                return cat_key
    return "otro"
