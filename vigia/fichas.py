"""
Ficha corta de cada proceso para el panel (spec 005, plan §4.3).

Los títulos oficiales no sirven en un teléfono («Resolución de 5 de noviembre de
2026, del Ayuntamiento de…»). Una llamada corta a la IA por proceso nuevo, o con
un cambio de verdad, escribe el título, el nombre para el radar, el lugar, a
quién le sirve y cada paso en una línea.

Va aparte del enricher a propósito: **no decide qué se avisa**. Si falla o no hay
clave, el panel usa los títulos recortados por reglas. Un número que no esté en
los datos de partida se toma por inventado y ese texto se descarta.
"""
from __future__ import annotations

import hashlib
import json
import logging
import os
import re
from concurrent.futures import ThreadPoolExecutor
from datetime import date
from typing import Optional

from vigia import enricher, procesos
from vigia.profile import get_active_profile
from vigia.storage import Storage

logger = logging.getLogger(__name__)

VERSION = 1  # subirla vuelve a escribir todas las fichas vivas
MAX_TOKENS = 1200
EN_PARALELO = 4

SISTEMA = """Escribes la ficha de una convocatoria u oferta de empleo para un panel \
que se lee en el móvil. Usa solo los datos que te doy. No inventes, no supongas y no \
recomiendes nada. Si un dato no está, null. Todo en español de España, con tuteo.

Devuelve solo este JSON:
{
 "titulo": "qué puesto es, en español y en menos de 45 letras. Sin organismo, sin fechas, sin la palabra «convocatoria». Ej.: «Enfermero/a del Trabajo», «Profesor/a de español, secundaria», «Traslados de Secundaria»",
 "corto": "nombre para una etiqueta de 14 letras como mucho: el sitio o el organismo, lo que mejor lo distinga. Ej.: «Getafe», «Canal», «Shanghái»",
 "quien": "organismo o centro, en menos de 45 letras. Con la ciudad y el país si no se deducen",
 "lugar": "ciudad y país (o provincia, si es España), en menos de 30 letras; null si no consta",
 "se_puede_pedir": true si alguien que hoy no está en el proceso puede apuntarse con el plazo que consta; false si el plazo es solo para quien ya participa (elegir destino, alegar, entregar documentos) o el proceso ya está en admitidos, examen o nombramiento,
 "caducado": true solo si los datos dicen que la oferta ya está retirada o expirada,
 "fecha_limite": "AAAA-MM-DD: solo si un paso de los de abajo escribe un plazo que sigue vivo hoy; copia la fecha final, no la calcules. Si no, null",
 "encaje": lista con las claves que correspondan. GUIA,
 "detalle": "una frase de menos de 160 letras con lo que decide y no esté ya en los demás campos: sueldo, jornada, tipo de contrato, si es solo promoción interna, cuándo se empieza. null si no hay nada así. Nunca digas que hay que mirar la web ni que falta información",
 "pasos": lista con la MISMA cantidad de elementos que los pasos que te doy y en su orden. Cada uno, qué pasó en menos de 80 letras y sin la fecha del paso, o null si solo repite otro paso o si no cuenta nada nuevo
}"""


def _entrada(grupo: list, pasos: list) -> str:
    ultimo = grupo[-1]

    def primero(campo):
        return next((getattr(i, campo) for i in reversed(grupo) if getattr(i, campo)), None)

    datos = {
        "Título oficial": procesos.sin_snapshot(ultimo.titulo)[:600],
        "Organismo": primero("organismo"),
        "Centro": primero("centro"),
        "Tipo": primero("process_type"),
        "Fase": primero("fase"),
        "Plazas": primero("plazas"),
        "Plazo que consta": primero("deadline_inscripcion"),
        "Resumen": primero("summary"),
        "Qué hacer": primero("next_action"),
        "Requisitos": "; ".join(primero("requisitos_clave") or []),
        "Por qué interesa": primero("relevance_reason"),
        "Dirección": ultimo.url,
    }
    lineas = [f"{k}: {v}" for k, v in datos.items() if v]
    lineas.append(f"\nPasos ({len(pasos)}):")
    lineas += [f"{n}. {p['f']}: {p['t']}" for n, p in enumerate(pasos, 1)]
    return "\n".join(lineas)


def _huella(entrada: str) -> str:
    return hashlib.sha1(f"{VERSION}|{entrada}".encode("utf-8")).hexdigest()[:16]


def _numeros(texto: str) -> set:
    return {n.lstrip("0") for n in re.findall(r"\d+", texto)}


_MESES = ("enero febrero marzo abril mayo junio julio agosto septiembre octubre "
          "noviembre diciembre").split()


def _fecha_escrita(fecha: object, entrada: str) -> Optional[str]:
    """La fecha, solo si está escrita tal cual en los datos."""
    try:
        d = date.fromisoformat(str(fecha))
    except ValueError:
        return None
    formas = (rf"\b0?{d.day} de {_MESES[d.month - 1]}(?: de {d.year})?\b",
              rf"\b0?{d.day}[/-]0?{d.month}[/-](?:{d.year}|{d.year % 100})\b",
              rf"\b{d.isoformat()}\b")
    return d.isoformat() if any(re.search(f, entrada, re.I) for f in formas) else None


def validar(datos: dict, entrada: str, n_pasos: int) -> dict:
    """Se queda con lo que cumple; lo demás, como si la IA no lo hubiera dicho."""
    permitidos = _numeros(entrada)

    def texto(valor, tope):
        if not isinstance(valor, str) or not valor.strip():
            return None
        valor = " ".join(valor.split())
        return valor if len(valor) <= tope and _numeros(valor) <= permitidos else None

    claves = {k for k, _ in get_active_profile().panel.get("opciones", ())}
    pasos = datos.get("pasos")
    ficha = {
        "titulo": texto(datos.get("titulo"), 60),
        "corto": texto(datos.get("corto"), 16),
        "quien": texto(datos.get("quien"), 60),
        "lugar": texto(datos.get("lugar"), 40),
        "se_puede_pedir": datos.get("se_puede_pedir") if isinstance(
            datos.get("se_puede_pedir"), bool) else None,
        "caducado": datos.get("caducado") is True,
        "fecha_limite": _fecha_escrita(datos.get("fecha_limite"), entrada),
        "encaje": [k for k in datos.get("encaje") or [] if k in claves],
        "detalle": texto(datos.get("detalle"), 220),
        "pasos": None,
    }
    if isinstance(pasos, list) and len(pasos) == n_pasos:
        limpios = [texto(p, 120) for p in pasos]
        # Si un paso no pasa el filtro se deja el original, no se pierde.
        if all(l is not None or p in (None, "") for l, p in zip(limpios, pasos)) and any(limpios):
            ficha["pasos"] = limpios
    return ficha


def _pedir(cliente, modelo: str, entrada: str) -> dict:
    guia = get_active_profile().panel.get("guia_encaje", "Déjala vacía")
    ajustes = {"max_tokens": MAX_TOKENS}
    if modelo not in enricher._MODELOS_SIN_ESFUERZO:
        # Los modelos nuevos piensan antes de contestar y eso gasta del mismo
        # límite: con 1.200 tokens, 64 de 106 fichas salieron vacías (22/12/2026).
        ajustes = {"max_tokens": enricher.MAX_TOKENS_CON_ESFUERZO,
                   "output_config": {"effort": "low"}}
    msg = cliente.messages.create(
        model=modelo, **ajustes, system=SISTEMA.replace("GUIA", guia),
        messages=[{"role": "user", "content": f"Hoy es {date.today().isoformat()}.\n{entrada}"}],
    )
    crudo = "".join(b.text for b in msg.content if getattr(b, "type", None) == "text")
    uso = getattr(msg, "usage", None)
    if "{" not in crudo:
        raise ValueError(f"respuesta sin ficha (stop_reason {getattr(msg, 'stop_reason', None)})")
    datos = json.loads(crudo[crudo.index("{"):crudo.rindex("}") + 1])
    return {"datos": datos, "entra": getattr(uso, "input_tokens", 0) or 0,
            "sale": getattr(uso, "output_tokens", 0) or 0}


def completar(storage: Storage, hoy: Optional[date] = None, limite: int = 40) -> int:
    """Escribe las fichas que faltan de los procesos vivos. Devuelve cuántas."""
    hoy = hoy or date.today()
    if not get_active_profile().panel or not os.environ.get("ANTHROPIC_API_KEY"):
        return 0
    try:
        import anthropic
    except ImportError:
        return 0
    tiene, faltan = storage.get_fichas(), []
    for grupo in procesos.cargar(storage):
        p = procesos.montar(grupo)
        if not p or procesos.estado(p, hoy) == "cerrada":
            continue
        pasos = procesos._pasos(grupo)
        entrada = _entrada(grupo, pasos)
        huella = _huella(entrada)
        if (tiene.get(grupo[0].id_hash) or {}).get("huella") != huella:
            faltan.append((p["visto"], grupo[0].id_hash, huella, entrada, len(pasos)))
    if not faltan:
        return 0
    faltan.sort(reverse=True)
    if len(faltan) > limite:
        logger.info("fichas: faltan %d; hoy se escriben %d", len(faltan), limite)
    cliente = anthropic.Anthropic(timeout=45, max_retries=2)
    modelo = get_active_profile().panel.get("modelo", "claude-sonnet-4-6")

    def una(falta):
        _, id_hash, huella, entrada, n_pasos = falta
        try:
            r = _pedir(cliente, modelo, entrada)
            return id_hash, huella, validar(r["datos"], entrada, n_pasos), r
        except Exception as exc:
            logger.warning("fichas: sin ficha para %s: %s", id_hash, str(exc)[:200])
            return None

    with ThreadPoolExecutor(max_workers=EN_PARALELO) as pool:
        hechas = [h for h in pool.map(una, faltan[:limite]) if h]
    for id_hash, huella, ficha, _ in hechas:
        storage.guardar_ficha(id_hash, huella, ficha)
    logger.info(
        "fichas: %d escritas, %d sin poder; entrada %d, salida %d tokens (%s)",
        len(hechas), len(faltan[:limite]) - len(hechas),
        sum(h[3]["entra"] for h in hechas), sum(h[3]["sale"] for h in hechas), modelo)
    return len(hechas)
