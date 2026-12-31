"""Helpers de extracción de texto desde PDFs.

Antes la lógica vivía replicada en cuatro sitios (boe, bocm, ciemat,
enricher) con tres implementaciones que hacían streaming + cap por
tamaño y una sin streaming (BOCM). Centralizado aquí para que un
cambio en pdfplumber o en las constantes (5 MB, 30 págs, chunk de
8 KB) se aplique en un solo punto.

`download_and_extract_pdf` siempre hace streaming con tope de bytes —
cubre el caso BOCM antiguo (que descargaba `resp.content` directo)
añadiendo defensa en profundidad sin romper el caso de uso real
(PDFs BOCM típicos < 500 KB).
"""
from __future__ import annotations

import io
import logging
import re
from collections import Counter
from typing import Optional

import requests

logger = logging.getLogger(__name__)

DEFAULT_MAX_BYTES = 5 * 1024 * 1024
DEFAULT_MAX_PAGES = 30
_CHUNK_SIZE = 8192
# Hueco (en puntos) a partir del cual pdfplumber ve un espacio. Con su valor por
# defecto (3) los PDF del BOCM salían con las palabras pegadas
# («ENFERMERO/ADELTRABAJO»), y los patrones, que esperan espacios, no casaban.
# Medido el 22/12/2026 en 18 PDFs de BOCM y BOE: con 1,5 no se pega casi nada,
# no se parte ninguna palabra y los del BOE salen idénticos.
_X_TOLERANCE = 1.5


def extract_pdf_text(
    data: bytes, max_pages: Optional[int] = DEFAULT_MAX_PAGES
) -> str:
    """Extrae texto plano de un PDF en memoria.

    `max_pages=None` recorre todas las páginas — BOCM lo usa porque
    el keyword ha aparecido en la página 19 de 26 en casos históricos.

    Devuelve string vacío si pdfplumber no está instalado o el PDF
    está corrupto / cifrado. El caller trata "sin texto" como "anexo
    no útil"; no lanza excepciones para no abortar el run completo.
    """
    try:
        import pdfplumber
    except ImportError:
        logger.debug("pdfplumber no instalado — texto vacío")
        return ""

    try:
        with pdfplumber.open(io.BytesIO(data)) as pdf:
            pages = pdf.pages if max_pages is None else pdf.pages[:max_pages]
            chunks = [t for page in pages if (t := page.extract_text(x_tolerance=_X_TOLERANCE))]
            return "\n\n".join(chunks)
    except Exception as exc:
        logger.debug("PDF parse error: %s", exc)
        return ""


class Documento(str):
    """El texto de un PDF, y lo que no es texto: `enlaces` (lo que pone, a dónde lleva)
    y `fotos`, cuántas hojas son una imagen y no se pueden leer."""
    enlaces: tuple = ()
    fotos: int = 0


def _es_foto(pagina, texto: str) -> bool:
    """Si no se sabe, cuenta como que sí: el resto del PDF se lee igual."""
    try:
        return len(texto) < 50 and bool(getattr(pagina, "images", ()))
    except Exception as exc:
        logger.debug("PDF images error: %s", exc)
        return True


def _enlaces(pagina) -> list:
    out = []
    try:
        for e in getattr(pagina, "hyperlinks", ()):
            if str(e.get("uri") or "").startswith("http"):
                caja = pagina.crop((e["x0"], e["top"], e["x1"], e["bottom"]), strict=False)
                texto = " ".join((caja.extract_text(x_tolerance=_X_TOLERANCE) or "").split())
                if texto:
                    out.append((texto, e["uri"]))
    except Exception as exc:  # unas bases no se quedan sin leer por un enlace raro
        logger.info("PDF con un enlace que no se entiende: %s", str(exc)[:200])
    return out


# Palabras que llevan guion y a veces se cortan justo por él.
_CON_GUION_RE = re.compile(r"[/@.]|^(?:concurso|contencioso|te[oó]rico|f[ií]sico)$", re.I)


def leer_documento(data: bytes) -> str:
    """Un PDF entero, sin lo que no es del texto: el sello del margen (va girado y
    sale al revés), lo que se repite en cada página y los guiones de fin de línea.
    Las bases de San Fernando de Henares (35 páginas) traían las tres cosas en medio
    de las frases. "" si no se puede leer."""
    try:
        import pdfplumber

        with pdfplumber.open(io.BytesIO(data)) as pdf:
            paginas = [
                (p.filter(lambda o: o.get("upright", True)).extract_text(
                    x_tolerance=_X_TOLERANCE) or "").split("\n") for p in pdf.pages]
            enlaces = tuple(e for p in pdf.pages for e in _enlaces(p))
            fotos = sum(_es_foto(p, "".join(lineas)) for p, lineas in zip(pdf.pages, paginas))
    except Exception as exc:
        logger.debug("PDF parse error: %s", exc)
        return ""

    def forma(linea: str) -> str:  # «Página 4 de 35» y «Página 5 de 35» son la misma
        return re.sub(r"\d+", "#", linea.strip())

    veces = Counter(f for p in paginas for f in {forma(s) for s in p})
    sobra = {f for f, n in veces.items() if n >= 3 and n > len(paginas) / 2}
    texto = "\n".join(s for p in paginas for s in p if s.strip() and forma(s) not in sobra)
    # Sin tabla de letras, pdfplumber da su número: «(cid:77)(cid:73)…» es «MI…». Así
    # venía el de los profesores visitantes del Ministerio (diciembre de 2026).
    texto = re.sub(r"\(cid:(\d{1,3})\)",
                   lambda m: chr(int(m[1])) if 31 < int(m[1]) < 256 else " ", texto)
    out = Documento(re.sub(r"(\S*)-\n(?=[a-zñáéíóúü])",
                           lambda m: m[1] + "-" * bool(_CON_GUION_RE.search(m[1])), texto))
    out.enlaces, out.fotos = enlaces, fotos
    return out


def download_and_extract_pdf(
    url: str,
    *,
    headers: dict[str, str],
    timeout: int,
    max_bytes: int = DEFAULT_MAX_BYTES,
    max_pages: Optional[int] = DEFAULT_MAX_PAGES,
    verify: bool = True,
) -> str:
    """Descarga un PDF (streaming, capado) y devuelve su texto plano.

    `verify=False` solo se justifica con CIEMAT, cuyo certificado no
    envía el intermedio y rompe en setups Python sin la cadena de CAs.
    """
    resp = requests.get(
        url,
        headers=headers,
        timeout=timeout,
        stream=True,
        verify=verify,
    )
    resp.raise_for_status()

    body = bytearray()
    for chunk in resp.iter_content(chunk_size=_CHUNK_SIZE):
        if not chunk:
            continue
        body.extend(chunk)
        if len(body) >= max_bytes:
            body = body[:max_bytes]
            break
    resp.close()

    return extract_pdf_text(bytes(body), max_pages=max_pages)
