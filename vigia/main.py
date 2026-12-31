"""
Punto de entrada del pipeline vigia-enfermeria.

Uso:
    python -m vigia.main                     # procesa desde ayer (o viernes si es lunes)
    python -m vigia.main --since 2024-01-01  # backfill desde fecha
    python -m vigia.main --dry-run           # imprime sin guardar ni notificar

Flujo:
    sources/*.py → extractor.py → [enricher.py futuro] → notifier.py

Para añadir enricher.py en el futuro, basta con añadir una línea en _pipeline():
    matched = [enricher.enrich(i) for i in matched]
sin modificar nada más.
"""
from __future__ import annotations

import argparse
import logging
import os
import sys
from concurrent.futures import ThreadPoolExecutor, as_completed
from datetime import date, datetime, timedelta, timezone
from pathlib import Path
from typing import Optional

from vigia import (
    calendario, dashboard, diff_summarizer, enricher, fichas, leer_bases, maintenance, mensaje_claro,
    porque,
)
from vigia.config import SOURCES_ENABLED
from vigia.extractor import extract
from vigia.notifier import TelegramUnavailable, resend_pending, send
from vigia.profile import get_active_profile
from vigia.sources.base import dias_de_boletin, errores_por_dia
from vigia.sources.registry import CORE_SOURCES
from vigia.storage import Storage
from vigia.watchers.detail_watcher import DetailWatcher

logger = logging.getLogger(__name__)

# Directorio donde se vuelcan los JSON que consume el dashboard web.
# El workflow lo pushea a la rama gh-pages tras cada run.
DASHBOARD_OUT_DIR = "docs/data"

# El registro efectivo combina las fuentes del core (genéricas) con las que
# aporta el perfil activo (Profile.extra_sources: fuentes propias del perfil,
# p.ej. el feed del Colegio de Enfermería). Se mantiene como atributo de
# módulo porque varios tests lo monkeypatchean.
SOURCE_REGISTRY = {**CORE_SOURCES, **get_active_profile().extra_sources}


def _default_since() -> date:
    """Devuelve la fecha de inicio por defecto: hace 3 días en días
    laborables, o el miércoles anterior si hoy es lunes.

    2 días de margen sobre "el último run" (antes: ayer / el viernes): lo
    publicado un día en que una fuente falla se recupera en los dos runs
    siguientes en vez de perderse. La dedup por `id_hash` evita repetir avisos
    (DECISIONES D15)."""
    today = date.today()
    if today.weekday() == 0:  # lunes → cubre desde el miércoles anterior
        return today - timedelta(days=5)
    return today - timedelta(days=3)


def _collect_probe_results(enabled_classes: list) -> list[dict]:
    """Ejecuta probe() en paralelo sobre cada fuente y devuelve los resultados."""
    with ThreadPoolExecutor(max_workers=4) as pool:
        futures = {pool.submit(cls().probe): cls.name for cls in enabled_classes}
        results = []
        for future in as_completed(futures):
            try:
                results.append(future.result())
            except Exception as exc:
                results.append({
                    "name": futures[future],
                    "status": "error",
                    "code": None,
                    "url": "?",
                    "detail": f"unexpected: {exc}",
                })
    return results


def _run_probe(enabled_classes: list) -> int:
    """
    Ejecuta probe() en cada fuente, muestra una tabla de salud y refresca
    el dashboard con el estado vivo. Devuelve exit code 0 si todas las
    fuentes están "ok" o "skipped", 1 si alguna está "error".
    """
    results = _collect_probe_results(enabled_classes)

    print(f"\n{'FUENTE':<22} {'ESTADO':<10} {'CODE':<6} URL")
    print("-" * 100)
    any_error = False
    for r in sorted(results, key=lambda x: x["name"]):
        if r["status"] == "error":
            any_error = True
        code = str(r["code"] or "-")
        url = (r["url"] or "")[:60]
        print(f"{r['name']:<22} {r['status']:<10} {code:<6} {url}")
        if r["status"] == "error" and r["detail"]:
            print(f"{'':>22} {'':<10} {'':<6} → {r['detail'][:200]}")
    print()

    # La racha del probe va aparte: si falla, no puede dejar sin dashboard.
    try:
        storage = Storage()
        con_datos = storage.fuentes_con_datos()
        for r in results:
            if r["status"] in ("ok", "error"):
                # Si hoy la fuente ya trajo algo, funciona: el fallo del probe
                # (un solo intento de 10 s) se ve en el panel, pero no cuenta.
                r["leida_hoy"] = r["name"] in con_datos
                bien = r["status"] == "ok" or r["leida_hoy"]
                storage.anotar_resultado(
                    "probe", r["name"],
                    None if bien else str(r["detail"] or r["code"]),
                )
        storage.close()
    except Exception as exc:
        logger.warning("No se pudo anotar el resultado del probe: %s", exc)

    # Refrescamos el dashboard con el estado actualizado de las fuentes.
    # Como --probe corre con `if: always()` en el workflow, el dashboard se
    # actualiza incluso cuando el pipeline principal ha fallado.
    try:
        storage = Storage()
        dashboard.export_all(storage, Path(DASHBOARD_OUT_DIR), probe_results=results)
        storage.close()
    except Exception as exc:
        logger.warning("No se pudo exportar el dashboard tras --probe: %s", exc)

    return 1 if any_error else 0


def _run_maintenance() -> int:
    """Reclasifica + enriquece items existentes y refresca el dashboard.

    Diseñado para correr puntualmente desde el workflow `maintenance.yml`,
    no en el cron diario. Idempotente: ejecutarlo varias veces no causa
    daño (los items ya con summary se saltan, los ya bien clasificados no
    cambian).
    """
    storage = Storage()
    n_purged = maintenance.purgar_snapshots_de_urls_sinteticas(storage)
    logger.info("Maintenance: %d snapshots de URLs sintéticas purgados", n_purged)
    n_recat = maintenance.reclassify_all(storage)
    logger.info("Maintenance: %d items reclasificados", n_recat)
    n_seen, n_dates = maintenance.recalcular_fechas_comunidad_madrid(storage)
    logger.info(
        "Maintenance: %d/%d fechas de Comunidad Madrid recalculadas",
        n_dates, n_seen,
    )
    n_seen_u, n_dates_u = maintenance.recalcular_fechas_universidades_madrid(storage)
    logger.info(
        "Maintenance: %d/%d fechas de Universidades Madrid recalculadas",
        n_dates_u, n_seen_u,
    )
    n_enriched = enricher.enrich_pending(storage)
    logger.info("Maintenance: %d items enriquecidos", n_enriched)
    try:
        dashboard.export_all(storage, Path(DASHBOARD_OUT_DIR))
    except Exception as exc:
        logger.warning("No se pudo exportar el dashboard tras maintenance: %s", exc)
    storage.close()
    return 0


def _listados_leidos(storage: Storage, enabled_classes: list, apuntar: bool) -> dict:
    """Cuándo se leyó por última vez cada listado de ofertas abiertas (spec 011). El que
    no conste es nuevo, y se mira entero.

    La primera vez no consta ninguno: se dan todos por leídos, o llegarían de golpe
    ofertas que ya se decidió no mandar (las de TES, D96)."""
    leidos = storage.get_listados()
    if leidos:
        return {cls.name: leidos.get(cls.name, {}) for cls in enabled_classes}
    if apuntar:
        for cls in enabled_classes:
            storage.anotar_listados(cls.name, cls().listados())
    return {}


def _run_source(
    source_cls, since_date: date, pendientes: tuple = (),
    leidos: Optional[dict] = None, leidos_hoy: Optional[dict] = None,
) -> tuple[str, list, list[str]]:
    """
    Ejecuta una fuente en un thread y devuelve (nombre, items, errores).

    Los errores son los acumulados en `source.last_errors` durante `fetch()`:
    fallos parciales (HTTP 4xx/5xx, parsing) que la fuente captura sin
    abortar pero que main.py debe reportar al notifier para que sean
    visibles en Telegram sin tener que mirar los logs de Actions.
    """
    source = source_cls()
    source.pendientes = pendientes
    source.leidos = leidos
    items = source.fetch(since_date)
    if leidos_hoy is not None:
        leidos_hoy[source.name] = source.leidos_hoy
    return source.name, items, list(source.last_errors)


def main() -> None:
    parser = argparse.ArgumentParser(description="vigia-enfermeria: monitor de empleo")
    parser.add_argument(
        "--since",
        metavar="YYYY-MM-DD",
        default=None,
        help="Fecha de inicio del rango (defecto: ayer o último viernes)",
    )
    parser.add_argument(
        "--dry-run",
        action="store_true",
        help="Imprime hallazgos sin guardar en BD ni notificar",
    )
    parser.add_argument(
        "--probe",
        action="store_true",
        help="Solo comprueba la salud de cada fuente (HEAD/GET ligero) y termina",
    )
    parser.add_argument(
        "--maintenance",
        action="store_true",
        help="Reclasifica items existentes y enriquece con IA los que aún no "
             "tengan summary. No procesa nuevas fuentes ni notifica.",
    )
    parser.add_argument(
        "--panel",
        action="store_true",
        help="Escribe las fichas que falten y exporta los datos del panel. No "
             "busca nada nuevo ni notifica.",
    )
    parser.add_argument(
        "--health-issue",
        action="store_true",
        help="Lee sources_status.json (último probe) y abre/actualiza/cierra "
             "una issue de GitHub con las fuentes en error. No-op sin "
             "GITHUB_REPOSITORY/GITHUB_TOKEN (runs locales).",
    )
    args = parser.parse_args()

    logging.basicConfig(
        level=logging.INFO,
        format="%(asctime)s %(levelname)-8s %(name)s: %(message)s",
        stream=sys.stdout,
    )

    enabled_classes = [
        SOURCE_REGISTRY[name]
        for name in SOURCES_ENABLED
        if name in SOURCE_REGISTRY
    ]

    if args.probe:
        sys.exit(_run_probe(enabled_classes))

    if args.health_issue:
        from vigia import health_alert
        sys.exit(health_alert.run_health_issue(
            Path(DASHBOARD_OUT_DIR) / "sources_status.json"
        ))

    if args.maintenance:
        sys.exit(_run_maintenance())

    if args.panel:
        storage = Storage()
        maintenance.completar_enlaces(storage)
        enricher.contar_plazos(storage)
        enricher.plazos_de_ficha(storage)
        leer_bases.anuncios(storage, limite=40)
        leer_bases.completar(storage, limite=40)
        leer_bases.sueldos(storage, limite=40)
        fichas.completar(storage, limite=400)
        dashboard.export_all(storage, Path(DASHBOARD_OUT_DIR))
        storage.close()
        return

    since_date = date.fromisoformat(args.since) if args.since else _default_since()
    logger.info(
        "Pipeline iniciado — since_date=%s dry_run=%s", since_date, args.dry_run
    )

    # --- Fase 1: Fetch en paralelo ---
    raw_items_all = []
    errors: list[tuple[str, str]] = []
    # Cómo ha ido la lectura de cada fuente: None = bien, o el error. Leer algo
    # pese a un fallo suelto es ir bien; 0 items con algún error, no.
    lecturas: dict = {}
    con_datos: list[str] = []
    # El BOE y el BOCM se cuentan boletín a boletín: que llegue el del lunes no dice
    # nada del de hoy. Lo que otros días no se pudo leer se vuelve a pedir.
    storage = Storage()
    pendientes = {nombre: tuple(map(date.fromisoformat, b["faltan"]))
                  for nombre, b in storage.boletines_sin_leer().items()}
    boletines = {cls.name: dias_de_boletin(since_date, date.today(), pendientes.get(cls.name, ()))
                 for cls in enabled_classes if cls.por_dias}
    leidos, leidos_hoy = _listados_leidos(storage, enabled_classes, not args.dry_run), {}

    with ThreadPoolExecutor(max_workers=4) as pool:
        futures = {
            pool.submit(_run_source, cls, since_date, pendientes.get(cls.name, ()),
                        leidos.get(cls.name), leidos_hoy): cls.name
            for cls in enabled_classes
        }
        for future in as_completed(futures):
            source_name = futures[future]
            try:
                name, items, src_errors = future.result()
                logger.info(
                    "%-22s %d raw items, %d errores",
                    name, len(items), len(src_errors),
                )
                raw_items_all.extend(items)
                lecturas[name] = src_errors[0] if (
                    src_errors and not items and name not in boletines) else None
                if items:
                    con_datos.append(name)
                # Los errores no bloqueantes capturados dentro de la fuente
                # (HTTP 4xx/5xx puntuales, parsing) suben al notifier.
                for err in src_errors:
                    errors.append((name, err))
            except Exception as exc:
                # Excepción inesperada que rompió por completo la fuente.
                logger.error("Fuente %s falló: %s", source_name, exc)
                errors.append((source_name, str(exc)))
                lecturas[source_name] = str(exc) or type(exc).__name__

    logger.info("Total raw items tras fuentes: %d", len(raw_items_all))

    # --- Fase 1.5: DetailWatcher (snapshots de páginas de detalle) ---
    # Lee de BD items "vivos" (deadline pendiente o descubrimiento reciente),
    # hace GET a cada URL, compara con detail_snapshots, emite RawItem por
    # cada cambio detectado. En dry_run se salta: requiere upsert en BD.
    if not args.dry_run:
        for nombre, dias in boletines.items():
            storage.anotar_boletines(nombre, dias, errores_por_dia(
                dias, [err for fuente, err in errors if fuente == nombre]))
        for nombre, error in lecturas.items():
            storage.anotar_resultado("lectura", nombre, error)
        for nombre in con_datos:
            storage.anotar_lectura_con_datos(nombre)
        try:
            detail_watcher = DetailWatcher(storage)
            raw_items_detail = detail_watcher.run()
            raw_items_all.extend(raw_items_detail)
            for err in detail_watcher.last_errors:
                errors.append(("detail_watcher", err))
            logger.info(
                "Total raw items tras DetailWatcher: %d", len(raw_items_all),
            )
        except Exception as exc:
            logger.error("DetailWatcher falló: %s", exc)
            errors.append(("detail_watcher", str(exc)))

    # --- Fase 2: Extracción (matching + clasificación) ---
    matched = []
    for raw in raw_items_all:
        item = extract(raw)
        if item:
            matched.append(item)

    logger.info("Matches tras extractor: %d", len(matched))

    if args.dry_run:
        for item in matched:
            print(f"[{item.source}] [{item.categoria}] {item.titulo[:100]}")
            print(f"  → {item.url}")
        if errors:
            for src, err in errors:
                print(f"ERROR {src}: {err}")
        storage.close()
        return

    # --- Fase 3: Deduplicación y persistencia ---
    new_items = storage.filter_new(matched)

    logger.info("Nuevos (no vistos antes): %d", len(new_items))
    storage.guardar_textos(new_items)
    # Ahora, y no al leer: si el run se cae antes, mañana se vuelven a mirar enteros.
    for nombre, listados in leidos_hoy.items():
        storage.anotar_listados(nombre, listados)

    # --- Fase 3.4: Diff summarizer (Análisis B) ---
    # Para items snapshot (hash-watchers + DetailWatcher) con un snapshot
    # anterior en BD, compara raw_text y clasifica el cambio:
    #   - cosmético (típicamente sólo "Última actualización") → suprime
    #     la alerta marcando change_substantive=False (filtrado en Fase 4).
    #   - sustantivo → poblamos change_summary para el notifier.
    # Items sin raw_text (no snapshot) o sin previo se saltan el diff.
    _SNAPSHOT_RE = __import__("re").compile(r"\[snapshot [0-9a-f]+\]")
    diff_evaluated = 0
    diff_suppressed = 0
    for item in new_items:
        if not item.raw_text or not _SNAPSHOT_RE.search(item.titulo):
            continue
        # El DetailWatcher trae el texto anterior de esa misma página; los
        # hash-watchers no, y se busca en su snapshot previo.
        prev_text = (item.extra or {}).get("previous_body") or (
            storage.get_previous_snapshot_raw_text(
                source=item.source, url=item.url, exclude_id_hash=item.id_hash,
            )
        )
        if prev_text is None:
            continue  # primer snapshot del proceso post-feature B
        substantive, summary = diff_summarizer.summarize_diff(
            prev_text, item.raw_text,
        )
        item.change_substantive = substantive
        item.change_summary = summary
        storage.update_change_summary(item)
        diff_evaluated += 1
        if not substantive:
            diff_suppressed += 1
            logger.info(
                "diff_summarizer: cosmético — supresión de alerta para %s",
                item.titulo[:80],
            )
        elif summary:
            logger.info(
                "diff_summarizer: sustantivo (%s) — %s",
                summary, item.titulo[:60],
            )
    if diff_evaluated:
        logger.info(
            "diff_summarizer: %d snapshots evaluados, %d cosméticos suprimidos",
            diff_evaluated, diff_suppressed,
        )

    # --- Fase 3.5: Enriquecimiento con IA (solo items nuevos, opcional) ---
    # Si ANTHROPIC_API_KEY no está configurada, enricher.enrich() devuelve la
    # lista intacta y el cron sigue funcionando como antes. Si está configurada,
    # cada item recibe campos estructurados (is_relevant, plazas, deadline,
    # organismo, fase, next_action…) además del summary textual.
    new_items = enricher.enrich(new_items)

    # Persistimos los campos del enricher (v2 estructurado) o solo el summary
    # (fallback v1) según lo que haya rellenado el LLM. Si el enricher se
    # saltó por completo (sin key, sin SDK), ambos métodos son no-op.
    for item in new_items:
        if item.enriched_version is not None:
            storage.update_enrichment(item)
        else:
            storage.update_summary(item)
    # Los que la IA descartó sin haber podido abrir la página no se avisan ni
    # se tiran: quedan en espera y el reintento de abajo vuelve a preguntar.
    for item in new_items:
        if (item.extra or {}).get("en_espera_hasta"):
            storage.hold_unnotified(item.id_hash, item.extra["en_espera_hasta"])
    seen_today = {it.id_hash for it in new_items}
    new_items = [
        it for it in new_items if not (it.extra or {}).get("en_espera_hasta")
    ]

    # Reintento (spec 002): convocatorias que nunca se resumieron porque la API
    # falló otro día (límite de gasto agotado del 22 al 29/09/2026). Sin las de
    # este run (se acaban de intentar) y con tope, para no disparar el gasto.
    if os.environ.get("ANTHROPIC_API_KEY"):
        try:
            for url, corregido in get_active_profile().volver_a_preguntar:
                if storage.volver_a_preguntar(url, corregido):
                    logger.info("Se vuelve a preguntar a la IA por %s", url)
            # Lo que una fuente pide resumir otra vez (`extra["volver_a_resumir"]`
            # = hasta cuándo valen los resúmenes viejos). No se vuelve a avisar.
            for item in matched:
                antes_de = (item.extra or {}).get("volver_a_resumir")
                if antes_de and storage.volver_a_resumir(item, antes_de):
                    logger.info("Se vuelve a resumir: %s", item.titulo[:80])
            enricher.enrich_pending(
                storage, solo_sin_resumir=True,
                excluir=seen_today, limite=20,
            )
        except Exception as exc:
            logger.warning("Reintento del enricher falló: %s", exc)

    # Lo que se ha comprobado en cada anuncio (spec 006), también en los ya avisados
    # que una fuente relee cada día. Contar un plazo no espera a la IA.
    try:
        for item in matched:
            if porque.marcas_de(item):
                storage.guardar_porque(item.id_hash, porque.marcas_de(item))
            if (item.extra or {}).get("citas"):
                storage.guardar_citas(item.id_hash, item.extra["citas"])
        enricher.contar_plazos(storage)
        enricher.plazos_de_ficha(storage)
    except Exception as exc:
        logger.warning("No se pudieron contar los plazos: %s", exc)
    # Qué ponen los anuncios y qué piden sus bases. Una vez cada uno.
    try:
        leer_bases.anuncios(storage)
    except Exception as exc:
        logger.warning("No se pudieron leer los anuncios: %s", exc)
    try:
        leer_bases.completar(storage)
    except Exception as exc:
        logger.warning("No se pudieron leer las bases: %s", exc)
    try:
        leer_bases.sueldos(storage)
    except Exception as exc:
        logger.warning("No se pudo mirar el sueldo de las plazas: %s", exc)

    # --- Fase 3.6: Export del dashboard ---
    # Se vuelca la BD a JSON antes de notificar. Sin probe_results: el step
    # `--probe` posterior del workflow refrescará sources_status.json con el
    # estado vivo de las fuentes.
    try:
        fichas.completar(storage)
    except Exception as exc:
        logger.warning("No se pudieron escribir las fichas del panel: %s", exc)
    try:
        dashboard.export_all(storage, Path(DASHBOARD_OUT_DIR))
        mensaje_claro.leer_panel(DASHBOARD_OUT_DIR)
    except Exception as exc:
        logger.warning("No se pudo exportar el dashboard: %s", exc)

    # --- Fase 3.7: Recordatorios de cierre de plazo ---
    # Re-avisa de convocatorias YA conocidas y abiertas cuyo deadline cae en
    # uno de los umbrales del perfil (p.ej. 7/3/1 días), una sola vez por
    # umbral (registro idempotente en `deadline_reminders`). Lee de BD, así
    # que necesita el storage abierto; no aplica en dry_run (retorna antes).
    today = date.today()
    reminders: list = []
    reminder_marks: list = []  # (id_hash, umbral): se apuntan tras el envío
    now_iso = datetime.now(timezone.utc).replace(tzinfo=None).isoformat()
    thresholds = tuple(get_active_profile().deadline_reminder_days)
    if thresholds:
        max_t = max(thresholds)
        sin_recordatorio = tuple(get_active_profile().deadline_reminder_excluded_types)
        # Uno por proceso, con su fecha y para quién es (spec 006): dos avisos de una
        # misma oposición daban dos recordatorios con días distintos. Se miran también
        # los plazos recién pasados: el del proceso puede acabar después.
        por_proceso: dict = {}
        for rem in storage.iter_items_with_open_deadline(
                today - timedelta(days=max_t), sin_recordatorio):
            p = mensaje_claro.PROCESOS.get(rem.id_hash[:10])
            por_proceso.setdefault(p["id"] if p else rem.id_hash, (p, []))[1].append(rem)
        for p, rems in por_proceso.values():
            rem, ids = rems[-1], [r.id_hash for r in rems]
            if p and not mensaje_claro.recordatorio(rem, p, today):
                continue
            try:
                days_left = (date.fromisoformat(rem.deadline_inscripcion) - today).days
            except (ValueError, TypeError):
                continue
            if days_left < 0 or days_left > max_t:
                continue
            due = {t for t in thresholds if days_left <= t}
            pending = due - set().union(*map(storage.get_sent_reminder_thresholds, ids))
            if pending:
                rem.days_left = days_left
                reminders.append(rem)
                for t in pending:
                    reminder_marks.extend((i, t) for i in ids)
        if reminders:
            logger.info("Recordatorios de cierre de plazo: %d", len(reminders))

    # --- Fase 3.8: Calendario (spec 009) ---
    citas = calendario.que_toca(
        get_active_profile().calendario, storage.get_calendario_avisado(), today)

    # --- Fase 4: Notificación ---
    # Primero lo que Telegram no aceptó en runs anteriores; lo que hoy siga
    # sin salir se guarda en la BD (que se sube a la rama `state` aunque el
    # run falle) y se reintenta mañana. Antes se perdía (DECISIONES D48).
    undelivered = resend_pending(storage.get_pending_messages())

    # Items de un run anterior que se cayó después de guardarlos y antes de
    # enviarlos (el reintento del enricher de arriba ya los ha podido resumir).
    rescued = storage.get_unnotified(exclude=seen_today)
    if rescued:
        logger.warning(
            "%d items guardados en un run anterior sin avisar — se avisan hoy",
            len(rescued),
        )
        new_items = new_items + rescued

    # Filtramos:
    #   - is_relevant=False: FP del enricher (Salud Mental, Pediátrica…).
    #   - change_substantive=False: cambio cosmético detectado por el
    #     diff_summarizer (sólo "Última actualización" del CMS).
    # Ambos siguen guardados en BD para auditoría, pero no generan ruido
    # en Telegram. Items con esos campos a None pasan (graceful degradation
    # cuando enricher / diff_summarizer no operaron).
    notifiable = [
        it for it in new_items
        if it.is_relevant is not False
        and it.change_substantive is not False
    ]
    discarded = len(new_items) - len(notifiable)
    if discarded:
        logger.info(
            "Notifier: %d items descartados (FP enricher o cosmético) — no se envían",
            discarded,
        )

    if notifiable or reminders or citas:
        # `reminders` se pasa solo cuando hay alguno, para no alterar la firma
        # esperada por notifiers mockeados en tests que no lo contemplan.
        # `errors` se sigue propagando al notifier (firma estable) aunque ya no
        # se renderice al usuario — ver notifier._build_message.
        try:
            if citas:
                send(notifiable, errors, run_date=today, reminders=reminders,
                     citas=[cita for cita, _ in citas])
            elif reminders:
                send(notifiable, errors, run_date=today, reminders=reminders)
            else:
                send(notifiable, errors)
        except TelegramUnavailable as exc:
            undelivered.extend(exc.pending)
    else:
        # Un día con SOLO errores (sin novedades ni recordatorios) NO notifica al
        # usuario: los fallos de fuentes son ruido de infraestructura no
        # accionable. Se deja traza para el operador (logs de Actions/dashboard).
        if errors:
            logger.info(
                "%d fuentes con errores — no se notifica a usuarios "
                "(visibles en logs/dashboard)", len(errors),
            )
        logger.info("Sin novedades relevantes hoy — no se envía notificación Telegram")

    # Solo ahora se da todo por avisado: si algo de lo anterior revienta, el
    # siguiente run lo vuelve a intentar (mejor un aviso repetido que perdido).
    storage.replace_pending_messages(undelivered)
    storage.clear_unnotified()
    for id_hash, threshold in reminder_marks:
        storage.mark_reminder_sent(id_hash, threshold, now_iso)
    for cita, anio in citas:
        storage.mark_calendario_avisado(cita.clave, anio, now_iso)
    storage.close()
    if undelivered:
        # Run en rojo para que el operador lo vea; los avisos no se pierden.
        logger.error(
            "Telegram no respondió: %d mensajes guardados para el próximo run",
            len(undelivered),
        )
        sys.exit(1)


if __name__ == "__main__":
    main()
