"""
Fuente CODEM: noticias del Colegio Oficial de Enfermería de Madrid.

**Desde v0.18.1 el perfil de enfermería usa `CODEMListadoSource`** (al final de
este fichero), que lee el listado de la web en vez de los RSS (D73-D76):

- Desde el 16/12/2026 el RSS de actualidad no llega nunca: el servidor tarda
  más de 90 s en generarlo y el cortafuegos de CODEM corta con un 504 (desde
  GitHub, a los 60 s, «Read timed out»). Antes tardaba 20-30 s.
- El listado `/actualidad` responde en unos 3 s, con 10 noticias por página,
  y cada noticia trae su enlace propio. El RSS daba a todas el mismo
  (`Canales/Ficha.aspx`, sin noticia), y el enricher no podía leerlas.
- La sección «Empleo público» no se actualiza desde el 11/11/2025 (ni en la
  web ni en su RSS); se sigue leyendo por si vuelve.

`CODEMSource` (RSS) se queda tal cual porque sus tests fijan su
comportamiento (regla 6 del núcleo); ningún perfil la usa ya.

Feeds RSS (validados 25/04/2026):
  1. Empleo público (~246 items): convocatorias, concursos, bolsas. Sección
     "/empleo-publico" del portal del colegio.
  2. Actualidad (~2400 items, 8MB): noticias generales del colegio. A veces
     adelanta convocatorias (ej. "Canal de Isabel II convoca una plaza de
     enfermera especialista en Enfermería del Trabajo").

Ambos siguen el patrón estándar `RssHyperLink.ashx?Idioma=...&Menu=X&Canal=Y`,
RSS 2.0 con <item><title><pubDate><link><description> (HTML embebido).

Los items se filtran primero por fecha (since_date) y luego por fast keyword
en el texto combinado de title + description plain. La deduplicación
posterior en storage.py (por hash de source+url+titulo) cubre el caso
improbable de que un item aparezca en los dos feeds.
"""
from __future__ import annotations

import logging
import re
from datetime import date
from email.utils import parsedate
from typing import Optional
from urllib.parse import urljoin
from xml.etree import ElementTree as ET

import requests

from vigia.config import normalize
from vigia.profile import get_active_profile
from vigia.sources.base import RawItem, Source, comprobar_respuesta, con_reintento

logger = logging.getLogger(__name__)

# Lista de feeds RSS a consultar. Cada entrada es (etiqueta, url). La
# etiqueta solo se usa internamente para logs y para `RawItem.extra` —
# la notificación a Telegram solo muestra "CODEM" sin distinguir feed.
_BASE = (
    "https://www.codem.es/RssHyperLink.ashx"
    "?Idioma=940267a2-4160-4ee0-a17a-a3cc00a7c64c"
    "&Web=e8d948e0-b75e-4537-8e16-687622b6b7ce"
)
CODEM_RSS_FEEDS: list[tuple[str, str]] = [
    (
        "empleo",
        f"{_BASE}&Menu=e0fed1d6-aff3-4b0d-be4d-7a276dea3867"
        f"&Canal=d8b9b124-8147-4727-a7a7-2d1b9184ea01",
    ),
    (
        "actualidad",
        f"{_BASE}&Menu=8babeabd-7261-4fab-9bf1-7858b1ebbfb9"
        f"&Canal=0c5726d8-34d8-4116-bb82-1f75d36b307b",
    ),
]

# El feed "actualidad" pesa ~8MB; subimos timeout para no fallar por red lenta.
HTTP_TIMEOUT = 60


class CODEMSource(Source):
    name = "codem"
    # Probe: el primer feed configurado (empleo). Si éste responde, el otro
    # casi seguro también (mismo servidor).
    probe_url = CODEM_RSS_FEEDS[0][1]

    def fetch(self, since_date: date) -> list[RawItem]:
        all_items: list[RawItem] = []
        for label, url in CODEM_RSS_FEEDS:
            all_items.extend(self._fetch_feed(label, url, since_date))
        logger.info("CODEM: %d items relevantes encontrados (todos los feeds)", len(all_items))
        return all_items

    def _fetch_feed(self, label: str, url: str, since_date: date) -> list[RawItem]:
        try:
            resp = con_reintento(lambda: requests.get(
                url, headers=self._default_headers(), timeout=HTTP_TIMEOUT,
            ))
            resp.raise_for_status()
        except Exception as exc:
            logger.warning("CODEM RSS [%s] error: %s", label, exc)
            self.last_errors.append(f"{label}: {exc}")
            return []

        try:
            root = ET.fromstring(resp.content)
        except ET.ParseError as exc:
            logger.error("CODEM [%s]: error parseando RSS: %s", label, exc)
            self.last_errors.append(f"{label} parse error: {exc}")
            return []

        items: list[RawItem] = []
        for rss_item in root.iter("item"):
            title_el = rss_item.find("title")
            link_el = rss_item.find("link")
            pub_date_el = rss_item.find("pubDate")
            desc_el = rss_item.find("description")

            title = (title_el.text or "").strip() if title_el is not None else ""
            item_url = (link_el.text or "").strip() if link_el is not None else ""
            desc_raw = (desc_el.text or "") if desc_el is not None else ""

            desc_text = self._strip_html(desc_raw)

            pub_date = date.today()
            if pub_date_el is not None and pub_date_el.text:
                parsed = parsedate(pub_date_el.text)
                if parsed:
                    try:
                        pub_date = date(parsed[0], parsed[1], parsed[2])
                    except ValueError:
                        pass

            if pub_date < since_date:
                continue

            combined = f"{title} {desc_text}"
            if not any(kw in normalize(combined) for kw in get_active_profile().fast_keywords):
                continue

            items.append(
                RawItem(
                    source=self.name,
                    url=item_url,
                    title=title,
                    date=pub_date,
                    text=desc_text,
                    extra={"feed": label},
                )
            )

        logger.info("CODEM [%s]: %d items relevantes", label, len(items))
        return items

    def _strip_html(self, html: str) -> str:
        from bs4 import BeautifulSoup

        if not html:
            return ""
        try:
            return BeautifulSoup(html, "lxml").get_text(" ", strip=True)
        except Exception:
            return html


# ---------------------------------------------------------------------------
# Lectura por el listado de la web (la que usa el perfil desde v0.18.1)
# ---------------------------------------------------------------------------

CODEM_WEB = "https://www.codem.es"

# Secciones de la web: (etiqueta, URL del listado). Las mismas que los RSS; la
# etiqueta va a `RawItem.extra["feed"]`, como antes.
CODEM_SECCIONES: list[tuple[str, str]] = [
    ("actualidad", f"{CODEM_WEB}/actualidad"),
    ("empleo", f"{CODEM_WEB}/empleo-publico"),
]

# El listado y las fichas responden en unos 3 s (medido el 21/12/2026).
LISTADO_TIMEOUT = 30
FICHA_TIMEOUT = 30

# Tope de páginas por sección (10 noticias cada una; unas 10-20 al mes en
# actualidad). Un daily lee 1 o 2; un backfill de un mes, unas 3.
MAX_PAGINAS = 15

_SELECTOR_NOTICIA = "#ctl00_ch_ulResultados > li"
_SELECTOR_CUERPO_FICHA = "#ctl00_ch_panFicha"
# La web es ASP.NET: «Siguiente» es un botón que reenvía el formulario.
_BOTON_SIGUIENTE = "ctl00$ch$wcuPaginacion$btnSiguiente"

_RE_FECHA = re.compile(r"(\d{1,2})/(\d{1,2})/(\d{4})")


class CODEMListadoSource(Source):
    """CODEM leído desde el listado de su web (D73).

    Por cada sección: lee el listado, pasa de página mientras la noticia más
    antigua de la página siga dentro del periodo, y abre la ficha de cada
    noticia del periodo para tener el texto entero (el RSS lo traía en la
    descripción; el listado solo trae un resumen de una línea).
    """

    name = "codem"
    probe_url = CODEM_SECCIONES[0][1]

    def probe_content_count(self) -> Optional[int]:
        return self._probe_count_selector(self.probe_url, _SELECTOR_NOTICIA)

    def fetch(self, since_date: date) -> list[RawItem]:
        items: list[RawItem] = []
        for etiqueta, url in CODEM_SECCIONES:
            items.extend(self._leer_seccion(etiqueta, url, since_date))
        logger.info("CODEM: %d items relevantes encontrados (todas las secciones)", len(items))
        return items

    def _leer_seccion(self, etiqueta: str, url: str, since_date: date) -> list[RawItem]:
        sesion = requests.Session()
        sesion.headers.update(self._default_headers())
        try:
            resp = sesion.get(url, timeout=LISTADO_TIMEOUT)
            comprobar_respuesta(resp)
        except Exception as exc:
            logger.warning("CODEM [%s] error en el listado: %s", etiqueta, exc)
            self.last_errors.append(f"{etiqueta}: {exc}")
            return []

        noticias: list[tuple[dict, date]] = []
        pagina = 1
        while True:
            filas = _parse_listado(resp.text)
            if not filas:
                if pagina == 1:
                    msg = f"{etiqueta}: el listado llegó sin noticias (¿ha cambiado la web?)"
                    logger.warning("CODEM %s", msg)
                    self.last_errors.append(msg)
                break

            fechas: list[date] = []
            for fila in filas:
                fecha = _parse_fecha(fila["fecha"])
                if fecha is None:
                    msg = f"{etiqueta}: fecha ilegible «{fila['fecha']}» en «{fila['titulo'][:60]}»"
                    logger.warning("CODEM %s", msg)
                    self.last_errors.append(msg)
                    continue
                fechas.append(fecha)
                if fecha >= since_date:
                    noticias.append((fila, fecha))

            # El listado va de la más nueva a la más vieja: si la más vieja de
            # esta página ya es anterior al periodo, no hace falta la siguiente.
            if not fechas or min(fechas) < since_date:
                break
            if pagina >= MAX_PAGINAS:
                logger.warning(
                    "CODEM [%s]: tope de %d páginas; puede faltar lo anterior al %s",
                    etiqueta, MAX_PAGINAS, min(fechas).isoformat(),
                )
                break
            formulario = _formulario_siguiente(resp.text)
            if formulario is None:  # última página
                break
            try:
                resp = sesion.post(url, data=formulario, timeout=LISTADO_TIMEOUT)
                comprobar_respuesta(resp)
            except Exception as exc:
                msg = f"{etiqueta} página {pagina + 1}: {exc}"
                logger.warning("CODEM [%s] error: %s", etiqueta, msg)
                self.last_errors.append(msg)
                break
            pagina += 1

        items: list[RawItem] = []
        claves = get_active_profile().fast_keywords
        for fila, fecha in noticias:
            cuerpo = self._texto_ficha(sesion, fila["url"], etiqueta)
            texto = cuerpo or fila["resumen"]
            combinado = normalize(f"{fila['titulo']} {texto}")
            if not any(kw in combinado for kw in claves):
                continue
            items.append(
                RawItem(
                    source=self.name,
                    url=fila["url"],
                    title=fila["titulo"],
                    date=fecha,
                    text=texto,
                    extra={"feed": etiqueta},
                )
            )

        logger.info(
            "CODEM [%s]: %d items relevantes (%d noticias en el periodo, %d páginas)",
            etiqueta, len(items), len(noticias), pagina,
        )
        return items

    def _texto_ficha(self, sesion, url: str, etiqueta: str) -> Optional[str]:
        """Texto entero de la noticia, o None si no se pudo leer (entonces
        se usa el resumen del listado y el fallo queda en `last_errors`)."""
        from bs4 import BeautifulSoup

        try:
            resp = sesion.get(url, timeout=FICHA_TIMEOUT)
            comprobar_respuesta(resp)
        except Exception as exc:
            logger.warning("CODEM [%s]: no se pudo abrir la noticia %s: %s", etiqueta, url, exc)
            self.last_errors.append(f"{etiqueta} noticia: {exc}")
            return None
        cuerpo = BeautifulSoup(resp.text, "lxml").select_one(_SELECTOR_CUERPO_FICHA)
        if cuerpo is None:
            msg = f"{etiqueta}: la noticia {url} llegó sin cuerpo (¿ha cambiado la web?)"
            logger.warning("CODEM %s", msg)
            self.last_errors.append(msg)
            return None
        return cuerpo.get_text(" ", strip=True)


def _parse_listado(html: str) -> list[dict]:
    """Noticias de una página del listado: título, URL absoluta, fecha (texto)
    y resumen. La URL es la de la ficha con su `Cod`, que no cambia: sirve de
    enlace y de clave de deduplicación."""
    from bs4 import BeautifulSoup

    soup = BeautifulSoup(html, "lxml")
    filas: list[dict] = []
    for li in soup.select(_SELECTOR_NOTICIA):
        enlace = li.select_one("a[id$=hreInformacion]")
        if enlace is None or not enlace.get("href"):
            continue
        fecha = li.select_one("span.Fecha")
        resumen = li.select_one("p[id$=pResumen]")
        filas.append({
            "titulo": enlace.get_text(" ", strip=True),
            "url": urljoin(CODEM_WEB + "/", enlace["href"]),
            "fecha": fecha.get_text(strip=True) if fecha is not None else "",
            "resumen": resumen.get_text(" ", strip=True) if resumen is not None else "",
        })
    return filas


def _parse_fecha(texto: str) -> Optional[date]:
    m = _RE_FECHA.search(texto or "")
    if not m:
        return None
    try:
        return date(int(m.group(3)), int(m.group(2)), int(m.group(1)))
    except ValueError:
        return None


def _formulario_siguiente(html: str) -> Optional[dict]:
    """Campos del formulario para pedir la página siguiente, o None si no hay
    botón «Siguiente» (última página)."""
    from bs4 import BeautifulSoup

    soup = BeautifulSoup(html, "lxml")
    boton = soup.find("input", attrs={"name": _BOTON_SIGUIENTE})
    if boton is None or boton.has_attr("disabled"):
        return None
    campos = {
        el["name"]: el.get("value", "")
        for el in soup.select("input[type=hidden][name]")
    }
    campos["__EVENTTARGET"] = _BOTON_SIGUIENTE
    campos["__EVENTARGUMENT"] = ""
    return campos
