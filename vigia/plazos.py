"""
Cálculo de plazos expresados en días («veinte días hábiles a contar desde el
siguiente al de la publicación en el BOE»).

La IA lee bien las bases pero cuenta mal los días: de 13 plazos estimados en la
BD de enfermería (dic-2026), 5 acababan en sábado o festivo, y los dos de la AGE
del 21/12/2026 salieron el 22 y el 23/01 cuando cierran el 21/01. Quien se fíe
de una fecha tardía se queda fuera. Aquí se cuenta con la ley en la mano (Ley
39/2015, art. 30): los hábiles excluyen sábados, domingos y festivos, y si el
último día es inhábil el plazo se prorroga al siguiente hábil.

Solo se cuentan los festivos NACIONALES. Un festivo autonómico o local alargaría
el plazo un día: mejor que la fecha calculada peque de temprana.
"""
from __future__ import annotations

import re
from datetime import date, timedelta
from functools import lru_cache
from typing import Optional

from vigia.config import normalize

_FIJOS = {(1, 1), (1, 6), (5, 1), (8, 15), (10, 12), (11, 1), (12, 6), (12, 8), (12, 25)}

_NUMEROS = {
    "cinco": 5, "siete": 7, "diez": 10, "quince": 15, "veinte": 20,
    "treinta": 30,
}
# Tras normalize(): «plazo de veinte (20) días hábiles» → «veinte 20 dias habiles».
_DIAS_RE = re.compile(
    r"\b(?:(\d{1,2})|(cinco|siete|diez|quince|veinte|treinta))"
    r"(?:\s+(?:\d{1,2}|cinco|siete|diez|quince|veinte|treinta))?"
    r"\s+dias\s+(habiles|naturales)\b"
)
_ES_SOLICITUD_RE = re.compile(r"\b(?:solicitud|solicitudes|instancias?|inscripcion)\b")
# Otros plazos que salen en las mismas bases.
_OTRO_PLAZO_RE = re.compile(
    r"subsan|alegacion|reclamacion|recurso|exclui[dt]|propuest|aprobad|supere|"
    r"abstencion|recusacion|devolucion|renuncia|defecto|acreditativ"
)
_BOLETIN = {
    "boe": "boletin oficial del estado",
    "bocm": "boletin oficial de la comunidad de madrid",
}


@lru_cache(maxsize=None)
def _viernes_santo(anio: int) -> date:
    """Dos días antes del domingo de Pascua (algoritmo de Butcher)."""
    a, b, c = anio % 19, anio // 100, anio % 100
    d, e = divmod(b, 4)
    g = (8 * b + 13) // 25
    h = (19 * a + b - d - g + 15) % 30
    i, k = divmod(c, 4)
    el = (32 + 2 * e + 2 * i - h - k) % 7
    m = (a + 11 * h + 22 * el) // 451
    mes, dia = divmod(h + el - 7 * m + 114, 31)
    return date(anio, mes, dia + 1) - timedelta(days=2)


def es_habil(d: date) -> bool:
    return (
        d.weekday() < 5
        and (d.month, d.day) not in _FIJOS
        and d != _viernes_santo(d.year)
    )


def siguiente_habil(d: date) -> date:
    """`d` si es hábil; si no, el primer día hábil después."""
    while not es_habil(d):
        d += timedelta(days=1)
    return d


def sumar_plazo(publicado: date, dias: int, habiles: bool) -> date:
    """Último día de un plazo que empieza a contar al día siguiente."""
    d = publicado
    if not habiles:
        return siguiente_habil(d + timedelta(days=dias))
    while dias:
        d += timedelta(days=1)
        dias -= es_habil(d)
    return d


def cierre_segun_texto(texto: str, fuente: str, publicado: date) -> Optional[date]:
    """Fecha de cierre si las bases dan UN plazo de solicitudes en días contado
    desde la publicación en el boletín de `fuente`; None si no está claro."""
    boletin = _BOLETIN.get(fuente)
    if not texto or not boletin:
        return None
    plazos = set()
    for frase in re.split(r"\.\s", texto):
        n = normalize(frase)
        m = _DIAS_RE.search(n)
        if not m:
            continue
        # Alrededor del plazo, no la frase entera: hay frases de media página.
        cerca = n[max(0, m.start() - 200):m.end() + 250]
        if (
            not _ES_SOLICITUD_RE.search(cerca)
            or _OTRO_PLAZO_RE.search(cerca)
            or "publicacion" not in cerca
            or boletin not in cerca
            or any(otro in cerca for f, otro in _BOLETIN.items() if f != fuente)
        ):
            continue
        dias = int(m.group(1)) if m.group(1) else _NUMEROS[m.group(2)]
        plazos.add((dias, m.group(3) == "habiles"))
    if len(plazos) != 1:
        return None
    dias, habiles = plazos.pop()
    return sumar_plazo(publicado, dias, habiles) if dias >= 5 else None
