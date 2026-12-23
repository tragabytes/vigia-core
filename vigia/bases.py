"""
Lo que está en las bases y no en el anuncio (spec 006, fase 2).

De momento, la fecha de cierre de las subvenciones. El BOE publica un extracto con
el plazo en días y cita la ficha oficial, que trae el día. Contados, los 15 días
hábiles de los profesores visitantes acababan el 24/12/2026; la ficha pone el 28,
porque el 7 fue festivo en Madrid y aquí solo se cuentan los nacionales.
"""
from __future__ import annotations

import logging
import re
from datetime import date
from typing import Optional

import requests

from vigia.config import USER_AGENT

logger = logging.getLogger(__name__)

# Base de Datos Nacional de Subvenciones. El extracto cita su número: «BDNS(Identif.):945687».
_BDNS = "https://www.infosubvenciones.es/bdnstrans/api/convocatorias"
_NUMERO_RE = re.compile(r"\bBDNS\s*\(\s*Identif\.?\s*\)\s*[:.]?\s*(\d{5,7})\b", re.IGNORECASE)
_EXTRACTO_RE = re.compile(r"\W*extracto de\b", re.IGNORECASE)


def es_subvencion(titulo: str) -> bool:
    """Las subvenciones salen en el boletín como «Extracto de la Resolución…»."""
    return bool(_EXTRACTO_RE.match(titulo))


def cierre_de_subvencion(texto: str) -> Optional[str]:
    """El día en que cierra (AAAA-MM-DD) según su ficha oficial. None si el anuncio no
    cita ninguna, si la ficha no trae el día o si no contesta."""
    numero = _NUMERO_RE.search(texto)
    if not numero:
        return None
    try:
        r = requests.get(_BDNS, params={"vpd": "GE", "numConv": numero.group(1)},
                         headers={"User-Agent": USER_AGENT}, timeout=15)
        r.raise_for_status()
        return date.fromisoformat(r.json()["fechaFinSolicitud"]).isoformat()
    except (requests.RequestException, ValueError, KeyError, TypeError) as exc:
        logger.warning("Sin fecha en la ficha de la subvención %s: %s", numero.group(1), exc)
        return None
