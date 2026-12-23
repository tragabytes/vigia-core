"""DetailWatcher genérico — vigila páginas de detalle de items "vivos".

Problema que resuelve:
los listing parsers (canal_isabel_ii, universidades_madrid, sap_successfactors,
ciemat, etc.) detectan ALTAS de procesos al ver una fila nueva en su listado.
Pero los UPDATES posteriores del proceso (apertura de plicas, lista provisional
de admitidos, examen, calificaciones) viven en sub-páginas que el listing
parser no mira. Hasta ahora cubríamos este gap caso por caso con hash-watchers
ad-hoc (`cm_ficha_enfermeria`, `isciii`, `canal_isabel_ii_calendario`).

El DetailWatcher generaliza el patrón:

1. Lee de BD todos los items "vivos" (deadline futuro, o sin deadline pero
   descubiertos recientemente).
2. Para cada `(source, url)` único hace GET + extrae texto limpio
   + calcula `sha1(body)[:10]`.
3. Compara contra la fila correspondiente en `detail_snapshots`.
4. Si NO había snapshot previo (primera vez que vemos esta URL): guarda el
   snapshot SIN emitir alerta (modo "seed" implícito). Esto evita un primer
   run que emita decenas de snapshots de procesos ya conocidos.
5. Si había snapshot y el hash difiere: actualiza la fila y emite un
   `RawItem` con `[snapshot <hash>]` en el título — entra al pipeline normal
   (extractor → enricher → notifier).
6. Si el hash coincide: nada.

El `source` del RawItem emitido es el `source` original del item de BD (no
"detail_watcher"). Así el dashboard agrupa los snapshots con su parser de
origen y el usuario reconoce de qué proceso viene la alerta.

Sources excluidos (`EXCLUDED_SOURCES`):
- BOE/BOCM/CODEM: el item ES el detalle, no hay sub-página dinámica que vigilar.
- BOAM/Ayto Madrid/Metro Madrid/Administración GOB: stubs por WAF, GET fallará.
- `workday`: desde el 16/11/2026, Cloudflare contesta a los servidores con su
  comprobación anti-robots (429), también en la página de cada oferta: el
  vigilante releía cada día la misma oferta guardada y fallaba (D64).
- `ciemat`: el cert de www.ciemat.es no envía el intermedio, así que el GET
  genérico (verify=True por defecto) revienta con SSLError en cada run. La
  fuente está además desactivada en el perfil; excluirla aquí evita el ruido.
- Hash-watchers dedicados (`cm_ficha_enfermeria`, `isciii`,
  `canal_isabel_ii_calendario`): ya emiten sus propios snapshots con selector
  específico — vigilarlos otra vez aquí duplicaría snapshots ruidosos.
- `datos_madrid`: API CKAN JSON, no HTML.
- `epreselec`: su enlace por oferta devuelve el listado entero de la empresa
  (mismo problema que las URLs sintéticas de abajo).

URLs sintéticas (`<listado>#<sha1[:12]>`, las que generan
`universidades_madrid` / `aena` / `las_rozas` cuando el item no tiene enlace
propio) tampoco se vigilan (`_SYNTHETIC_URL_RE`): el servidor ignora el
fragmento y devuelve el LISTADO entero, así que cualquier vecino que cambie
saltaría como "actualización" del item. Caso real: 19 "ACTUALIZACIÓN" de la
UAM (jun-sep 2026) sobre convocatorias ajenas a la de Enfermería que motivó
el item.

Portales SPA (`_SPA_HOSTS`, p.ej. `convocatorias.rtve.es`): su HTML sin JS es
un shell vacío, así que el GET da "cuerpo vacío tras limpieza" en cada run y
ensucia el dashboard con un error diario. Se saltan por host; el resto de URLs
de la misma fuente (p.ej. el PDF de bases de RTVE) se siguen vigilando.

Coste estimado: ~20-50 URLs vivas × 1 GET (~20-30s adicionales con
ThreadPoolExecutor max_workers=4 + timeout 20s por URL).
"""
from __future__ import annotations

import hashlib
import logging
import re
from concurrent.futures import ThreadPoolExecutor, as_completed
from dataclasses import dataclass
from datetime import date, datetime, timezone
from typing import Optional
from urllib.parse import urlparse

import requests

from vigia.config import USER_AGENT
from vigia.profile import get_active_profile
from vigia.sources._html import extract_clean_text
from vigia.sources.base import RawItem, comprobar_respuesta
from vigia.storage import Storage

logger = logging.getLogger(__name__)

# Cascada genérica de selectores. Acepta páginas Drupal, Liferay, layouts
# clásicos con `<main>` o `<article>`, y portales sin tags semánticos.
DEFAULT_BODY_SELECTORS = (
    "main",
    "article",
    "#main-content",
    "section#content",
    "div#content",
    "body",
)

# Sources cuyo `url` original ya es el detalle (no hay sub-página que
# evolucione), o que sabemos bloqueados por WAF, o cuyo GET genérico falla
# siempre, o que ya tienen hash-watcher dedicado.
EXCLUDED_SOURCES = frozenset({
    # item == detalle (no aporta vigilar de nuevo):
    "boe", "bocm", "codem", "datos_madrid",
    # WAF / stubs:
    "boam", "ayuntamiento_madrid", "metro_madrid", "administracion_gob",
    # Anti-robots de Cloudflare a los servidores desde el 16/11/2026, también
    # en la página de cada oferta (D64):
    "workday",
    # GET genérico inviable: el cert de www.ciemat.es no envía el intermedio,
    # así que el GET con verify=True (default) revienta con SSLError en cada
    # run. La fuente ciemat está además desactivada (ver _default_profile);
    # esto evita el ruido SSL del watcher sobre ofertas ciemat ya guardadas.
    "ciemat",
    # ePreselec no tiene página por oferta: `Ofertas.aspx?idOferta=N` devuelve
    # el listado entero de la empresa, así que cualquier alta o baja en otra
    # provincia saltaba como «actualización» de cada oferta vigilada (53 avisos
    # de SPMAS que eran 4 ofertas, nov-dic 2026). Una oferta privada no tiene
    # fases que seguir.
    "epreselec",
    # La dirección de cada plaza de Las Rozas es el listado entero con un ancla
    # (`#PI-03/2024`): un cambio en cualquiera de las otras 55 saldría como una
    # novedad de la suya. La fuente ya relee cada día la tabla de cada proceso.
    "las_rozas",
    # hash-watchers dedicados (ya emiten sus snapshots):
    "cm_ficha_enfermeria", "isciii", "canal_isabel_ii_calendario",
})

FETCH_TIMEOUT = 20
MAX_BODY_BYTES = 16 * 1024  # cap defensivo al persistir el body
MAX_WORKERS = 4
# Días seguidos con 404/410 para dejar de pedir una página.
DIAS_RETIRADA = 3

# URL sintética `<listado>#<sha1[:12]>`: apunta al listado, no a un detalle.
# Ver docstring del módulo.
_SYNTHETIC_URL_RE = re.compile(r"#[0-9a-f]{12}$")

# Hosts SPA cuyo HTML sin JS está vacío. Ver docstring del módulo.
_SPA_HOSTS = frozenset({"www.convocatorias.rtve.es", "convocatorias.rtve.es"})


@dataclass
class _FetchResult:
    """Resultado de la fase paralela (HTTP + extract + hash). Sin BD."""
    source: str
    url: str
    titulo: str
    body: str
    new_hash: str


class DetailWatcher:
    """Vigila páginas de detalle de items vivos. Ver docstring del módulo."""

    def __init__(
        self,
        storage: Storage,
        excluded_sources: frozenset = EXCLUDED_SOURCES,
        body_selectors: tuple = DEFAULT_BODY_SELECTORS,
        timeout: int = FETCH_TIMEOUT,
        max_workers: int = MAX_WORKERS,
    ) -> None:
        self.storage = storage
        self.excluded_sources = excluded_sources
        self.body_selectors = body_selectors
        self.timeout = timeout
        self.max_workers = max_workers
        self.last_errors: list[str] = []
        self._no_existe: set[str] = set()

    def run(self) -> list[RawItem]:
        """Punto de entrada — devuelve RawItems para inyectar en el pipeline.

        Dos fases:
          1. **Paralela** (`_fetch_and_hash`): GET + body limpio + sha1.
             Sin acceso a Storage. ThreadPoolExecutor seguro.
          2. **Secuencial** (`_compare_and_emit`): compara con
             `detail_snapshots`, upsert si difiere, emite RawItem.
             Sólo el thread principal toca la conexión SQLite — evita
             el error "SQLite objects can only be used in the thread
             they were created in".
        """
        targets = self.storage.iter_live_items_for_detail_watch(
            excluded_sources=self.excluded_sources,
            days_after_deadline=get_active_profile().seguir_tras_plazo_dias,
        )
        # URLs sintéticas: el GET devolvería el listado entero, no un
        # detalle. Ver docstring del módulo.
        n_synthetic = sum(
            1 for _, url, _ in targets if _SYNTHETIC_URL_RE.search(url)
        )
        if n_synthetic:
            targets = [
                t for t in targets if not _SYNTHETIC_URL_RE.search(t[1])
            ]
            logger.info(
                "DetailWatcher: %d URLs sintéticas de listado saltadas",
                n_synthetic,
            )
        n_spa = sum(1 for _, url, _ in targets if urlparse(url).hostname in _SPA_HOSTS)
        if n_spa:
            targets = [
                t for t in targets if urlparse(t[1]).hostname not in _SPA_HOSTS
            ]
            logger.info("DetailWatcher: %d URLs de portal SPA saltadas", n_spa)
        if not targets:
            logger.info("DetailWatcher: 0 items vivos para vigilar")
            return []

        # Páginas que la web ha retirado (404/410 varios días seguidos).
        retiradas = {
            url for url, r in self.storage.get_rachas("detalle").items()
            if r["dias"] >= DIAS_RETIRADA
        }
        n_antes = len(targets)
        targets = [t for t in targets if t[1] not in retiradas]
        if len(targets) < n_antes:
            logger.info(
                "DetailWatcher: %d páginas retiradas por la web, ya no se vigilan",
                n_antes - len(targets),
            )
        if not targets:
            return []

        logger.info("DetailWatcher: %d URLs a vigilar", len(targets))
        self._no_existe = set()

        # Fase 1: fetch paralelo (sin BD).
        fetched: list[_FetchResult] = []
        with ThreadPoolExecutor(max_workers=self.max_workers) as pool:
            futures = {
                pool.submit(self._fetch_and_hash, source, url, titulo):
                    (source, url)
                for source, url, titulo in targets
            }
            for fut in as_completed(futures):
                source, url = futures[fut]
                try:
                    result = fut.result()
                    if result is not None:
                        fetched.append(result)
                except Exception as exc:
                    msg = f"{source} {url}: {exc}"
                    logger.warning("DetailWatcher inesperado: %s", msg)
                    self.last_errors.append(msg)

        # Fase 2: compare + upsert + emit (secuencial, BD).
        for url in self._no_existe:
            self.storage.anotar_resultado("detalle", url, "404/410")
        for fr in fetched:
            self.storage.anotar_resultado("detalle", fr.url, None)
        new_raw_items: list[RawItem] = []
        for fr in fetched:
            raw = self._compare_and_emit(fr)
            if raw is not None:
                new_raw_items.append(raw)

        logger.info(
            "DetailWatcher: %d snapshots nuevos emitidos, %d errores",
            len(new_raw_items), len(self.last_errors),
        )
        return new_raw_items

    def _fetch_and_hash(
        self, source: str, url: str, titulo: str
    ) -> Optional[_FetchResult]:
        """Paralelizable: GET + body limpio + sha1. SIN acceso a Storage.

        Registra fallos en `last_errors` (la lista no necesita
        sincronización porque sólo se hacen `append`, atómicos en CPython
        bajo el GIL).
        """
        try:
            resp = requests.get(
                url,
                headers={"User-Agent": USER_AGENT},
                timeout=self.timeout,
            )
            comprobar_respuesta(resp)
        except Exception as exc:
            # Con anti-robots basta el motivo: la URL ya va delante.
            msg = f"{source} {url}: {getattr(exc, 'motivo', None) or exc}"
            logger.warning("DetailWatcher GET: %s", msg)
            self.last_errors.append(msg)
            respuesta = getattr(exc, "response", None)
            if getattr(respuesta, "status_code", None) in (404, 410):
                self._no_existe.add(url)
            return None

        # Texto plano (separador espacio) para el HASH: estable entre runs.
        hash_body = extract_clean_text(
            resp.text, target_selectors=self.body_selectors
        )
        if not hash_body.strip():
            msg = f"{source} {url}: cuerpo vacío tras limpieza"
            logger.warning("DetailWatcher body: %s", msg)
            self.last_errors.append(msg)
            return None

        # Texto ESTRUCTURADO (líneas) para el body emitido/persistido: el
        # diff_summarizer compara por líneas; un cuerpo de una sola línea
        # enmascara las novedades reales tras "Última actualización" y las
        # suprime como cosméticas (mismo bug que en _hash_watcher).
        structured_body = extract_clean_text(
            resp.text, target_selectors=self.body_selectors,
            separator="\n", collapse_lines=True,
        )

        # Cap defensivo (16 KB): el hash sobre el plano (estable), el body
        # persistido sobre el estructurado.
        if len(hash_body.encode("utf-8")) > MAX_BODY_BYTES:
            logger.info(
                "DetailWatcher: body de %s excede %d bytes, truncando",
                url, MAX_BODY_BYTES,
            )
            hash_body = hash_body.encode("utf-8")[:MAX_BODY_BYTES].decode(
                "utf-8", errors="ignore"
            )
        if len(structured_body.encode("utf-8")) > MAX_BODY_BYTES:
            structured_body = structured_body.encode("utf-8")[:MAX_BODY_BYTES].decode(
                "utf-8", errors="ignore"
            )

        new_hash = hashlib.sha1(hash_body.encode("utf-8")).hexdigest()[:10]
        return _FetchResult(
            source=source, url=url, titulo=titulo,
            body=structured_body, new_hash=new_hash,
        )

    def _compare_and_emit(self, fr: _FetchResult) -> Optional[RawItem]:
        """Secuencial: usa Storage. Devuelve RawItem si hay snapshot nuevo
        a notificar, `None` si no hay cambio o era seed."""
        prev = self.storage.get_detail_snapshot(fr.url)
        now_iso = datetime.now(timezone.utc).replace(tzinfo=None).isoformat()

        if prev is None:
            # Seed implícito: primera vez que vemos esta URL. Guardamos
            # el snapshot pero no alertamos — el usuario ya conocía este
            # proceso vía su parser original.
            self.storage.upsert_detail_snapshot(fr.url, fr.new_hash, fr.body, now_iso)
            logger.debug("DetailWatcher seed: %s [%s]", fr.url, fr.new_hash)
            return None

        prev_hash = prev[0]
        if prev_hash == fr.new_hash:
            return None  # sin cambios

        # Cambio detectado: persistimos y emitimos.
        self.storage.upsert_detail_snapshot(fr.url, fr.new_hash, fr.body, now_iso)
        logger.info(
            "DetailWatcher snapshot %s → %s en %s",
            prev_hash, fr.new_hash, fr.url,
        )

        # Título: reutiliza el del item original (truncado) para que el
        # usuario reconozca el proceso, más el marcador [snapshot XXX].
        # El extractor matchea sobre normalize(title + text), así que si
        # el título original incluye "Enfermería del Trabajo" — que es la
        # razón por la que este item estaba en BD — el snapshot pasará.
        snapshot_title = self._build_snapshot_title(fr.titulo, fr.new_hash)

        return RawItem(
            source=fr.source,  # source original del item, no "detail_watcher"
            url=fr.url,
            title=snapshot_title,
            date=date.today(),
            text=fr.body,
            # `previous_body`: con qué comparar para decir qué ha cambiado. En el
            # primer cambio de una página, `items` no guarda el texto anterior.
            extra={"detected_by": "detail_watcher", "previous_hash": prev_hash,
                   "previous_body": prev[1]},
        )

    @staticmethod
    def _build_snapshot_title(original_title: str, new_hash: str) -> str:
        # Limpia un eventual `[snapshot XXX]` previo del título (si el item
        # original venía de otro hash-watcher) para no acumular marcadores.
        import re
        cleaned = re.sub(r"\s*\[snapshot [0-9a-f]+\]\s*$", "", original_title)
        # Cap a 150 chars para no inflar el title (Telegram tiene su propio
        # límite, y los snapshots de items con título largo quedaban ilegibles).
        cleaned = cleaned[:150].rstrip()
        return f"{cleaned} [snapshot {new_hash}]"
