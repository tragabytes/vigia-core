"""Direcciones enteras.

Hay webs que escriben la dirección recortada («https://careers.nordanglia.com/job/Brati…») y
llevan la entera solo en el enlace: TodoELE, a las 40 letras, y el BOCM, a las 72. La IA lee
el texto: copiaba la recortada, le ponía el final a ojo («…/job/Bratislava») o no daba
ninguna.
"""
from __future__ import annotations

import re
from typing import Optional

_DIRECCION_RE = re.compile(r"(?:https?://|www\.)[^\s<>\"«»]+", re.I)
# Lo que se ve de una dirección recortada, y los puntos suspensivos.
RECORTADA_RE = re.compile(
    r"((?:https?://|www\.)[^\s<>\"«»…]*?)(?:…|\.{3}(?![\w/.]))", re.I)


def entera(url: Optional[str], leido: str) -> Optional[str]:
    """`url`, si se puede abrir; si está recortada, o alguien le ha puesto el final a ojo,
    la entera que salga en lo leído. `None` si no sale: sin enlace, mejor que uno roto."""
    if not url:
        return None
    enteras = [u.rstrip(".,;:)") for u in _DIRECCION_RE.findall(RECORTADA_RE.sub(" ", leido))]
    recortada = RECORTADA_RE.match(url)
    if recortada:
        visto = recortada[1]
    else:
        visto = next((v for v in RECORTADA_RE.findall(leido) if url.startswith(v)), None)
        if visto is None or url in enteras:
            return url
    if len(visto) <= len("https://www."):  # unos puntos suspensivos, no una dirección
        return None
    return next((u for u in enteras if u.startswith(visto)), None)


def completar(texto: str, pagina: str) -> str:
    """El texto, con sus direcciones recortadas como salen, enteras, en la página."""
    return RECORTADA_RE.sub(lambda m: entera(m[0], pagina) or m[0], texto)
