"""
Tareas de mantenimiento sobre la BD ya poblada.

Se ejecutan vía `python -m vigia.main --maintenance` (o el workflow
`maintenance.yml`) cuando queremos rebobinar el clasificador después de
afinar `CATEGORY_HINTS`, o aplicar lógica nueva sobre los items históricos.

Estas operaciones nunca corren en el cron diario porque solo cambian datos
ya guardados; el cron normal solo procesa hallazgos nuevos.
"""
from __future__ import annotations

import logging
import time
from datetime import date, datetime
from typing import Optional

from vigia import bases, enlaces, procesos
from vigia.config import normalize
from vigia.extractor import _classify
from vigia.sources._html import extract_clean_text
from vigia.storage import Storage

logger = logging.getLogger(__name__)


def purgar_snapshots_de_urls_sinteticas(storage: Storage) -> int:
    """Borra los snapshots del DetailWatcher emitidos sobre URLs sintéticas.

    Una URL sintética (`<listado>#<sha1[:12]>`; ver `universidades_madrid`,
    `aena`, `las_rozas`) apunta al listado entero, no a un detalle: cada
    cambio de cualquier vecino generaba una fila `[snapshot …]` y un aviso
    de "ACTUALIZACIÓN" ajeno al item. Caso real UAM (jun-sep 2026): 34
    filas repetidas en el dashboard y 19 avisos. El DetailWatcher ya no
    vigila esas URLs (`_SYNTHETIC_URL_RE`); esta tarea limpia lo acumulado.

    Borra solo las filas con `[snapshot` en el título **y** URL sintética
    (la fila original del item se conserva) y el snapshot de
    `detail_snapshots` de esas URLs. Idempotente: la segunda pasada borra 0.
    Devuelve el nº de items borrados.
    """
    from vigia.watchers.detail_watcher import _SYNTHETIC_URL_RE

    rows = list(
        storage._conn.execute(
            "SELECT id_hash, url FROM items WHERE titulo LIKE '%[snapshot %'"
        )
    )
    victimas = [
        (id_hash, url) for id_hash, url in rows if _SYNTHETIC_URL_RE.search(url)
    ]
    if not victimas:
        return 0

    urls = sorted({url for _, url in victimas})
    storage._conn.executemany(
        "DELETE FROM items WHERE id_hash = ?",
        [(id_hash,) for id_hash, _ in victimas],
    )
    storage._conn.executemany(
        "DELETE FROM detail_snapshots WHERE url = ?", [(u,) for u in urls]
    )
    storage._conn.commit()
    for url in urls:
        logger.info("Purgados snapshots de URL sintética %s", url)
    return len(victimas)


def reclassify_all(storage: Storage) -> int:
    """Recategoriza todos los items aplicando `_classify(normalize(titulo))`.

    Devuelve el nº de items cuya categoría ha cambiado. Útil tras ampliar
    `CATEGORY_HINTS` para que un caso histórico (p.ej. "Bolsa única de
    empleo temporal") deje de estar en `otro` y pase a la categoría real.

    Limitación conocida: usamos solo el título porque no persistimos el
    `raw_text` de la fuente. Si la categoría correcta dependía del cuerpo
    del documento (PDF del BOCM, p.ej.) y no del título, el reclasificador
    no podrá corregirla. En la práctica el título suele tener las pistas.
    """
    rows = storage.iter_all_items()
    n_changed = 0
    for id_hash, titulo, current_cat in rows:
        new_cat = _classify(normalize(titulo))
        if new_cat != current_cat:
            storage.update_categoria(id_hash, new_cat)
            logger.info(
                "Reclasificado %s: %s → %s (titulo=%.60s)",
                id_hash, current_cat, new_cat, titulo,
            )
            n_changed += 1
    return n_changed


def recalcular_fechas_comunidad_madrid(storage: Storage) -> tuple[int, int]:
    """Recalcula la fecha de publicación de items de Comunidad de Madrid.

    Aplica la cascada `detalle → año del título → today()` definida en
    `ComunidadMadridSource.resolve_pub_date_from_detail`. Cierra el bug
    histórico (BACKLOG #1) por el que items en estado "En tramitación" /
    "Plazo indefinido" / "Finalizado" tenían `fecha = today()` del run en
    que se descubrieron.

    Devuelve `(procesados, actualizados)`. La tarea es idempotente: una vez
    corregida una fecha, ejecuciones posteriores no la cambiarán salvo que
    el detalle del item se modifique en `sede.comunidad.madrid`.
    """
    from vigia.sources.comunidad_madrid import ComunidadMadridSource

    source = ComunidadMadridSource()
    rows = list(
        storage._conn.execute(
            "SELECT id_hash, url, titulo, fecha FROM items WHERE source = 'comunidad_madrid'"
        )
    )
    n_updated = 0
    for id_hash, url, titulo, fecha_raw in rows:
        try:
            current = datetime.strptime(fecha_raw, "%Y-%m-%d").date()
        except (TypeError, ValueError):
            current = None

        new_date = source.resolve_pub_date_from_detail(url, titulo)
        if new_date == current:
            continue

        storage.update_fecha(id_hash, new_date)
        logger.info(
            "Fecha recalculada %s: %s → %s (%.60s)",
            id_hash, current, new_date, titulo,
        )
        n_updated += 1

    return len(rows), n_updated


def recalcular_fechas_universidades_madrid(storage: Storage) -> tuple[int, int]:
    """Recalcula la fecha de publicación de items de Universidades de Madrid.

    Paralelo a `recalcular_fechas_comunidad_madrid` (regla 4 del CLAUDE.md):
    `universidades_madrid.py` también tiene una cascada con `today()` como
    último fallback. Si el regex de fecha falla (cambio de layout en
    UCM/UAH/UAM), los items quedan congelados con la fecha del run en que
    se descubrieron y nunca se rescatan.

    Diferencia clave con Comunidad Madrid: las fechas de universidades viven
    en el `container_text` del listado en vivo, no en una página de detalle
    individual. Por tanto re-fetchamos el listado de cada `UniListing`,
    construimos un mapa `{url: (title, container_text)}` y recalculamos solo
    los items en BD cuya URL siga apareciendo en el listado actual.

    Items en BD cuya URL ya no esté en el listado (oferta cerrada, retirada)
    se ignoran — no reseteamos su fecha. Si una universidad cae con error
    de red, se loguea y se sigue con las demás (idempotente).

    Devuelve `(procesados, actualizados)`.
    """
    from vigia.sources.universidades_madrid import (
        UNI_CONFIGS,
        UniversidadesMadridSource,
    )

    source = UniversidadesMadridSource()

    # Mapa global url → (title_listado, container_text, code) construido
    # re-fetchando todos los listados de las universidades configuradas.
    url_to_entry: dict[str, tuple[str, str, str]] = {}
    for cfg in UNI_CONFIGS:
        for listing in cfg.listings:
            try:
                entries = source.fetch_listing_entries(cfg, listing)
            except Exception as exc:
                # `fetch_listing_entries` ya captura su propio error de red
                # y lo añade a `last_errors`; este catch es un cinturón
                # adicional contra excepciones inesperadas (parse, etc.)
                # para no abortar el resto de universidades.
                logger.warning(
                    "Maintenance %s/%s: error inesperado, se ignora: %s",
                    cfg.code, listing.url, exc,
                )
                continue
            for url, title, container_text, _state in entries:
                # `_state` (UAM Resuelta/Abierta/...) no se usa aquí — solo
                # nos interesa la fecha. Si una misma URL aparece en dos
                # listings, gana el primero (orden de UNI_CONFIGS) — no
                # esperamos colisiones en producción.
                url_to_entry.setdefault(url, (title, container_text, cfg.code))

    rows = list(
        storage._conn.execute(
            "SELECT id_hash, url, titulo, fecha FROM items "
            "WHERE source = 'universidades_madrid'"
        )
    )
    n_updated = 0
    for id_hash, url, titulo, fecha_raw in rows:
        entry = url_to_entry.get(url)
        if entry is None:
            # Item ya no aparece en el listado actual (cerrada/retirada).
            continue

        _, container_text, code = entry

        try:
            current = datetime.strptime(fecha_raw, "%Y-%m-%d").date()
        except (TypeError, ValueError):
            current = None

        new_date = source.resolve_pub_date(
            container_text, titulo, code=code, item_url=url,
        )
        if new_date == current:
            continue

        storage.update_fecha(id_hash, new_date)
        logger.info(
            "Fecha recalculada %s [%s]: %s → %s (%.60s)",
            id_hash, code, current, new_date, titulo,
        )
        n_updated += 1

    return len(rows), n_updated


# Desde la v0.27.1 la IA lee las direcciones enteras: si no da ninguna, sus motivos tendrá.
ENTERAS_DESDE = "2026-12-25"
PAUSA_S = 0.5


def _como_sale_y_entera(url: str) -> Optional[tuple]:
    """El texto de la página como lo escribe la web, y con las direcciones enteras. Vacío
    si ya no está; None si la web no contesta."""
    try:
        contenido = bases.abrir(url)
    except bases.Rechazo:
        return "", ""
    except OSError as exc:
        logger.info("Enlaces: %s no contesta: %s", url, exc)
        return None
    return tuple(extract_clean_text(contenido, separator="\n", collapse_lines=True,
                                    enlaces_enteros=enteros) for enteros in (False, True))


def completar_enlaces(storage: Storage, hoy: Optional[date] = None) -> int:
    """Pone el enlace entero en los avisos que la IA leyó recortados (`vigia/enlaces.py`).
    Sin IA ni avisos, al rehacer el panel a mano (`--panel`).

    Abre lo que sigue abierto y lleva un enlace recortado, o pudo llevarlo: los anuncios del
    BOCM con un enlace a otra web y las ofertas en cuya página vio el vigilante una
    dirección recortada. A estas, si no tenían enlace, les pone ese: TodoELE solo recorta la
    del campo «Enlace», y cuando salía entera la IA la daba en 21 de cada 26 avisos. De lo
    que ya no está abierto solo quita los rotos. Si una web no contesta, lo suyo queda para
    la próxima. Devuelve cuántos avisos cambian.
    """
    hoy, abiertos, paginas, mudas = hoy or date.today(), set(), {}, set()
    cambiados = pendientes = 0
    for grupo in procesos.cargar(storage):
        p = procesos.montar(grupo)
        if p and procesos.estado(p, hoy) != "cerrada":
            abiertos |= {i.id_hash for i in grupo}

    for item in storage.iter_full_items():
        antes, abierto = (item.url_inscripcion, item.url_bases), item.id_hash in abiertos
        oferta = enlaces.RECORTADA_RE.search(
            (storage.get_detail_snapshot(item.url) or ("", ""))[1] or "")
        fuera = any(u and u != item.url for u in antes)
        dudoso = (oferta or (item.source == "bocm" and fuera)) and (
            item.enriched_at or ENTERAS_DESDE) < ENTERAS_DESDE
        roto = any(u and enlaces.RECORTADA_RE.match(u) for u in antes)
        if not roto and not (abierto and dudoso):
            continue
        if abierto and item.url not in paginas and item.source not in mudas:
            if paginas:
                time.sleep(bases.PAUSA_PDF_S if item.source == "bocm" else PAUSA_S)
            paginas[item.url] = _como_sale_y_entera(item.url)
            if paginas[item.url] is None:
                mudas.add(item.source)
        leida = paginas.get(item.url) if abierto else ("", "")
        if leida is None:
            pendientes += 1
            continue
        inscripcion, de_bases = (enlaces.entera(u, "\n".join(leida)) for u in antes)
        if oferta and inscripcion in (None, item.url):
            recortada = enlaces.RECORTADA_RE.search(leida[0])
            inscripcion = (recortada and enlaces.entera(recortada[0], leida[1])) or inscripcion
        if oferta and de_bases == inscripcion and de_bases != antes[1]:
            de_bases = None  # el mismo enlace dos veces: vale el de apuntarse
        if (inscripcion, de_bases) != antes:
            storage.update_enlaces(item.id_hash, inscripcion, de_bases)
            logger.info("Enlace de %.60s: %s", item.titulo, inscripcion or "ninguno")
            cambiados += 1
    if paginas or cambiados:
        logger.info("Enlaces: %d avisos cambiados, %d páginas pedidas, %d avisos para la próxima",
                    cambiados, len(paginas), pendientes)
    return cambiados
