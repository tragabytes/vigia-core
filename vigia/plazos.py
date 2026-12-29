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

Contar no necesita a la IA: el 22/12/2026 estaba sin saldo y una plaza abierta de
San Fernando de Henares salió como «ningún plazo abierto» (spec 006).
"""
from __future__ import annotations

import re
from datetime import date, timedelta
from functools import lru_cache
from typing import Optional

from vigia.config import normalize

MESES = ("enero febrero marzo abril mayo junio julio agosto septiembre octubre "
         "noviembre diciembre").split()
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
# Lo mismo en el original, para enseñarlo: «veinte (20) días naturales».
_UNO = r"(?:\d{1,2}|cinco|siete|diez|quince|veinte|treinta)\b"
_DIAS_ESCRITOS_RE = re.compile(
    rf"\b{_UNO}(?:\W{{1,3}}{_UNO}\W?)?\s+d[ií]as\s+(?:h[aá]biles|naturales)", re.I)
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
_APRUEBA_BASES_RE = re.compile(r"\b(?:aprobar|se aprueban|aprobacion de) las (?:\d+ )?bases\b")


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


def fecha_de_ficha(texto: str, patron: Optional[str]) -> Optional[date]:
    """El cierre que la web da en un campo suyo («Fecha límite 06/11/2026»). `patron`
    captura el día, el mes y el año."""
    m = re.search(patron, texto or "") if patron else None
    try:
        return date(int(m[3]), int(m[2]), int(m[1])) if m else None
    except ValueError:  # un día que no existe
        return None


def donde_pone_la_fecha(fecha: object, texto: str) -> list:
    """`[(dónde empieza, dónde acaba)]` cada vez que está escrita tal cual."""
    try:
        d = date.fromisoformat(str(fecha))
    except ValueError:
        return []
    formas = (rf"\b0?{d.day} de {MESES[d.month - 1]}(?: de {d.year})?\b",
              rf"\b0?{d.day}[/-]0?{d.month}[/-](?:{d.year}|{d.year % 100})\b",
              rf"\b{d.isoformat()}\b")
    return [m.span() for f in formas for m in re.finditer(f, texto, re.I)]


def fecha_escrita(fecha: object, texto: str) -> Optional[str]:
    """La fecha, solo si está escrita tal cual en el texto."""
    return str(fecha) if donde_pone_la_fecha(fecha, texto) else None


def _plazos_de_solicitud(texto: str):
    """`(lo que hay alrededor, días, si son hábiles, su frase)` de cada plazo en días
    para apuntarse que cuente desde una publicación."""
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
        ):
            continue
        dias = int(m.group(1)) if m.group(1) else _NUMEROS[m.group(2)]
        yield cerca, dias, m.group(3) == "habiles", frase


def _cierre(texto: str, fuente: str, publicado: date) -> tuple:
    """`(fecha de cierre, la frase que lo dice)`."""
    if not texto or fuente not in _BOLETIN:
        return None, None
    plazos = {
        (dias, habiles): frase for cerca, dias, habiles, frase in _plazos_de_solicitud(texto)
        if [f for f, boletin in _BOLETIN.items() if boletin in cerca] == [fuente]
    }
    if len(plazos) != 1:
        return None, None
    ((dias, habiles), frase), = plazos.items()
    return (sumar_plazo(publicado, dias, habiles), frase) if dias >= 5 else (None, None)


def cierre_segun_texto(texto: str, fuente: str, publicado: date) -> Optional[date]:
    """Fecha de cierre si las bases dan UN plazo de solicitudes en días contado
    desde la publicación en el boletín de `fuente`; None si no está claro."""
    return _cierre(texto, fuente, publicado)[0]


def donde_pone_el_plazo(texto: str, fuente: str, publicado: date) -> tuple:
    """`(fecha de cierre, (dónde empieza, dónde acaba))` de «veinte días hábiles»."""
    cierre, frase = _cierre(texto, fuente, publicado)
    m = _DIAS_ESCRITOS_RE.search(frase) if cierre else None
    if not m:
        return None, None
    desde = texto.find(frase)
    return cierre.isoformat(), (desde + m.start(), desde + m.end())


def espera_segun_texto(texto: str, fuente: str) -> Optional[str]:
    """Bases del BOCM con el plazo sin abrir: "boe" si cuenta desde que salga en
    el BOE, "nada" si no dicen cuándo; None si no está claro. Las de Getafe
    salieron el 22/10/2026 y el plazo se abrió el 11/11 con su anuncio del BOE."""
    if not texto or fuente != "bocm":
        return None
    citan = [[f for f, boletin in _BOLETIN.items() if boletin in cerca]
             for cerca, *_ in _plazos_de_solicitud(texto)]
    if citan:
        return "boe" if all(c == ["boe"] for c in citan) else None
    frases = [normalize(f) for f in re.split(r"\.\s", texto)]
    if any("plazo" in f and _ES_SOLICITUD_RE.search(f) for f in frases):
        return None
    return "nada" if any(_APRUEBA_BASES_RE.search(f) for f in frases) else None
