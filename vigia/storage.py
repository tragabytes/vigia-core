"""
Persistencia SQLite con deduplicación por hash(source + url + titulo).

El modelo `Item` arrastra dos generaciones de enriquecimiento:

- v1 (sumario textual)  → solo `summary`, generado por el enricher single-shot.
- v2 (estructurado)     → campos discretos (is_relevant, plazas, deadline,
                          organismo, fase, next_action…) generados por el
                          enricher con tool use sobre la URL real. Permiten
                          filtrar falsos positivos, ordenar por urgencia y
                          dar CTA accionable en Telegram/dashboard.

`enriched_version` indica qué generación tiene un row:
    NULL/0 → sin enriquecer
    1      → solo summary
    2      → estructurado (incluye summary recalculado)

Las migraciones son aditivas (ALTER TABLE ADD COLUMN), idempotentes y no
destructivas: las BDs viejas de la rama `state` se actualizan solas en el
primer run sin perder filas.
"""
from __future__ import annotations

import hashlib
import json
import logging
import os
import sqlite3
from dataclasses import dataclass, field
from datetime import date, datetime, timedelta, timezone
from pathlib import Path
from typing import Any, Iterable, Optional

logger = logging.getLogger(__name__)

# Ruta de la BD de estado. Por defecto, junto al repo (comportamiento
# histórico: <repo>/state/seen.db). Cuando el core se instala como paquete,
# `__file__` apunta a site-packages; por eso un bot que consuma el core debe
# fijar VIGIA_STATE_DIR para que su estado viva en su propio cwd/rama state.
_STATE_DIR_ENV = os.environ.get("VIGIA_STATE_DIR")
if _STATE_DIR_ENV:
    DB_PATH = Path(_STATE_DIR_ENV) / "seen.db"
else:
    DB_PATH = Path(__file__).parent.parent / "state" / "seen.db"

# Días que se sigue pidiendo un boletín que no se ha podido leer.
DIAS_PIDIENDO = 10

# Versión actual del esquema de enriquecimiento. Si subimos esto en el futuro
# (ej. v3 = clustering de procesos relacionados), `iter_items_for_enrichment`
# rebobinará automáticamente lo que esté por debajo.
# v3 (2026-04-26): el extractor ya no trunca raw_text a 2KB y el enricher
# inyecta hasta 12KB en el prompt + system prompt instruye al LLM a llamar
# a fetch_url ante sospecha de truncado.
# v4 (2026-04-26): el enricher inyecta SNIPPETS dirigidos (ventanas de
# 400 chars alrededor de cada keyword strong) en lugar de truncar el inicio.
# Imprescindible para items BOE largos donde el listado de plazas vive a
# partir del char 80k.
# v5 (2026-04-26): `enrich_pending` pre-fetchea el body completo desde la
# URL del item ANTES de pasar al LLM. Sin esto, items reprocesados desde
# BD llegaban con raw_text vacío (no se persiste) y los snippets no
# tenían sobre qué actuar. Cierra el bug definitivamente — Policía
# Nacional tampoco se rescató en v4 por este motivo.
# v6 (2026-06-13): el enricher inyecta snippets de la sección de PLAZO y el
# system prompt calcula plazos relativos ("N días hábiles desde la publicación")
# a fecha absoluta (marcándolos `deadline_estimated`). Subir a 6 fuerza el
# re-enriquecimiento del histórico en `maintenance.yml` para subir la tasa de
# extracción de `deadline_inscripcion` (que alimenta los recordatorios).
ENRICHMENT_VERSION = 6


@dataclass
class Item:
    """Hallazgo validado por el extractor.

    Viaja entre extractor → enricher → notifier → storage. Los campos de
    enriquecimiento son todos opcionales: si la API key no está configurada
    o el enricher falla, el item sigue navegando por el pipeline sin ellos.
    """
    source: str
    url: str
    titulo: str
    fecha: date
    categoria: str
    id_hash: str = ""
    first_seen_at: datetime = None

    # Enriquecimiento v1 — sumario textual (~200 chars)
    summary: Optional[str] = None

    # Enriquecimiento v2 — campos estructurados extraídos por el LLM con
    # tool use sobre la URL real. Cada campo viene del JSON de salida del
    # enricher v2; ver `vigia/enricher.py` para el schema completo.
    is_relevant: Optional[bool] = None
    relevance_reason: Optional[str] = None
    process_type: Optional[str] = None        # oposicion|bolsa|concurso_traslados|interinaje|temporal|otro
    organismo: Optional[str] = None
    centro: Optional[str] = None
    plazas: Optional[int] = None
    deadline_inscripcion: Optional[str] = None    # YYYY-MM-DD
    deadline_estimated: Optional[bool] = None     # True = fecha calculada de un plazo relativo (no escrita literalmente)
    fecha_publicacion_oficial: Optional[str] = None
    tasas_eur: Optional[float] = None
    url_bases: Optional[str] = None
    url_inscripcion: Optional[str] = None
    requisitos_clave: Optional[list[str]] = None
    fase: Optional[str] = None                # convocatoria|admitidos_provisional|admitidos_definitivo|examen|calificacion|propuesta_nombramiento|otro
    next_action: Optional[str] = None
    confidence: Optional[float] = None
    enriched_at: Optional[str] = None         # ISO timestamp
    enriched_version: Optional[int] = None    # 1 = string-only, 2 = estructurado

    # Soporte para resumen de diff (Análisis B) — sólo poblado para items
    # snapshot (título matchea `[snapshot ...]`).
    raw_text: Optional[str] = None            # cuerpo limpio, capeado, para comparar con futuras versiones
    change_summary: Optional[str] = None      # frase del diff_summarizer cuando el cambio es sustantivo
    change_substantive: Optional[bool] = None # True = cambio real, False = cosmético (filtra alerta), None = no aplica / primer snapshot

    # Buffer interno para datos efímeros del run (raw_text del extractor,
    # diagnósticos…). No se persiste.
    extra: dict = field(default_factory=dict)

    def __post_init__(self) -> None:
        if not self.id_hash:
            self.id_hash = _make_hash(self.source, self.url, self.titulo)
        if self.first_seen_at is None:
            # `datetime.utcnow()` está deprecated en Python 3.12+. Construimos
            # un naive UTC equivalente para mantener compatibilidad con la
            # columna SQLite (TEXT con ISO sin TZ) y con el resto del código,
            # que espera datetimes naive.
            self.first_seen_at = datetime.now(timezone.utc).replace(tzinfo=None)
        if self.extra is None:
            self.extra = {}


def _make_hash(source: str, url: str, titulo: str) -> str:
    key = f"{source}|{url}|{titulo}".lower().strip()
    return hashlib.sha256(key.encode()).hexdigest()[:16]


@dataclass
class DeadlineReminder:
    """Candidato a recordatorio de cierre de plazo.

    Estructura ligera (no un `Item` completo) con lo justo que el notifier
    necesita para avisar de que una convocatoria abierta está a punto de
    cerrar. `days_left` lo rellena `main.py` tras decidir que toca avisar
    (el storage solo aporta los datos persistidos).
    """
    id_hash: str
    titulo: str
    url: str
    deadline_inscripcion: str          # YYYY-MM-DD
    organismo: Optional[str] = None
    url_inscripcion: Optional[str] = None
    deadline_estimated: bool = False   # True = fecha calculada de un plazo relativo
    days_left: int = 0                 # rellenado por main.py
    # (icono, negrita, resto): si puede apuntarse o para quién es (spec 006).
    # También lo rellena main.py; sin él, el recordatorio sale como siempre.
    veredicto: Optional[tuple] = None
    porque: Optional[str] = None       # «¿Por qué me llega?», ya escrito


# Columnas v2 a añadir si no existen. (nombre_sql, tipo_sql).
_V2_COLUMNS: list[tuple[str, str]] = [
    ("is_relevant",                "INTEGER"),
    ("relevance_reason",           "TEXT"),
    ("process_type",               "TEXT"),
    ("organismo",                  "TEXT"),
    ("centro",                     "TEXT"),
    ("plazas",                     "INTEGER"),
    ("deadline_inscripcion",       "TEXT"),
    ("deadline_estimated",         "INTEGER"),  # 1 = fecha calculada de plazo relativo
    ("fecha_publicacion_oficial",  "TEXT"),
    ("tasas_eur",                  "REAL"),
    ("url_bases",                  "TEXT"),
    ("url_inscripcion",            "TEXT"),
    ("requisitos_clave",           "TEXT"),     # JSON
    ("fase",                       "TEXT"),
    ("next_action",                "TEXT"),
    ("confidence",                 "REAL"),
    ("enriched_at",                "TEXT"),
    ("enriched_version",           "INTEGER"),
]


# Columnas para soporte del diff_summarizer (Análisis B). Aditivas e
# idempotentes igual que las anteriores; las BDs legacy se actualizan en
# el primer run sin perder filas.
_DIFF_COLUMNS: list[tuple[str, str]] = [
    ("raw_text",            "TEXT"),    # cuerpo limpio para diff
    ("change_summary",      "TEXT"),    # resumen del cambio
    ("change_substantive",  "INTEGER"), # 0/1, NULL si no se evaluó
]


# Lo que contó la fuente se guarda como mucho lo que dura el reintento de la IA
# (`enricher.DIAS_DE_REINTENTO`), y solo si es corto.
DIAS_DE_TEXTO = 30
MAX_TEXTO_SIN_RESUMIR = 20_000


class Storage:
    def __init__(self, db_path: Optional[Path] = None) -> None:
        # Resolución diferida de DB_PATH: si la usáramos como default del
        # parámetro, Python la captura al definir la clase y monkeypatching
        # `storage.DB_PATH` desde un test no surtiría efecto. Leerla aquí
        # garantiza que cualquier monkeypatch posterior sea respetado.
        self.db_path = db_path if db_path is not None else DB_PATH
        self.db_path.parent.mkdir(parents=True, exist_ok=True)
        self._conn = sqlite3.connect(str(self.db_path))
        self._migrate()

    def _migrate(self) -> None:
        self._conn.execute("""
            CREATE TABLE IF NOT EXISTS items (
                id_hash       TEXT PRIMARY KEY,
                source        TEXT NOT NULL,
                url           TEXT NOT NULL,
                titulo        TEXT NOT NULL,
                fecha         TEXT NOT NULL,
                categoria     TEXT NOT NULL,
                first_seen_at TEXT NOT NULL
            )
        """)
        existing_cols = {
            row[1] for row in self._conn.execute("PRAGMA table_info(items)")
        }
        # Migración v1 (idempotente): summary del enricher single-shot.
        if "summary" not in existing_cols:
            self._conn.execute("ALTER TABLE items ADD COLUMN summary TEXT")
            existing_cols.add("summary")
        # Migración v2 (idempotente): campos estructurados del enricher v2.
        for col_name, col_type in _V2_COLUMNS:
            if col_name not in existing_cols:
                self._conn.execute(
                    f"ALTER TABLE items ADD COLUMN {col_name} {col_type}"
                )
        # Migración B (idempotente): soporte para diff_summarizer.
        for col_name, col_type in _DIFF_COLUMNS:
            if col_name not in existing_cols:
                self._conn.execute(
                    f"ALTER TABLE items ADD COLUMN {col_name} {col_type}"
                )
        # Tabla detail_snapshots: estado del DetailWatcher genérico
        # (`vigia/watchers/detail_watcher.py`). Una fila por URL de detalle
        # que vigilamos automáticamente; guarda el último hash y el último
        # cuerpo limpio para detectar cambios y, en futuro, generar diff
        # resumido (Análisis B).
        self._conn.execute("""
            CREATE TABLE IF NOT EXISTS detail_snapshots (
                url             TEXT PRIMARY KEY,
                last_hash       TEXT NOT NULL,
                last_body       TEXT NOT NULL,
                last_checked_at TEXT NOT NULL
            )
        """)
        # Tabla deadline_reminders: control idempotente de los recordatorios
        # de cierre de plazo ya enviados. Una fila por (item, umbral de días),
        # para no re-avisar del mismo umbral en runs sucesivos.
        self._conn.execute("""
            CREATE TABLE IF NOT EXISTS deadline_reminders (
                id_hash   TEXT NOT NULL,
                threshold INTEGER NOT NULL,
                sent_at   TEXT NOT NULL,
                PRIMARY KEY (id_hash, threshold)
            )
        """)
        # Tabla calendario_avisado: lo del calendario del perfil, una vez al año.
        self._conn.execute("""
            CREATE TABLE IF NOT EXISTS calendario_avisado (
                clave   TEXT NOT NULL,
                anio    INTEGER NOT NULL,
                sent_at TEXT NOT NULL,
                PRIMARY KEY (clave, anio)
            )
        """)
        # Tabla pending_messages: mensajes que Telegram no aceptó (no respondió
        # ni tras reintentar). Se reenvían en el siguiente run. `destination`
        # es una huella del chat_id, no el id: esta BD vive en una rama pública.
        self._conn.execute("""
            CREATE TABLE IF NOT EXISTS pending_messages (
                destination TEXT NOT NULL,
                text        TEXT NOT NULL,
                fecha       TEXT NOT NULL
            )
        """)
        # Tabla unnotified: items guardados cuyo aviso todavía no ha pasado
        # por el envío. `filter_new` los apunta y `main` los borra después de
        # enviar; si el run se cae entre medias, el siguiente los recupera.
        # `esperar_hasta` (YYYY-MM-DD) retiene el que la IA no pudo juzgar.
        self._conn.execute("""
            CREATE TABLE IF NOT EXISTS unnotified (
                id_hash       TEXT PRIMARY KEY,
                esperar_hasta TEXT
            )
        """)
        # Tabla rachas: días distintos seguidos que algo lleva fallando. `tipo`:
        # "lectura" y "probe" (nombre = fuente) y "detalle" (nombre = URL que
        # vigila el DetailWatcher). Al primer acierto se borra la fila.
        self._conn.execute("""
            CREATE TABLE IF NOT EXISTS rachas (
                tipo   TEXT NOT NULL,
                nombre TEXT NOT NULL,
                desde  TEXT NOT NULL,
                ultimo TEXT NOT NULL,
                dias   INTEGER NOT NULL,
                error  TEXT,
                PRIMARY KEY (tipo, nombre)
            )
        """)
        # Tabla boletines: cada número del BOE y del BOCM que se ha pedido. `error`
        # NULL = se leyó entero alguna vez; si no, `dias` cuenta en cuántos ha fallado.
        self._conn.execute("""
            CREATE TABLE IF NOT EXISTS boletines (
                nombre TEXT NOT NULL,
                dia    TEXT NOT NULL,
                error  TEXT,
                ultimo TEXT NOT NULL,
                dias   INTEGER NOT NULL,
                PRIMARY KEY (nombre, dia)
            )
        """)
        # Tabla lecturas_con_datos: último día en que cada fuente trajo algo al
        # buscar. Ese día, que su probe falle después no es una avería.
        self._conn.execute("""
            CREATE TABLE IF NOT EXISTS lecturas_con_datos (
                nombre TEXT PRIMARY KEY,
                fecha  TEXT NOT NULL
            )
        """)
        # Tabla listados: último día en que se leyó bien cada listado de ofertas
        # abiertas (un portal de empleo). El que no está es nuevo, y se mira entero.
        self._conn.execute("""
            CREATE TABLE IF NOT EXISTS listados (
                fuente  TEXT NOT NULL,
                listado TEXT NOT NULL,
                fecha   TEXT NOT NULL,
                PRIMARY KEY (fuente, listado)
            )
        """)
        # Tabla textos_sin_resumir: lo que contó la fuente de un item que la IA
        # todavía no ha resumido. Sin él, si la API falla ese día se pierde lo
        # que no está en la página (el plazo de 18 ofertas de TES, 22/12/2026).
        self._conn.execute("""
            CREATE TABLE IF NOT EXISTS textos_sin_resumir (
                id_hash TEXT PRIMARY KEY,
                texto   TEXT NOT NULL,
                fecha   TEXT NOT NULL
            )
        """)
        # Tabla fichas: el título corto y demás textos del panel, por proceso
        # (`vigia/fichas.py`). `huella` = con qué datos se escribió.
        self._conn.execute("""
            CREATE TABLE IF NOT EXISTS fichas (
                id_hash TEXT PRIMARY KEY,
                huella  TEXT NOT NULL,
                datos   TEXT NOT NULL
            )
        """)
        # Tabla porques: lo que el programa ha comprobado por su cuenta en el texto
        # de cada anuncio (`vigia/porque.py`). El texto no se guarda.
        self._conn.execute("""
            CREATE TABLE IF NOT EXISTS porques (
                id_hash TEXT PRIMARY KEY,
                datos   TEXT NOT NULL
            )
        """)
        # Tabla citas: los trozos de cada anuncio que se enseñan para decir por qué ha
        # llegado (`vigia/motivos.py`). [] = se ha leído y no hay nada que enseñar.
        self._conn.execute("""
            CREATE TABLE IF NOT EXISTS citas (
                id_hash TEXT PRIMARY KEY,
                datos   TEXT NOT NULL
            )
        """)
        # Tabla bases: lo leído en las bases de cada proceso (`vigia/leer_bases.py`),
        # con la frase de donde sale cada dato, o por qué no se han podido leer.
        self._conn.execute("""
            CREATE TABLE IF NOT EXISTS bases (
                id_hash TEXT PRIMARY KEY,
                datos   TEXT NOT NULL
            )
        """)
        # Tabla sueldos: qué tipo de plaza es cada proceso y cuánto se cobra
        # (`vigia/sueldo.py`), con sus frases. La cifra de la tabla oficial no está aquí.
        self._conn.execute("""
            CREATE TABLE IF NOT EXISTS sueldos (
                id_hash TEXT PRIMARY KEY,
                datos   TEXT NOT NULL
            )
        """)
        self._conn.commit()

    def is_new(self, item: Item) -> bool:
        """Devuelve True si el ítem no está en la BD."""
        cur = self._conn.execute(
            "SELECT 1 FROM items WHERE id_hash = ?", (item.id_hash,)
        )
        return cur.fetchone() is None

    def save(self, item: Item) -> None:
        """Inserta el ítem; no falla si ya existe (INSERT OR IGNORE).

        Persiste los campos básicos + summary + raw_text. Los campos del
        enricher v2 y de change_* se rellenan después con
        `update_enrichment()` / `update_change_summary()` — se calculan
        tras `filter_new`, no antes.

        `raw_text` SÍ se persiste en save() porque viene poblado desde el
        extractor para items snapshot, y el diff_summarizer (que corre
        después de save() pero antes de enrich) lo necesita disponible
        para futuras iteraciones.
        """
        self._conn.execute(
            """
            INSERT OR IGNORE INTO items
                (id_hash, source, url, titulo, fecha, categoria,
                 first_seen_at, summary, raw_text)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (
                item.id_hash,
                item.source,
                item.url,
                item.titulo,
                str(item.fecha),
                item.categoria,
                item.first_seen_at.isoformat(),
                item.summary,
                item.raw_text,
            ),
        )
        self._conn.commit()

    def update_summary(self, item: Item) -> None:
        """Persiste solo el `summary` v1. Se mantiene por compatibilidad
        con el flujo legacy y para entornos donde el enricher v2 no esté
        disponible (sin API key)."""
        if not item.summary:
            return
        self._conn.execute(
            "UPDATE items SET summary = ? WHERE id_hash = ?",
            (item.summary, item.id_hash),
        )
        self._conn.commit()

    def update_enrichment(self, item: Item) -> None:
        """Persiste todos los campos del enricher v2 + el summary.

        Idempotente: vuelve a escribir todos los campos (incluido NULL si
        el LLM no consiguió extraer alguno). Solo se invoca si el item
        salió del enricher con `enriched_version` ya set; si el enricher
        falló por completo, se llama a `update_summary()` o nada.
        """
        if item.enriched_version is None:
            return
        requisitos_json = (
            json.dumps(item.requisitos_clave, ensure_ascii=False)
            if item.requisitos_clave is not None else None
        )
        self._conn.execute(
            """
            UPDATE items SET
                summary = ?,
                is_relevant = ?,
                relevance_reason = ?,
                process_type = ?,
                organismo = ?,
                centro = ?,
                plazas = ?,
                deadline_inscripcion = ?,
                deadline_estimated = ?,
                fecha_publicacion_oficial = ?,
                tasas_eur = ?,
                url_bases = ?,
                url_inscripcion = ?,
                requisitos_clave = ?,
                fase = ?,
                next_action = ?,
                confidence = ?,
                enriched_at = ?,
                enriched_version = ?
            WHERE id_hash = ?
            """,
            (
                item.summary,
                None if item.is_relevant is None else int(bool(item.is_relevant)),
                item.relevance_reason,
                item.process_type,
                item.organismo,
                item.centro,
                item.plazas,
                item.deadline_inscripcion,
                None if item.deadline_estimated is None else int(bool(item.deadline_estimated)),
                item.fecha_publicacion_oficial,
                item.tasas_eur,
                item.url_bases,
                item.url_inscripcion,
                requisitos_json,
                item.fase,
                item.next_action,
                item.confidence,
                item.enriched_at,
                item.enriched_version,
                item.id_hash,
            ),
        )
        self._conn.execute(
            "DELETE FROM textos_sin_resumir WHERE id_hash = ?", (item.id_hash,))
        self._conn.commit()

    def update_change_summary(self, item: Item) -> None:
        """Persiste `change_summary` y `change_substantive` para un item
        que ha pasado por el `diff_summarizer`.

        Idempotente: se escriben aunque sean NULL. Se invoca tras el
        diff (que vive entre filter_new y enrich), no afecta a los items
        sin `[snapshot ...]` en el título.
        """
        substantive_int = (
            None if item.change_substantive is None
            else int(bool(item.change_substantive))
        )
        self._conn.execute(
            """
            UPDATE items
            SET change_summary = ?, change_substantive = ?
            WHERE id_hash = ?
            """,
            (item.change_summary, substantive_int, item.id_hash),
        )
        self._conn.commit()

    def get_previous_snapshot_raw_text(
        self, source: str, url: str, exclude_id_hash: str
    ) -> Optional[str]:
        """Devuelve el `raw_text` del snapshot anterior para `(source, url)`,
        excluyendo el id_hash actual.

        Los hash-watchers (cm_ficha, isciii, canal_isabel_ii_calendario)
        y el DetailWatcher emiten snapshots sucesivos con el mismo `source`
        y la misma `url`, distinguidos sólo por el `[snapshot XXX]` del
        título — y por tanto por el `id_hash` derivado.

        Devuelve `None` si:
          - No hay snapshot previo (primer snapshot tras feature).
          - El snapshot previo tiene `raw_text` NULL (pre-migración).
        """
        row = self._conn.execute(
            """
            SELECT raw_text FROM items
            WHERE source = ? AND url = ? AND id_hash != ?
            ORDER BY first_seen_at DESC
            LIMIT 1
            """,
            (source, url, exclude_id_hash),
        ).fetchone()
        return row[0] if row and row[0] else None

    def update_categoria(self, id_hash: str, categoria: str) -> None:
        """Cambia la categoría de un item ya guardado. Lo usa la tarea de
        mantenimiento `reclassify_all` cuando se afina CATEGORY_HINTS y
        queremos rebobinar la clasificación de items históricos."""
        self._conn.execute(
            "UPDATE items SET categoria = ? WHERE id_hash = ?",
            (categoria, id_hash),
        )
        self._conn.commit()

    def update_fecha(self, id_hash: str, fecha: date) -> None:
        """Cambia la fecha de publicación de un item ya guardado. Lo usa la
        tarea `recalcular_fechas_comunidad_madrid` para corregir items
        históricos cuyo `pub_date` quedó como `today()` por el bug de regex
        de Comunidad de Madrid (BACKLOG #1, fix 2026-04-28)."""
        self._conn.execute(
            "UPDATE items SET fecha = ? WHERE id_hash = ?",
            (fecha.isoformat(), id_hash),
        )
        self._conn.commit()

    def update_plazo(self, item: Item) -> None:
        """Guarda la fecha de cierre y los dos textos que la citan. Lo que se recordó
        era para otro día."""
        self._conn.execute(
            "UPDATE items SET deadline_inscripcion = ?, deadline_estimated = ?, "
            "summary = ?, next_action = ? WHERE id_hash = ?",
            (item.deadline_inscripcion, int(bool(item.deadline_estimated)),
             item.summary, item.next_action, item.id_hash),
        )
        self._conn.commit()
        self.olvidar_recordatorios(item.id_hash)

    def update_enlaces(self, id_hash: str, inscripcion: Optional[str],
                       bases: Optional[str]) -> None:
        """Cambia los dos enlaces que dio la IA. Lo usa la tarea `completar_enlaces`."""
        self._conn.execute(
            "UPDATE items SET url_inscripcion = ?, url_bases = ? WHERE id_hash = ?",
            (inscripcion, bases, id_hash),
        )
        self._conn.commit()

    def iter_items_without_summary(self) -> list[Item]:
        """Devuelve los items en BD que aún no tienen summary.

        Útil para el flujo legacy de `enricher.enrich_pending()`. Para el
        backfill v2 usar `iter_items_for_enrichment()`, que devuelve también
        los items con summary v1 (necesitan re-enriquecerse a v2).
        """
        cur = self._conn.execute(
            """
            SELECT id_hash, source, url, titulo, fecha, categoria, first_seen_at
            FROM items
            WHERE summary IS NULL OR summary = ''
            ORDER BY first_seen_at DESC
            """
        )
        return [_row_to_basic_item(r) for r in cur]

    def iter_items_for_enrichment(self) -> list[Item]:
        """Devuelve items que aún no están al día con `ENRICHMENT_VERSION`.

        Incluye:
          - items sin enriquecimiento alguno (`enriched_version IS NULL`)
          - items con summary v1 pero sin estructura v2 (`enriched_version < 2`)

        Pensado para el backfill de mantenimiento: rebobina cuando se sube
        ENRICHMENT_VERSION sin perder lo que ya estaba bien.
        """
        cur = self._conn.execute(
            """
            SELECT id_hash, source, url, titulo, fecha, categoria, first_seen_at,
                   enriched_version
            FROM items
            WHERE enriched_version IS NULL OR enriched_version < ?
            ORDER BY first_seen_at DESC
            """,
            (ENRICHMENT_VERSION,),
        )
        out = []
        for r in cur:
            item = _row_to_basic_item(r)  # ignora columnas extra (lee 0..6)
            # Poblamos enriched_version para que enrich_pending sepa si el item
            # ya tenía enriquecimiento estructurado (y no machacarlo si la
            # re-descarga del body falla).
            item.enriched_version = r[7]
            out.append(item)
        return out

    def iter_all_items(self) -> list[tuple[str, str, str]]:
        """Devuelve `(id_hash, titulo, categoria)` de todos los items.

        Tupla mínima orientada a `reclassify_all`: solo necesitamos el
        título para reclasificar y el id_hash para el UPDATE. Evitamos
        materializar `Item` completos para una operación de mantenimiento
        que puede recorrer miles de filas en el futuro.
        """
        return list(
            self._conn.execute("SELECT id_hash, titulo, categoria FROM items")
        )

    def filter_new(self, items: list[Item]) -> list[Item]:
        """Filtra la lista devolviendo solo los ítems nuevos, y los guarda.

        Quedan apuntados como «sin avisar» hasta `clear_unnotified()`: la BD se
        sube a la rama `state` aunque el run se caiga, y sin esa marca un item
        guardado pero no enviado ya no se avisaría nunca."""
        new_items = []
        for item in items:
            if self.is_new(item):
                self._conn.execute(
                    "INSERT OR IGNORE INTO unnotified (id_hash) VALUES (?)",
                    (item.id_hash,),
                )
                self.save(item)  # hace commit de los dos INSERT
                new_items.append(item)
                logger.info("Nuevo: [%s] %s", item.source, item.titulo[:80])
            else:
                logger.debug("Ya visto: %s", item.id_hash)
        return new_items

    def get_unnotified(
        self, exclude: Iterable[str] = (), today: Optional[date] = None,
    ) -> list[Item]:
        """Items de runs anteriores que se guardaron pero no llegaron al envío,
        con todo lo que se sabe de ellos (enriquecimiento incluido).

        Los retenidos con `hold_unnotified` salen cuando la IA ya ha
        contestado o cuando se cumple su plazo."""
        excluded = set(exclude)
        rows = self._conn.execute(
            f"""
            SELECT {", ".join("i." + c for c in _FULL_ITEM_COLUMNS)}
            FROM unnotified u JOIN items i ON i.id_hash = u.id_hash
            WHERE u.esperar_hasta IS NULL
               OR u.esperar_hasta <= ?
               OR i.enriched_version IS NOT NULL
            ORDER BY i.first_seen_at, i.rowid
            """,
            ((today or date.today()).isoformat(),),
        )
        return [_row_to_full_item(r) for r in rows if r[0] not in excluded]

    def hold_unnotified(self, id_hash: str, until: str) -> None:
        """Retiene un aviso hasta `until` (YYYY-MM-DD) o hasta que la IA pueda
        juzgarlo, lo que llegue antes."""
        self._conn.execute(
            "UPDATE unnotified SET esperar_hasta = ? WHERE id_hash = ?",
            (until, id_hash),
        )
        self._conn.commit()

    def volver_a_preguntar(
        self, url: str, corregido: str, today: Optional[date] = None,
    ) -> int:
        """Borra el «no» que la IA dio a `url` antes de `corregido` (YYYY-MM-DD)
        y la apunta sin avisar, para que el run la juzgue otra vez. Lo juzgado
        desde ese día no se toca: solo pasa una vez. Devuelve cuántos items."""
        ids = [r[0] for r in self._conn.execute(
            "SELECT id_hash FROM items "
            "WHERE url = ? AND is_relevant = 0 AND enriched_at < ?",
            (url, corregido),
        )]
        hasta = ((today or date.today()) + timedelta(days=5)).isoformat()
        for id_hash in ids:
            self._conn.execute(
                "UPDATE items SET is_relevant = NULL, enriched_version = NULL "
                "WHERE id_hash = ?", (id_hash,),
            )
            self._conn.execute(
                "INSERT OR REPLACE INTO unnotified (id_hash, esperar_hasta) "
                "VALUES (?, ?)", (id_hash, hasta),
            )
        self._conn.commit()
        return len(ids)

    def guardar_textos(self, items: Iterable[Item], hoy: Optional[date] = None) -> None:
        """Guarda lo que contó la fuente hasta que la IA resuma cada item
        (`update_enrichment` lo borra). Los textos largos son la propia página,
        que se vuelve a descargar: no se guardan."""
        dia = hoy or date.today()
        self._conn.execute(
            "DELETE FROM textos_sin_resumir WHERE fecha < ?",
            ((dia - timedelta(days=DIAS_DE_TEXTO)).isoformat(),),
        )
        for item in items:
            texto = (item.extra or {}).get("raw_text") or ""
            if 0 < len(texto) <= MAX_TEXTO_SIN_RESUMIR:
                self._conn.execute(
                    "INSERT OR REPLACE INTO textos_sin_resumir VALUES (?, ?, ?)",
                    (item.id_hash, texto, dia.isoformat()),
                )
        self._conn.commit()

    def get_textos(self) -> dict[str, str]:
        return dict(self._conn.execute("SELECT id_hash, texto FROM textos_sin_resumir"))

    def volver_a_resumir(self, item: Item, antes_de: str) -> bool:
        """Deja pendiente de resumen un item ya resumido antes de `antes_de`
        (ISO, UTC), con el texto que trae hoy. No lo apunta para avisar. Lo que
        ya se sabía de él se conserva hasta que la IA conteste."""
        cur = self._conn.execute(
            "UPDATE items SET enriched_version = NULL "
            "WHERE id_hash = ? AND enriched_version IS NOT NULL AND enriched_at < ?",
            (item.id_hash, antes_de),
        )
        self._conn.commit()
        if cur.rowcount:
            self.guardar_textos([item])
        return bool(cur.rowcount)

    def clear_unnotified(self, today: Optional[date] = None) -> None:
        """Tras el envío: solo quedan apuntados los que siguen en espera."""
        self._conn.execute(
            """
            DELETE FROM unnotified
            WHERE esperar_hasta IS NULL OR esperar_hasta <= ?
               OR id_hash IN (SELECT id_hash FROM items
                              WHERE enriched_version IS NOT NULL)
            """,
            ((today or date.today()).isoformat(),),
        )
        self._conn.commit()

    def iter_live_items_for_detail_watch(
        self,
        excluded_sources: Iterable[str],
        days_without_deadline: int = 90,
        today: Optional[date] = None,
        days_after_deadline: int = 0,
    ) -> list[tuple[str, str, str]]:
        """Devuelve `(source, url, titulo)` de items "vivos" cuyo source NO
        está en `excluded_sources`.

        "Vivo" = el proceso aún tiene un horizonte temporal abierto. Dos
        condiciones (OR):
          - `deadline_inscripcion >= today` (deadline declarado pendiente)
          - `deadline_inscripcion IS NULL AND first_seen_at >= today - N
            días` (sin deadline conocido, pero descubierto recientemente)
          - con `days_after_deadline`, también los relevantes (`is_relevant=1`)
            cuyo plazo cerró hace esos días o menos

        Si una misma URL aparece en varios items (caso típico: snapshots
        sucesivos del mismo hash-watcher comparten `url`), devuelve sólo
        el más reciente — el `titulo` que devuelve es el más actual y
        sirve para construir el title del nuevo snapshot del DetailWatcher.
        """
        if today is None:
            today = date.today()
        cutoff_first_seen = (
            datetime.combine(today, datetime.min.time())
            - timedelta(days=days_without_deadline)
        ).isoformat()
        today_iso = today.isoformat()
        # Subquery: ranking por first_seen_at descendente dentro de cada
        # (source, url). Tomamos el más reciente.
        excluded = list(excluded_sources)
        placeholders = ",".join("?" * len(excluded)) if excluded else "''"
        cur = self._conn.execute(
            f"""
            SELECT source, url, titulo FROM (
                SELECT source, url, titulo, first_seen_at,
                       ROW_NUMBER() OVER (
                           PARTITION BY source, url
                           ORDER BY first_seen_at DESC
                       ) AS rn
                FROM items
                WHERE source NOT IN ({placeholders})
                  AND (
                      (deadline_inscripcion IS NOT NULL
                       AND deadline_inscripcion >= ?)
                      OR (deadline_inscripcion IS NULL
                          AND first_seen_at >= ?)
                      OR (is_relevant = 1 AND deadline_inscripcion >= ?)
                  )
            ) WHERE rn = 1
            ORDER BY source, url
            """,
            (*excluded, today_iso, cutoff_first_seen,
             (today - timedelta(days=days_after_deadline)).isoformat()),
        )
        return [(row[0], row[1], row[2]) for row in cur]

    # ------------------------------------------------------------------
    # deadline_reminders — recordatorios de cierre de plazo
    # ------------------------------------------------------------------

    def iter_items_with_open_deadline(
        self,
        today: Optional[date] = None,
        excluded_types: Iterable[str] = (),
    ) -> list[DeadlineReminder]:
        """Devuelve los items con `deadline_inscripcion` aún abierto (>= hoy)
        y relevantes (o sin clasificar), como `DeadlineReminder`.

        Excluye los marcados como falsos positivos (`is_relevant = 0`) y los
        de un `process_type` de `excluded_types` (los que el perfil no quiere
        recordar; un item sin `process_type` sí entra). El cálculo de
        `days_left` y la decisión de qué umbral avisar viven en `main.py`;
        aquí solo se filtra por deadline futuro.
        """
        if today is None:
            today = date.today()
        excluded = list(excluded_types)
        filtro_tipo = ""
        if excluded:
            placeholders = ",".join("?" * len(excluded))
            filtro_tipo = (
                f"AND (process_type IS NULL OR process_type NOT IN ({placeholders}))"
            )
        cur = self._conn.execute(
            f"""
            SELECT id_hash, titulo, url, organismo, url_inscripcion,
                   deadline_inscripcion, deadline_estimated
            FROM items
            WHERE deadline_inscripcion IS NOT NULL
              AND deadline_inscripcion >= ?
              AND (is_relevant IS NULL OR is_relevant = 1)
              {filtro_tipo}
            ORDER BY deadline_inscripcion ASC
            """,
            (today.isoformat(), *excluded),
        )
        return [
            DeadlineReminder(
                id_hash=row[0],
                titulo=row[1],
                url=row[2],
                organismo=row[3],
                url_inscripcion=row[4],
                deadline_inscripcion=row[5],
                deadline_estimated=bool(row[6]),
            )
            for row in cur
        ]

    def get_sent_reminder_thresholds(self, id_hash: str) -> set[int]:
        """Conjunto de umbrales (días) ya avisados para un item."""
        cur = self._conn.execute(
            "SELECT threshold FROM deadline_reminders WHERE id_hash = ?",
            (id_hash,),
        )
        return {row[0] for row in cur}

    def mark_reminder_sent(
        self, id_hash: str, threshold: int, sent_at: str
    ) -> None:
        """Registra que ya se avisó del umbral `threshold` para `id_hash`.

        Idempotente (`INSERT OR IGNORE` sobre la PK compuesta). El timestamp
        es del llamador, igual que en `detail_snapshots`, para tests
        deterministas.
        """
        self._conn.execute(
            """
            INSERT OR IGNORE INTO deadline_reminders (id_hash, threshold, sent_at)
            VALUES (?, ?, ?)
            """,
            (id_hash, threshold, sent_at),
        )
        self._conn.commit()

    def get_calendario_avisado(self) -> set:
        """{(clave, año)} de lo del calendario que ya se ha avisado."""
        return set(self._conn.execute("SELECT clave, anio FROM calendario_avisado"))

    def mark_calendario_avisado(self, clave: str, anio: int, sent_at: str) -> None:
        self._conn.execute("INSERT OR IGNORE INTO calendario_avisado VALUES (?, ?, ?)",
                           (clave, anio, sent_at))
        self._conn.commit()

    def olvidar_recordatorios(self, id_hash: str) -> None:
        """Vuelve a avisar de `id_hash`: se ha sabido que cierra otro día."""
        self._conn.execute("DELETE FROM deadline_reminders WHERE id_hash = ?", (id_hash,))
        self._conn.commit()

    # ------------------------------------------------------------------
    # rachas — cuántos días seguidos lleva fallando algo
    # ------------------------------------------------------------------

    def anotar_resultado(
        self, tipo: str, nombre: str, error: Optional[str],
        hoy: Optional[date] = None,
    ) -> None:
        """Apunta cómo ha ido hoy: `error=None` cierra la racha; si no, la abre
        o le suma un día. Varios fallos el mismo día cuentan como uno."""
        dia = (hoy or date.today()).isoformat()
        if error is None:
            self._conn.execute(
                "DELETE FROM rachas WHERE tipo = ? AND nombre = ?", (tipo, nombre),
            )
        else:
            self._conn.execute(
                """
                INSERT INTO rachas (tipo, nombre, desde, ultimo, dias, error)
                VALUES (?, ?, ?, ?, 1, ?)
                ON CONFLICT(tipo, nombre) DO UPDATE SET
                    dias = dias + (ultimo != excluded.ultimo),
                    ultimo = excluded.ultimo,
                    error = excluded.error
                """,
                (tipo, nombre, dia, dia, error[:300]),
            )
        self._conn.commit()

    def get_rachas(self, tipo: str) -> dict[str, dict]:
        """`{nombre: {"dias", "desde", "error"}}` de lo que está fallando."""
        return {
            r[0]: {"dias": r[1], "desde": r[2], "error": r[3]}
            for r in self._conn.execute(
                "SELECT nombre, dias, desde, error FROM rachas WHERE tipo = ?",
                (tipo,),
            )
        }

    def anotar_boletines(
        self, nombre: str, dias: list, errores: dict, hoy: Optional[date] = None,
    ) -> None:
        """Apunta cómo ha ido cada boletín pedido; `errores` = `{día: error}`. El que
        ya se leyó un día, leído está, aunque hoy falle al repetirlo."""
        ultimo = (hoy or date.today()).isoformat()
        for dia in (d.isoformat() for d in dias):
            if dia not in errores:
                self._conn.execute(
                    "INSERT OR REPLACE INTO boletines (nombre, dia, error, ultimo, dias) "
                    "VALUES (?, ?, NULL, ?, 0)", (nombre, dia, ultimo))
                continue
            self._conn.execute(
                """
                INSERT INTO boletines (nombre, dia, error, ultimo, dias)
                VALUES (?, ?, ?, ?, 1)
                ON CONFLICT(nombre, dia) DO UPDATE SET
                    dias = dias + (ultimo != excluded.ultimo),
                    ultimo = excluded.ultimo,
                    error = excluded.error
                WHERE error IS NOT NULL
                """,
                (nombre, dia, errores[dia][:300], ultimo),
            )
        self._conn.commit()

    def boletines_sin_leer(self, hoy: Optional[date] = None) -> dict[str, dict]:
        """Lo que falta de cada boletín, como en `get_rachas` y con sus días en
        `faltan`. A los `DIAS_PIDIENDO` días se da por perdido."""
        desde = ((hoy or date.today()) - timedelta(days=DIAS_PIDIENDO)).isoformat()
        sale: dict[str, dict] = {}
        for nombre, dia, error, dias in self._conn.execute(
                "SELECT nombre, dia, error, dias FROM boletines "
                "WHERE error IS NOT NULL AND dia >= ? ORDER BY nombre, dia", (desde,)):
            b = sale.setdefault(
                nombre, {"dias": 0, "desde": dia, "faltan": [], "error": error})
            b["dias"] = max(b["dias"], dias)
            b["faltan"].append(dia)
        for b in sale.values():
            b["error"] = f"sin leer {', '.join(b['faltan'])}: {b['error']}"
        return sale

    def anotar_lectura_con_datos(self, nombre: str, hoy: Optional[date] = None) -> None:
        """Apunta que la fuente `nombre` ha traído algo hoy."""
        self._conn.execute(
            "INSERT OR REPLACE INTO lecturas_con_datos (nombre, fecha) VALUES (?, ?)",
            (nombre, (hoy or date.today()).isoformat()),
        )
        self._conn.commit()

    def fuentes_con_datos(self, hoy: Optional[date] = None) -> set[str]:
        """Fuentes que han traído algo hoy."""
        return {r[0] for r in self._conn.execute(
            "SELECT nombre FROM lecturas_con_datos WHERE fecha = ?",
            ((hoy or date.today()).isoformat(),),
        )}

    def get_listados(self) -> dict[str, dict]:
        """`{fuente: {listado: último día que se leyó bien}}`."""
        sale: dict[str, dict] = {}
        for fuente, listado, fecha in self._conn.execute(
                "SELECT fuente, listado, fecha FROM listados"):
            sale.setdefault(fuente, {})[listado] = date.fromisoformat(fecha)
        return sale

    def anotar_listados(
        self, fuente: str, listados: Iterable[str], hoy: Optional[date] = None,
    ) -> None:
        """Apunta que hoy se han leído bien esos listados de `fuente`."""
        self._conn.executemany(
            "INSERT OR REPLACE INTO listados (fuente, listado, fecha) VALUES (?, ?, ?)",
            [(fuente, li, (hoy or date.today()).isoformat()) for li in listados],
        )
        self._conn.commit()

    def ultima_lectura(self) -> Optional[str]:
        """Último día (YYYY-MM-DD) en que alguna fuente trajo algo; None si no
        consta (la tabla empezó a rellenarse con la v0.21.0)."""
        return self._conn.execute(
            "SELECT MAX(fecha) FROM lecturas_con_datos").fetchone()[0]

    def iter_full_items(self) -> list[Item]:
        """Todos los items con su enriquecimiento, del más antiguo al más nuevo."""
        return [_row_to_full_item(r) for r in self._conn.execute(
            f"SELECT {', '.join(_FULL_ITEM_COLUMNS)} FROM items "
            "ORDER BY first_seen_at, id_hash")]

    def get_fichas(self) -> dict[str, dict]:
        """`{id_hash del primer aviso: {"huella", "datos"}}` del panel."""
        return {r[0]: {"huella": r[1], "datos": json.loads(r[2])}
                for r in self._conn.execute("SELECT id_hash, huella, datos FROM fichas")}

    def guardar_ficha(self, id_hash: str, huella: str, datos: dict) -> None:
        self._conn.execute(
            "INSERT OR REPLACE INTO fichas (id_hash, huella, datos) VALUES (?, ?, ?)",
            (id_hash, huella, json.dumps(datos, ensure_ascii=False)),
        )
        self._conn.commit()

    def get_porques(self) -> dict[str, dict]:
        return {r[0]: json.loads(r[1])
                for r in self._conn.execute("SELECT id_hash, datos FROM porques")}

    def guardar_porque(self, id_hash: str, datos: dict) -> None:
        """Lo comprobado en un anuncio. Si trae plazo para apuntarse va también al
        propio aviso: de ahí salen los recordatorios."""
        self._conn.execute(
            "INSERT OR REPLACE INTO porques (id_hash, datos) VALUES (?, ?)",
            (id_hash, json.dumps(datos, ensure_ascii=False)),
        )
        if datos.get("pide"):
            self._conn.execute(
                "UPDATE items SET deadline_inscripcion = ?, deadline_estimated = ? "
                "WHERE id_hash = ?",
                (datos["pide"], int(bool(datos.get("calculada"))), id_hash),
            )
        self._conn.commit()

    def get_citas(self) -> dict[str, list]:
        return {r[0]: json.loads(r[1])
                for r in self._conn.execute("SELECT id_hash, datos FROM citas")}

    def guardar_citas(self, id_hash: str, citas: list) -> None:
        self._conn.execute(
            "INSERT OR REPLACE INTO citas (id_hash, datos) VALUES (?, ?)",
            (id_hash, json.dumps(citas, ensure_ascii=False)),
        )
        self._conn.commit()

    def get_bases(self) -> dict[str, dict]:
        """`{id_hash del primer aviso: lo leído en sus bases}`."""
        return {r[0]: json.loads(r[1])
                for r in self._conn.execute("SELECT id_hash, datos FROM bases")}

    def guardar_bases(self, id_hash: str, datos: dict) -> None:
        self._conn.execute(
            "INSERT OR REPLACE INTO bases (id_hash, datos) VALUES (?, ?)",
            (id_hash, json.dumps(datos, ensure_ascii=False)),
        )
        self._conn.commit()

    def get_sueldos(self) -> dict[str, dict]:
        """`{id_hash del primer aviso: qué tipo de plaza es y cuánto se cobra}`."""
        return {r[0]: json.loads(r[1])
                for r in self._conn.execute("SELECT id_hash, datos FROM sueldos")}

    def guardar_sueldos(self, id_hash: str, datos: dict) -> None:
        self._conn.execute(
            "INSERT OR REPLACE INTO sueldos (id_hash, datos) VALUES (?, ?)",
            (id_hash, json.dumps(datos, ensure_ascii=False)),
        )
        self._conn.commit()

    def get_pending_messages(self) -> list[tuple[str, str, str]]:
        """Mensajes sin entregar: `(destination, text, fecha_iso)`, en orden."""
        return list(self._conn.execute(
            "SELECT destination, text, fecha FROM pending_messages ORDER BY rowid"
        ))

    def replace_pending_messages(self, rows: list[tuple[str, str, str]]) -> None:
        """Sustituye los mensajes sin entregar por `rows`.

        Se reemplaza al final del envío, no al leer: si el run se cae a mitad,
        los pendientes siguen en la BD y salen al día siguiente.
        """
        self._conn.execute("DELETE FROM pending_messages")
        self._conn.executemany(
            "INSERT INTO pending_messages (destination, text, fecha) VALUES (?, ?, ?)",
            rows,
        )
        self._conn.commit()

    # ------------------------------------------------------------------
    # detail_snapshots — estado del DetailWatcher genérico
    # ------------------------------------------------------------------

    def get_detail_snapshot(self, url: str) -> Optional[tuple[str, str, str]]:
        """Devuelve `(last_hash, last_body, last_checked_at)` para `url`,
        o `None` si no hay snapshot previo."""
        cur = self._conn.execute(
            "SELECT last_hash, last_body, last_checked_at "
            "FROM detail_snapshots WHERE url = ?",
            (url,),
        )
        row = cur.fetchone()
        return tuple(row) if row else None

    def upsert_detail_snapshot(
        self, url: str, last_hash: str, last_body: str, last_checked_at: str
    ) -> None:
        """Inserta o actualiza el snapshot de una URL de detalle.

        Idempotente: re-escribe los 3 campos. El timestamp es del
        llamador (no `datetime.now()` aquí) para que el DetailWatcher
        controle la granularidad y los tests sean deterministas.
        """
        self._conn.execute(
            """
            INSERT INTO detail_snapshots
                (url, last_hash, last_body, last_checked_at)
            VALUES (?, ?, ?, ?)
            ON CONFLICT(url) DO UPDATE SET
                last_hash = excluded.last_hash,
                last_body = excluded.last_body,
                last_checked_at = excluded.last_checked_at
            """,
            (url, last_hash, last_body, last_checked_at),
        )
        self._conn.commit()

    def close(self) -> None:
        self._conn.close()


# ---------------------------------------------------------------------------
# Helpers de reconstrucción (módulo-level para que tests puedan importarlos)
# ---------------------------------------------------------------------------

def _row_to_basic_item(row: tuple[Any, ...]) -> Item:
    """Reconstruye un `Item` a partir de los 7 campos básicos.

    No incluye campos de enriquecimiento — para casos donde el enricher
    los va a sobrescribir igualmente (backfill, re-enrichment).
    """
    return Item(
        source=row[1],
        url=row[2],
        titulo=row[3],
        fecha=date.fromisoformat(row[4]),
        categoria=row[5],
        id_hash=row[0],
        first_seen_at=datetime.fromisoformat(row[6]),
    )


# Columnas que necesita `_row_to_full_item`, en su orden: las 7 básicas que
# espera `_row_to_basic_item` y luego las opcionales, por su nombre en `Item`.
_BASIC_ITEM_COLUMNS = [
    "id_hash", "source", "url", "titulo", "fecha", "categoria", "first_seen_at",
]
_OPTIONAL_ITEM_COLUMNS = (
    ["summary"] + [c for c, _ in _V2_COLUMNS] + [c for c, _ in _DIFF_COLUMNS]
)
_FULL_ITEM_COLUMNS = _BASIC_ITEM_COLUMNS + _OPTIONAL_ITEM_COLUMNS
_BOOL_ITEM_COLUMNS = {"is_relevant", "deadline_estimated", "change_substantive"}


def _row_to_full_item(row: tuple[Any, ...]) -> Item:
    """Reconstruye un `Item` con sus campos de enriquecimiento y de diff."""
    item = _row_to_basic_item(row)
    for name, value in zip(_OPTIONAL_ITEM_COLUMNS, row[len(_BASIC_ITEM_COLUMNS):]):
        if value is not None and name in _BOOL_ITEM_COLUMNS:
            value = bool(value)
        elif value is not None and name == "requisitos_clave":
            value = json.loads(value)
        setattr(item, name, value)
    return item
