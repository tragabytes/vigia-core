"""
Clase abstracta base para todas las fuentes.
"""
from __future__ import annotations

import logging
import time
from abc import ABC, abstractmethod
from dataclasses import dataclass, field
from datetime import date, timedelta
from typing import Optional

import requests

logger = logging.getLogger(__name__)


class BloqueoAntirobots(requests.HTTPError):
    """La web contestó con su comprobación anti-robots en vez de con el
    contenido. Hereda de `HTTPError` para que los `except` que ya había la
    sigan cogiendo: solo cambia el mensaje, que dice lo que pasa de verdad.
    `motivo` es el texto sin la URL."""

    def __init__(self, motivo: str, url: str = "", response=None) -> None:
        super().__init__(f"{motivo}: {url}" if url else motivo, response=response)
        self.motivo = motivo


def motivo_antirobots(resp) -> Optional[str]:
    """Texto legible si `resp` es una comprobación anti-robots conocida; si
    no, None.

    Reconoce la de Cloudflare: cabecera `cf-mitigated: challenge`, con
    cualquier código (Workday la sirve como 429 desde el 16/11/2026; Colejobs,
    como 403). Sin esto el probe decía «posible parser roto», el log «429 Too
    Many Requests», y Workday pasó cinco semanas sin leerse sin que nadie lo
    viera (D63).
    """
    headers = getattr(resp, "headers", None)
    valor = headers.get("cf-mitigated") if hasattr(headers, "get") else None
    if isinstance(valor, str) and valor.strip().lower() == "challenge":
        return f"bloqueada por el anti-robots de Cloudflare (HTTP {resp.status_code})"
    return None


def comprobar_respuesta(resp) -> None:
    """`resp.raise_for_status()` que distingue el anti-robots: lanza
    `BloqueoAntirobots` si la respuesta es una comprobación anti-robots y, si
    no, hace lo de siempre."""
    motivo = motivo_antirobots(resp)
    if motivo:
        raise BloqueoAntirobots(motivo, getattr(resp, "url", "") or "", response=resp)
    resp.raise_for_status()


# Días que se repiten antes de la última lectura buena de un listado: lo que salió ese
# mismo día, ya leído, o el anterior con la fecha atrasada.
_MARGEN_LISTADO = timedelta(days=2)

# Segundos entre intentos de `con_reintento` (3 intentos en total).
_ESPERAS_REINTENTO = (2, 5)


def con_reintento(pedir):
    """Llama a `pedir()` y la repite si la conexión se corta o no responde.

    Solo ante fallos de red (conexión cortada, timeout, respuesta a medias):
    un 4xx, un 5xx o el anti-robots se dejan pasar tal cual, porque insistir no
    los arregla. Casi todos los errores de los dailies de oct-dic 2026 fuera de
    los bloqueos eran cortes sueltos que respondían bien un segundo después.
    """
    for espera in _ESPERAS_REINTENTO + (None,):
        try:
            return pedir()
        except (requests.ConnectionError, requests.Timeout,
                requests.exceptions.ChunkedEncodingError):
            if espera is None:
                raise
            time.sleep(espera)


def dias_de_boletin(desde: date, hoy: date, pendientes=()) -> list[date]:
    """Los boletines que hay que pedir: los de lunes a sábado desde `desde` y los que
    otros días no se pudieron leer.

    El BOE y el BOCM salen también los sábados: por saltárselos se perdió la EGOA de
    Sanidad y Consumo, BOE-A-2025-26156, del sábado 20/12/2025."""
    ventana = (desde + timedelta(days=n) for n in range((hoy - desde).days + 1))
    return sorted({*pendientes, *(d for d in ventana if d.weekday() != 6)})


def errores_por_dia(dias: list, errores: list) -> dict:
    """`{día: su primer error}`. El error de un boletín empieza por su día
    («2026-12-24: …»); el que no, es de la fuente entera y vale para todos."""
    pedidos, por_dia = [d.isoformat() for d in dias], {}
    for error in errores:
        dia, _, motivo = error.partition(": ")
        if dia in pedidos:
            por_dia.setdefault(dia, motivo)
        else:
            por_dia.update({d: error for d in pedidos if d not in por_dia})
    return por_dia


@dataclass
class RawItem:
    """
    Resultado crudo devuelto por una fuente antes de pasar por el extractor.

    El campo `text` contiene todo el texto relevante para aplicar las reglas
    de matching (título + descripción + cuerpo si está disponible).

    El flujo previsto es:
        sources/*.py  →  extractor.py  →  [future enricher.py]  →  notifier.py

    El extractor recibe RawItem y devuelve Item (o None si no hay match).
    El enricher, cuando exista, recibirá Item y devolverá Item enriquecido.
    """
    source: str
    url: str
    title: str
    date: date
    text: str = ""                   # texto adicional para matching (resumen, cuerpo…)
    extra: dict = field(default_factory=dict)  # metadatos opcionales por fuente


class Source(ABC):
    """
    Interfaz común para todas las fuentes de datos.

    Subclases deben implementar únicamente `fetch`.
    """

    name: str = ""  # identificador corto, p.ej. "boe", "bocm"

    # Las que se leen boletín a boletín (BOE, BOCM). main.py apunta cuáles no ha podido
    # leer y los pide otra vez, en `pendientes`, aunque ya no sean de estos días.
    por_dias: bool = False
    pendientes: tuple = ()

    # Los portales de empleo enseñan todo lo que está abierto, no lo de estos días
    # (spec 011). `leidos` = {listado: último día que se leyó bien}: lo pone main.py;
    # None = no consta, y vale la ventana de siempre.
    leidos: Optional[dict] = None

    def listados(self) -> tuple:
        """Los listados de ofertas abiertas que lee la fuente, por su nombre. Vacío =
        no es un portal así."""
        return ()

    def desde(self, listado: str, since_date: date) -> date:
        """Desde cuándo mirar `listado`. Uno nuevo se mira entero: la bolsa 26/27 del
        CEU llevaba un mes abierta cuando se encendió su portal, y no se avisó nunca.
        El que vuelve de una avería, desde la última vez que se leyó."""
        if self.leidos is None:
            return since_date
        ultimo = self.leidos.get(listado)
        if ultimo is None:
            logger.info("%s: «%s» es nuevo, se mira todo lo que tiene abierto",
                        self.name, listado)
            return date.min
        return min(since_date, ultimo - _MARGEN_LISTADO)

    def __init__(self) -> None:
        self.logger = logging.getLogger(f"vigia.sources.{self.name}")
        # Los listados leídos enteros en esta lectura, y con alguna oferta: uno vacío
        # puede ser un bloqueo.
        self.leidos_hoy: set = set()
        # Errores no bloqueantes detectados durante fetch() (HTTP 4xx/5xx,
        # parsing fallido, etc.). main.py los recoge tras la ejecución y los
        # incluye en la notificación de Telegram para que las caídas de
        # fuentes sean visibles sin tener que mirar los logs de Actions.
        self.last_errors: list[str] = []

    # URL representativa para el probe de salud. Cada fuente activa debe
    # declarar una. Las fuentes-stub (Metro, administracion.gob) la dejan
    # como None y devuelven "skipped" desde probe().
    probe_url: Optional[str] = None

    @abstractmethod
    def fetch(self, since_date: date) -> list[RawItem]:
        """
        Obtiene ítems publicados a partir de `since_date`.

        Debe ser tolerante a fallos: si una operación parcial falla, capturarla
        con `try/except`, hacer `logger.warning(...)` Y añadir un mensaje a
        `self.last_errors` para que sea reportado en la notificación. Solo
        levantar la excepción si el fallo impide cualquier extracción útil.
        """

    def probe(self, timeout: int = 10) -> dict:
        """
        Comprobación ligera de salud de la fuente: hace un HEAD/GET a
        `probe_url` y devuelve un dict con el resultado.

        Útil para detectar URLs caídas o cambiadas sin necesidad de bajar
        contenido pesado ni parsear nada. Se ejecuta como paso del workflow
        diario en GitHub Actions y los resultados quedan en los logs.

        Devuelve:
            {
              "name":   nombre de la fuente,
              "status": "ok" | "error" | "skipped",
              "code":   código HTTP (si aplica),
              "url":    URL probada,
              "detail": mensaje legible,
            }
        """
        if not self.probe_url:
            return {
                "name": self.name,
                "status": "skipped",
                "code": None,
                "url": None,
                "detail": "fuente sin probe_url (stub o cobertura delegada)",
            }

        # Algunos servidores no aceptan HEAD; si HEAD falla con 4xx/5xx no
        # asumimos caída — caemos a un GET ligero con `stream=True` para no
        # bajarnos el cuerpo.
        try:
            resp = requests.head(
                self.probe_url,
                headers=self._default_headers(),
                timeout=timeout,
                allow_redirects=True,
            )
            if resp.status_code >= 400:
                # Reintento con GET (algunos servidores rechazan HEAD).
                resp = requests.get(
                    self.probe_url,
                    headers=self._default_headers(),
                    timeout=timeout,
                    allow_redirects=True,
                    stream=True,
                )
                resp.close()
        except Exception as exc:
            return {
                "name": self.name,
                "status": "error",
                "code": None,
                "url": self.probe_url,
                "detail": str(exc),
            }

        # Anti-robots antes que el código: con él, el 429 o el 403 no son un
        # límite ni una URL caída, y el 200 no es el contenido (D63).
        motivo = motivo_antirobots(resp)
        if motivo:
            return {
                "name": self.name,
                "status": "error",
                "code": resp.status_code,
                "url": self.probe_url,
                "detail": motivo,
            }

        if resp.status_code >= 400:
            return {
                "name": self.name,
                "status": "error",
                "code": resp.status_code,
                "url": self.probe_url,
                "detail": resp.reason,
            }

        # HTTP OK: validación de contenido opcional (anti "probe ≠ runtime",
        # CLAUDE.md regla 5). Si la fuente implementa `probe_content_count()`
        # y devuelve 0, el selector/regex no rinde nada aunque la URL responda
        # 200 → parser roto / estructura cambiada.
        try:
            count = self.probe_content_count()
        except Exception as exc:
            return {
                "name": self.name,
                "status": "error",
                "code": resp.status_code,
                "url": self.probe_url,
                "detail": (str(exc) if isinstance(exc, BloqueoAntirobots)
                           else f"content-check falló: {exc}"),
            }
        if count == 0:
            # Fuentes con varios listados dicen cuál está vacío: `url` es solo
            # `probe_url` y puede no ser el roto. Si alguno estaba bloqueado
            # por el anti-robots, eso va delante: no es un parser roto (D63).
            bloqueados = getattr(self, "probe_blocked_listings", None) or {}
            empty = [
                u for u in (getattr(self, "probe_empty_listings", None) or [])
                if u not in bloqueados
            ]
            if bloqueados:
                detail = "; ".join(sorted(set(bloqueados.values())))
                detail += " — listados: " + ", ".join(bloqueados)
                if empty:
                    detail += " — vacíos: " + ", ".join(empty)
            else:
                detail = "HTTP OK pero el selector no devolvió elementos (posible parser roto)"
                if empty:
                    detail += " — listados vacíos: " + ", ".join(empty)
            return {
                "name": self.name,
                "status": "error",
                "code": resp.status_code,
                "url": self.probe_url,
                "detail": detail,
            }

        return {
            "name": self.name,
            "status": "ok",
            "code": resp.status_code,
            "url": self.probe_url,
            "detail": "",
        }

    def probe_content_count(self) -> Optional[int]:
        """Nº de contenedores CRUDOS que el selector de listado devuelve hoy.

        Override opcional para el health-check reforzado (anti "probe ≠
        runtime"): `None` (default) = el probe solo valida HTTP (comportamiento
        histórico); `0` = el selector no rinde nada (parser roto / estructura
        cambiada) y el probe lo marca `error`. Se cuentan contenedores CRUDOS
        —antes del filtro fast-keyword— para no confundir "parser roto" (0
        filas) con "0 ofertas relevantes hoy".

        Las fuentes con varios listados anotan los vacíos en
        `self.probe_empty_listings` (lista de URLs) y, si saben que alguno lo
        está porque lo bloquea el anti-robots, `self.probe_blocked_listings`
        (URL → `BloqueoAntirobots.motivo`), para que el probe no lo dé por
        parser roto.
        """
        return None

    def _probe_count_selector(
        self,
        url: str,
        selector: str,
        exclude_classes: tuple[str, ...] = (),
        timeout: int = 15,
    ) -> int:
        """Helper para `probe_content_count` en fuentes con selector CSS: hace
        GET a `url` y cuenta los elementos que casan `selector`, descartando
        los que lleven alguna de `exclude_classes`."""
        from bs4 import BeautifulSoup

        resp = requests.get(
            url, headers=self._default_headers(), timeout=timeout,
        )
        comprobar_respuesta(resp)
        soup = BeautifulSoup(resp.text, "lxml")
        excl = set(exclude_classes)
        count = 0
        for el in soup.select(selector):
            if excl and (set(el.get("class") or []) & excl):
                continue
            count += 1
        return count

    def _default_headers(self) -> dict[str, str]:
        from vigia.config import USER_AGENT
        return {"User-Agent": USER_AGENT}
