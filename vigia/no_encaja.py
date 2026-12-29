"""
Lo que no encaja con quien recibe los avisos, en una línea (spec 010).

Una oferta que exige algo que esa persona no tiene (un doctorado, dar clase también
de francés…) sale al final del mensaje, en una línea con el motivo. No se descarta.

**Qué le falta a cada uno es privado y este repo es público.** Los códigos que cuentan
llegan en la variable de entorno `VIGIA_NO_ENCAJA` (un secreto de GitHub), separados por
comas: `doctorado, qts, idioma:frances, ingles:c1`. Sin ella, o si algo no se entiende,
todo sale entero. Aquí no se escribe nunca en el log ni en la base qué encaja: si
Telegram falla, se guarda el aviso entero (`en_publico`).

Ante la duda, entera: «valorado», «o equivalente», o una alternativa en otro requisito.
"""
from __future__ import annotations

import logging
import os
import re
import unicodedata
from functools import lru_cache
from typing import Optional

logger = logging.getLogger(__name__)

VARIABLE = "VIGIA_NO_ENCAJA"
CABECERA = "<b>No encajan del todo</b>"
TIPOS = ("ele", "privada")  # solo ofertas; una convocatoria pública, nunca

# Lo que quita la obligación. Sobre el texto ya normalizado (sin tildes).
_BLANDO = re.compile(
    r"preferi|preferen|preferred|valora|desea|ventaja|recomend|equivalent|opcional"
    r"|no imprescindible|idealmente|alternativ|elegib|excepci|en proceso|si procede")
_PAIS = re.compile(r"reino unido|\buk\b|inglaterra|ee\.? ?uu|estados unidos|\busa?\b")

_IDIOMAS = {
    "frances": ("frances|francais", "french"), "aleman": ("aleman", "german"),
    "italiano": ("italiano", "italian"), "portugues": ("portugues", "portuguese"),
    "catalan": ("catalan", "catalan"),
}
_NOMBRE = {"frances": "francés", "aleman": "alemán", "portugues": "portugués",
           "catalan": "catalán"}


def _doctorado(r: str, contexto: str) -> bool:
    return bool(re.search(r"\bdoctorado|\bph\.? ?d\b|\bed\.d\b", r)
                and not re.search(r"\bmaster|\bm\.? ?a\b|\bm\.ed\b|licenciatura|hacia el", r))


def _qts(r: str, contexto: str) -> bool:
    return bool(re.search(r"\bqts\b|qualified teacher status", r))


def _sin_visado(r: str, contexto: str) -> bool:
    # Con el país delante: dentro de la Unión Europea no hace falta permiso.
    return bool(re.search(
        r"\b(?:no|sin)\b.{0,25}(?:patrocin|visado)|residencia legal en", r)
        and _PAIS.search(f"{r} {contexto}"))


def _certificado_eeuu(r: str, contexto: str) -> bool:
    return bool(re.search(r"certifica", r) and re.search(
        r"nueva jersey|new jersey|\bnj|nueva york|new york|\bnys?\b"
        r"|department of education", r))


def _habilitacion_alemana(r: str, contexto: str) -> bool:
    return bool(re.search(r"staatsexamen|staatsprufung|formacion docente en alemania", r)
                and not re.search(r"\bo (?:titulo|reconoc|master|estudios)|reconocimiento", r))


def _nacionalidad(r: str, contexto: str) -> bool:
    return bool(re.search(r"(?:ciudadania|nacionalidad) (?:britanica|estadounidense)", r))


_REGLAS = {
    "doctorado": (_doctorado, "piden doctorado"),
    "qts": (_qts, "piden la habilitación británica (QTS)"),
    "sin-visado": (_sin_visado, "no ayudan con el permiso de trabajo"),
    "certificado-eeuu": (_certificado_eeuu, "piden el certificado de docente de ese estado"),
    "habilitacion-alemana": (_habilitacion_alemana, "piden la habilitación alemana"),
    "nacionalidad": (_nacionalidad, "piden otra nacionalidad"),
}


def _limpio(texto: str) -> str:
    """Minúsculas y sin tildes. `config.normalize` quita además los signos, y aquí «y/o»
    o «sin-visado» los necesitan."""
    sin = unicodedata.normalize("NFKD", texto.lower())
    return "".join(c for c in sin if not unicodedata.combining(c))


@lru_cache(maxsize=1)  # si está mal escrita, un solo aviso en el log
def _codigos(texto: str) -> list:
    """Los códigos de la variable; vacío si no está o si algo no se entiende."""
    codigos = [c.strip() for c in _limpio(texto).split(",")]
    codigos = [c for c in codigos if c]
    for c in codigos:
        clase, _, valor = c.partition(":")
        if not (c in _REGLAS or (clase == "idioma" and valor in _IDIOMAS)
                or c in ("ingles:c1", "ingles:c2")):
            logger.warning("%s no se entiende: hoy todo sale entero", VARIABLE)
            return []
    return codigos


def _pide_idioma(idioma: str, reqs: list, titulo: str) -> bool:
    es, en = _IDIOMAS[idioma]
    es = rf"\b(?:{es})\b"  # «programas franceses» no es el idioma
    con_el = [r for r in reqs if re.search(es, r)]
    # «inglés, francés o árabe», «francés y/o español»: basta con otro.
    otro = re.compile(rf"\bo (?:de |en )?{es}|\bo espanol|{es}(?:,? \w+)? o\b|y/o|{es}/|/{es}")
    if any(_BLANDO.search(r) or otro.search(r) for r in con_el):
        return False
    pide = re.compile(
        rf"espanol,? \(?(?:y|e) (?:el |de )?{es}|{es} y (?:el |de )?espanol"
        rf"|(?:impartir|ensenar|dominio|maitrise|experiencia docente)\b.{{0,45}}{es}"
        rf"|{es} (?:nativo|c[12])|c[12] de {es}")
    return (any(pide.search(r) for r in con_el)
            or "assistant" not in titulo  # un auxiliar puede ser de uno de los dos
            and bool(re.search(rf"\b{en} (?:and|&|with) spanish|spanish (?:and|&) {en}\b"
                              rf"|\b{en} \(with", titulo)))


def _pide_ingles(nivel: str, reqs: list) -> bool:
    niveles = "c[12]" if nivel == "c1" else "c2"
    return any(re.search(rf"ingles\W+(?:\w+\W+)?{niveles}\b|\b{niveles} (?:de|en) ingles", r)
               and not _BLANDO.search(r) for r in reqs)


def motivo(titulo: str, requisitos: list, tipo: Optional[str], donde: str = "") -> Optional[str]:
    """Por qué no encaja, dicho para el mensaje; None = sale entera."""
    codigos = _codigos(os.environ.get(VARIABLE, "")) if tipo in TIPOS else []
    if not codigos:
        return None
    reqs = [_limpio(str(r)) for r in requisitos if r]
    titulo, contexto = _limpio(titulo), _limpio(f"{titulo} {donde}")
    # Una vía alternativa escrita en otro requisito vale para todos.
    if any(re.search(r"alternativ|en proceso de certificacion", r) for r in reqs):
        return None
    for c in codigos:
        clase, _, valor = c.partition(":")
        if clase == "idioma":
            if _pide_idioma(valor, reqs, titulo):
                return f"piden también {_NOMBRE.get(valor, valor)}"
        elif clase == "ingles":
            if _pide_ingles(valor, reqs):
                return f"piden inglés {valor.upper()}"
        elif any(_REGLAS[c][0](r, contexto) and not _BLANDO.search(r) for r in reqs):
            return _REGLAS[c][1]
    return None


# {línea corta: el aviso entero}. Solo en memoria, mientras dura el envío.
_ENTEROS: dict = {}


def apuntar(linea: str, entero: list) -> str:
    _ENTEROS[linea] = "\n".join(entero) + "\n"
    return linea


def en_publico(texto: str) -> str:
    """El mismo mensaje sin separar: es lo que se guarda si Telegram no contesta, porque
    la base es pública."""
    for linea, entero in _ENTEROS.items():
        texto = texto.replace(linea, entero)
    return texto.replace(CABECERA + "\n", "").replace(CABECERA, "")
