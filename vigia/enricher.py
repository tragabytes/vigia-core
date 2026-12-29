"""
Enriquecimiento estructurado con IA — Nivel 2.

Sustituye al enricher single-shot anterior. En lugar de generar un sumario
textual, lanza una conversación agentica corta con Claude Sonnet 4.6 que:

  1. Recibe los datos del Item (título, fuente, URL, categoría, raw_text).
  2. Puede invocar una tool `fetch_url(url)` para descargar el cuerpo de
     la convocatoria desde dominios oficiales.
  3. Devuelve un JSON estructurado con los campos clave: relevancia real
     (¿es Enfermería del Trabajo o un falso positivo?), tipo de proceso,
     plazas, deadline de inscripción, tasas, bases, fase del proceso y
     próxima acción.

El enricher es opcional: si `ANTHROPIC_API_KEY` no está definida, devuelve
los items intactos y el cron sigue funcionando (graceful degradation).

Encaja como punto de extensión entre extractor y notifier:

    sources/*.py → extractor.py → enricher.py → notifier.py

Para el backfill del histórico (items que entraron con la versión v1 o
sin enriquecer), usar `enrich_pending(storage)` desde el workflow de
mantenimiento.

Modelo: Claude Sonnet 4.6. Tool use con un único `fetch_url` whitelisted.
Coste estimado al volumen real (≤3 items/día): ~$3/año.
"""
from __future__ import annotations

import json
import logging
import os
import re
import time
from datetime import date, datetime, timedelta, timezone
from typing import Any, Optional
from urllib.parse import urlparse

import requests

from vigia import bases, enlaces, motivos, porque
from vigia.config import USER_AGENT, normalize
from vigia.plazos import cierre_segun_texto, fecha_de_ficha
from vigia.profile import get_active_profile
from vigia.sources._html import extract_clean_text
from vigia.sources._pdf import extract_pdf_text
from vigia.sources.base import con_reintento
from vigia.storage import ENRICHMENT_VERSION, Item, Storage

logger = logging.getLogger(__name__)

# ---------------------------------------------------------------------------
# Configuración del modelo
# ---------------------------------------------------------------------------

MODEL = get_active_profile().enricher_model
TESTIGO = get_active_profile().enricher_model_testigo
MAX_TOKENS = 2048
# Los modelos 5.5 piensan antes de responder: más margen de salida y esfuerzo
# bajo (banco de prueba del 16/10/2026, spec 002). Sonnet 4.6 va como siempre.
MAX_TOKENS_CON_ESFUERZO = 8000
_MODELOS_SIN_ESFUERZO = frozenset({"claude-sonnet-4-6"})
# Con un modelo nuevo, texto más corto que esto → se descarga la página antes
# de preguntar: no la abren por su cuenta y se quedaban sin plazo. Sonnet 4.6
# sí la abre, y con él no se toca nada.
PRECARGA_CHARS = 500
MAX_TOOL_ITERATIONS = 4   # tope de loops para evitar runaway costs
# Cortesía entre descargas de body en el backfill (enrich_pending): espacia
# las peticiones para no provocar throttling de la fuente (BOE rechazaba la
# ráfaga de ~24 GETs seguidos con ConnectTimeout). Solo se aplica tras una
# descarga real con éxito; los tests (URLs fuera de whitelist) no lo tocan.
BACKFILL_FETCH_DELAY_S = 0.5
# Texto inyectado en el prompt inicial. 1500 chars era insuficiente para
# convocatorias BOE genéricas tipo "personal facultativo y técnico" donde
# las plazas concretas de Enfermería viven más allá del char 8000 (caso
# real: BOE-A-2026-795 Policía Nacional). 12k chars (~3k tokens input
# extra por item) cubre la mayoría de items BOE/BOCM sin saturar contexto.
MAX_TEXT_CHARS = 12000

# ---------------------------------------------------------------------------
# Configuración del fetcher (anti-SSRF + límites)
# ---------------------------------------------------------------------------

# Whitelist estricta de hostnames permitidos en `fetch_url` (anti-SSRF).
# Cualquier otro dominio devuelve error inmediato sin hacer la request —
# incluido tras seguir redirects. Viene del perfil activo (cada perfil
# declara los dominios oficiales de sus fuentes); ver vigia/_default_profile.py.
ALLOWED_FETCH_HOSTS = get_active_profile().enricher_allowed_fetch_hosts

MAX_FETCH_BYTES = 5 * 1024 * 1024     # 5 MB
FETCH_TIMEOUT_SECONDS = 15
MAX_FETCH_TEXT_CHARS = 30_000          # truncamos antes de devolverlo al LLM

# Un «no» dado sin haber podido abrir la página (la web no respondió) no vale:
# el item se deja en espera y se vuelve a preguntar en los runs siguientes, hasta
# estos días desde que se vio. Después se acepta la respuesta que haya.
DIAS_EN_ESPERA = 5
# El reintento diario de lo que nunca se resumió deja de insistir pasado este
# plazo: sin tope, un item que siempre falla se paga todos los días.
DIAS_DE_REINTENTO = 30

# Descargas del item en curso (el enricher es secuencial). `fallo` cuenta solo
# los fallos pasajeros: un 404 o un dominio no permitido no cambia mañana.
_descargas = {"ok": 0, "fallo": 0}


# ---------------------------------------------------------------------------
# Definición de la tool registrada con el modelo
# ---------------------------------------------------------------------------

FETCH_URL_TOOL: dict[str, Any] = {
    "name": "fetch_url",
    "description": (
        "Descarga el contenido de una URL oficial (BOE, BOCM, BOAM, sede de "
        "la Comunidad de Madrid, Ayuntamiento de Madrid, Canal de Isabel II, "
        "CODEM, datos.madrid.es) y devuelve el texto extraído. Usar para "
        "consultar el cuerpo de una convocatoria, sus bases o un PDF anexo "
        "cuando el título no contiene los datos pedidos. Acepta HTML y PDF. "
        "Solo URLs https. Tamaño máximo 5MB. Resultado truncado a 30k caracteres."
    ),
    "input_schema": {
        "type": "object",
        "properties": {
            "url": {
                "type": "string",
                "description": "URL absoluta de la convocatoria, anexo o PDF de bases.",
            },
        },
        "required": ["url"],
    },
}


# ---------------------------------------------------------------------------
# Schema de salida esperada del modelo (JSON estructurado)
# ---------------------------------------------------------------------------

SYSTEM_PROMPT = get_active_profile().enricher_system_prompt


# ---------------------------------------------------------------------------
# API pública
# ---------------------------------------------------------------------------

def enrich(items: list[Item]) -> list[Item]:
    """Enriquece cada Item con la información estructurada del enricher v2.

    Si `ANTHROPIC_API_KEY` no está configurada, devuelve la lista sin tocar.
    Si una llamada concreta falla, ese item queda sin enriquecimiento y los
    demás siguen procesándose. La firma se mantiene compatible con el
    enricher v1 para que `main.py` no necesite cambios condicionales.
    """
    if not items:
        return items

    if not os.environ.get("ANTHROPIC_API_KEY"):
        logger.info(
            "Enricher: ANTHROPIC_API_KEY no configurada — saltando enriquecimiento"
        )
        return items

    try:
        import anthropic  # noqa: F401
    except ImportError:
        logger.warning(
            "Enricher: paquete 'anthropic' no instalado — saltando enriquecimiento"
        )
        return items

    import anthropic as _anthropic
    client = _anthropic.Anthropic()
    enriched = 0
    failed = 0
    uso = _uso_vacio()
    uso_testigo = _uso_vacio()
    discrepancias = 0

    for item in items:
        _descargas.update(ok=0, fallo=0)
        if _descartado_por_regla(item):
            enriched += 1
            continue
        try:
            if MODEL not in _MODELOS_SIN_ESFUERZO:
                _precargar(item)
            data = _enrich_one(client, item, uso)
            if TESTIGO:
                data, distinto = _con_testigo(client, item, data, uso_testigo)
                discrepancias += distinto
            if _no_sin_abrir(item, data):
                hasta = item.first_seen_at.date() + timedelta(days=DIAS_EN_ESPERA)
                item.extra["en_espera_hasta"] = hasta.isoformat()
                logger.warning(
                    "Enricher: «no» sin haber podido abrir la página — se "
                    "vuelve a preguntar mañana: [%s] %s",
                    item.source, item.titulo[:80],
                )
                continue
            _apply_enrichment(item, data)
            enriched += 1
        except Exception as exc:
            failed += 1
            logger.warning(
                "Enricher: fallo al enriquecer [%s] %s: %s",
                item.source, item.titulo[:60], exc,
            )
    for item in items:
        _apuntar(item)

    logger.info(
        "Enricher v2: %d/%d items enriquecidos (%d fallidos)",
        enriched, len(items), failed,
    )
    _log_uso("Enricher", uso)
    if TESTIGO:
        _log_uso("Testigo", uso_testigo, TESTIGO)
        logger.info("Testigo: %d discrepancias en %d items", discrepancias, len(items))
    return items


def _descartado_por_regla(item: Item) -> bool:
    """Lo que el perfil descarta siempre no se le pregunta a la IA (spec 011).

    El 4/11/2026 el BOE trajo 17 concursos de traslados casi con el mismo texto. La IA
    dio por buenos 13, y solo valía el de Madrid."""
    departamento = normalize((item.extra or {}).get("departamento") or "")
    if not departamento:
        return False  # no se sabe quién lo publica: decide la IA
    titulo = normalize(item.titulo)
    for d in get_active_profile().descartes:
        if re.search(d.titulo, titulo) and re.search(d.departamento, departamento):
            _apply_enrichment(item, {
                "is_relevant": False, "relevance_reason": d.motivo, "process_type": d.tipo,
                "organismo": item.extra["departamento"],
            })
            logger.info("Descartado por una regla: [%s] %s", item.source, item.titulo[:80])
            return True
    return False


def plazos_de_ficha(storage: Storage, hoy: Optional[date] = None) -> int:
    """Pone a lo ya guardado y abierto la fecha que da la web en su campo, con la última
    copia de su página. Sin IA y sin avisar. Devuelve cuántos cambia."""
    patrones = get_active_profile().fecha_en_ficha
    if not patrones:
        return 0
    # Una página que cambia se guarda otra vez: solo cuenta la última.
    ultimos = {i.url: i for i in storage.iter_full_items()
               if i.source in patrones and i.is_relevant}
    cambiados = 0
    for item in ultimos.values():
        copia = storage.get_detail_snapshot(item.url)
        ficha = fecha_de_ficha(copia[1], patrones[item.source]) if copia else None
        if (ficha and ficha >= (hoy or date.today())
                and ficha.isoformat() != item.deadline_inscripcion):
            _poner_plazo(item, ficha, estimado=False)
            storage.update_plazo(item)
            cambiados += 1
    if cambiados:
        logger.info("Plazos corregidos con la fecha de su web: %d", cambiados)
    return cambiados


def _apuntar(item: Item) -> None:
    """Deja en el item lo que se puede comprobar en lo leído, haya contestado la IA o
    no (spec 006). El plazo, solo en su propia página: la IA abre también otras."""
    extra = item.extra or {}
    propia = item.url.split("#")[0]
    abiertas = extra.get("paginas") or []
    suyo = "\n".join([extra.get("raw_text") or ""]
                     + [t for url, t in abiertas if url.split("#")[0] == propia])
    visto = {"leido": False, **porque.marcas(item, suyo)}
    if any(porque.se_ha_leido(item.titulo, t) for _, t in abiertas):
        visto["leido"] = True
    # Solo se cita su página: ni lo que resume la fuente ni una de muchos anuncios. El BOE
    # y el BOCM se leen aparte (`leer_bases.anuncios`): aquí llegan con palabras partidas.
    pagina = "\n".join([extra.get("pagina") or ""]
                       + [t for url, t in abiertas if url == item.url])
    if pagina.strip() and "#" not in item.url and item.source not in motivos.BOLETINES:
        extra = {**extra, "citas": motivos.citas(item, pagina)}
    item.extra = {**extra, "porque": porque.juntar_marcas(visto, extra.get("porque") or {})}


def contar_plazos(storage: Storage, hoy: Optional[date] = None, limite: int = 20) -> int:
    """Lee los anuncios de BOE y BOCM sin fecha de cierre y cuenta su plazo, sin IA.

    El 22/12/2026 la IA estaba sin saldo y una plaza con «veinte (20) días naturales»
    escritos salió como si no hubiera plazo. Cada anuncio se lee una vez; si no se
    puede abrir, se vuelve a intentar al día siguiente. Las subvenciones, también con
    la fecha contada: el día está en su ficha oficial. Devuelve cuántos plazos."""
    hoy = hoy or date.today()
    desde = hoy - timedelta(days=porque.DIAS_SIN_FECHA)
    vistos, textos = storage.get_porques(), storage.get_textos()
    faltan = [
        i for i in storage.iter_full_items()
        if i.source in ("boe", "bocm") and i.is_relevant is not False
        and (not i.deadline_inscripcion or i.deadline_estimated)
        and i.fase in (None, "convocatoria") and i.fecha >= desde
        and (bases.es_subvencion(i.titulo) or not (
            i.deadline_inscripcion or (vistos.get(i.id_hash) or {}).get("leido")))
    ]
    contados = 0
    for item in faltan[-limite:]:
        texto = textos.get(item.id_hash) or ""
        if not porque.se_ha_leido(item.titulo, texto):
            texto = _fetch_body_full(item.url)
        visto = porque.marcas(item, texto)
        ficha = bases.cierre_de_subvencion(texto)
        # Un festivo alarga unos días: si no cuadra con el anuncio, es de otra cosa.
        tope = date.fromisoformat(visto.get("pide") or "9999-01-01") + timedelta(
            days=porque.DIAS_FESTIVOS)
        if ficha and item.fecha.isoformat() <= ficha <= tope.isoformat():
            visto["pide"] = ficha
            visto.pop("calculada", None)
            if ficha != item.deadline_inscripcion:  # lo recordado era para otro día
                storage.olvidar_recordatorios(item.id_hash)
        if visto:
            storage.guardar_porque(item.id_hash, visto)
        if visto.get("pide"):
            contados += 1
            logger.info("Plazo contado sin IA: %s → %s", item.titulo[:80], visto["pide"])
    if faltan:
        logger.info("Plazos sin IA: %d anuncios sin fecha, %d contados",
                    len(faltan[-limite:]), contados)
    return contados


def _no_sin_abrir(item: Item, data: dict) -> bool:
    """¿Es un «no» a ciegas? La IA descartó el item, casi sin texto, y la web
    no respondió ni una vez. Casos reales: Policía Nacional (BOE-A-2026-795) y
    Elche, descartadas de forma definitiva por un timeout del BOE."""
    if _coerce_bool(data.get("is_relevant")) is not False:
        return False
    if _descargas["ok"] or not _descargas["fallo"]:
        return False
    if len((item.extra or {}).get("raw_text") or "") >= PRECARGA_CHARS:
        return False
    limite = item.first_seen_at.date() + timedelta(days=DIAS_EN_ESPERA)
    return datetime.now(timezone.utc).date() < limite


def _get(url: str):
    """GET de una página para la IA, con reintento, que apunta si fue bien."""
    try:
        resp = con_reintento(lambda: requests.get(
            url,
            timeout=FETCH_TIMEOUT_SECONDS,
            stream=True,
            headers={
                "User-Agent": USER_AGENT,
                "Accept": "text/html,application/xhtml+xml,application/pdf,application/json,*/*",
            },
            allow_redirects=True,
        ))
    except requests.RequestException:
        _descargas["fallo"] += 1
        raise
    if resp.status_code == 200:
        _descargas["ok"] += 1
    elif resp.status_code == 429 or resp.status_code >= 500:
        _descargas["fallo"] += 1
    return resp


def _precargar(item: Item) -> None:
    """Si el texto del item es corto, le añade el cuerpo de su página. Si es largo y trae
    direcciones recortadas (el cambio de una página vigilada), solo las completa."""
    if item.extra is None:
        item.extra = {}
    raw = item.extra.get("raw_text") or ""
    if len(raw) >= PRECARGA_CHARS:
        if enlaces.RECORTADA_RE.search(raw):
            item.extra["raw_text"] = enlaces.completar(raw, _fetch_body_full(item.url))
        return
    body = _fetch_body_full(item.url)
    if body and not body.startswith("ERROR"):
        item.extra["raw_text"] = f"{raw}\n\n{body}" if raw else body
        item.extra["pagina"] = body


def _con_testigo(client, item: Item, data: dict, uso: dict) -> tuple:
    """Pasa el item por el testigo. Si el testigo dice SÍ y el modelo NO, manda
    lo del testigo (no se pierde el aviso). Devuelve (datos, 1 si discrepan)."""
    try:
        testigo = _enrich_one(client, item, uso, modelo=TESTIGO)
    except Exception as exc:
        logger.warning("Testigo: fallo con [%s] %s: %s", item.source, item.titulo[:60], exc)
        return data, 0
    si_modelo = _coerce_bool(data.get("is_relevant")) is True
    si_testigo = _coerce_bool(testigo.get("is_relevant")) is True
    if si_modelo == si_testigo:
        return data, 0
    logger.warning(
        "Testigo: %s dice %s y %s dice %s — [%s] %s",
        MODEL, "SÍ" if si_modelo else "NO", TESTIGO, "SÍ" if si_testigo else "NO",
        item.source, item.titulo[:80],
    )
    return (testigo if si_testigo else data), 1


def enrich_pending(
    storage: Storage,
    solo_sin_resumir: bool = False,
    excluir: Optional[set] = None,
    limite: Optional[int] = None,
) -> int:
    """Enriquece los items de BD que aún no estén en `ENRICHMENT_VERSION`.

    Idempotente — recorre todos los items con `enriched_version IS NULL`
    o `< ENRICHMENT_VERSION` (es decir, sin enriquecer o con summary v1
    pendiente de actualizar a la estructura v2). Persiste el resultado en
    BD vía `update_enrichment` y devuelve el nº de items efectivamente
    enriquecidos.

    Importante: los items reconstruidos desde la BD NO traen `raw_text`, salvo
    lo que contó la fuente si era corto (`textos_sin_resumir`). Antes de pasarlos al LLM, pre-cargamos el body de
    cada URL llamando a `_fetch_body_full` (whitelist anti-SSRF, sin
    recortar al final) — así los snippets dirigidos pueden hacer su
    trabajo y el LLM recibe la evidencia exacta del match. Sin este
    paso, items BOE largos se enriquecían como falso negativo porque
    Sonnet veía un raw_text vacío y luego fetch_url le recortaba a 30k
    chars, dejando fuera los anexos con plazas de Enfermería.

    Pensado para correr desde el workflow `maintenance.yml` cuando se
    sube `ENRICHMENT_VERSION` o se incorporan los nuevos campos.
    """
    pending = storage.iter_items_for_enrichment()
    # Reintento diario (spec 002): solo los que NUNCA se resumieron (p. ej.
    # porque la API falló ese día), sin los de este mismo run y con tope.
    # Los de versión antigua quedan para el mantenimiento.
    if solo_sin_resumir:
        desde = datetime.now(timezone.utc).date() - timedelta(days=DIAS_DE_REINTENTO)
        pending = [
            i for i in pending
            if i.enriched_version is None and i.id_hash not in (excluir or set())
            and i.first_seen_at.date() >= desde
        ]
    if limite is not None:
        pending = pending[:limite]
    if not pending:
        logger.info("Enricher: no hay items pendientes de enriquecimiento")
        return 0

    logger.info(
        "Enricher: %d items pendientes (objetivo v%d) — pre-cargando bodies",
        len(pending), ENRICHMENT_VERSION,
    )
    fetched = 0
    textos = storage.get_textos()
    enrichable: list[Item] = []
    preserved = 0
    for item in pending:
        if item.extra is None:
            item.extra = {}
        if textos.get(item.id_hash):
            # Lo que contó la fuente el día que se vio; si es poco, más la página.
            item.extra["raw_text"] = textos[item.id_hash]
            _precargar(item)
            fetched += 1
        elif not item.extra.get("raw_text"):
            body = _fetch_body_full(item.url)
            if body and not body.startswith("ERROR"):
                item.extra["raw_text"] = body
                fetched += 1
                if BACKFILL_FETCH_DELAY_S:
                    time.sleep(BACKFILL_FETCH_DELAY_S)
        if item.extra.get("raw_text"):
            enrichable.append(item)
        elif (item.enriched_version or 0) >= 2:
            # Ya tenía enriquecimiento ESTRUCTURADO (deadline, plazas…) y no
            # hemos podido recargar el body. Re-enriquecer sin cuerpo daría un
            # resultado degradado que MACHACARÍA esos campos buenos (pasó con
            # 24 items BOE cuando el host dio timeout en el backfill). Lo
            # preservamos: mantiene su versión anterior y un maintenance futuro
            # lo reintentará cuando la fuente responda.
            preserved += 1
            logger.info(
                "enrich_pending: %s sin body — se preserva su enriquecimiento "
                "v%s (no se machaca)", item.id_hash, item.enriched_version,
            )
        else:
            # Sin enriquecimiento estructurado previo que perder: se enriquece
            # igualmente (puede salir como FP, pero no hay datos que erosionar).
            enrichable.append(item)
    logger.info(
        "Enricher: %d/%d bodies pre-cargados; %d items a enriquecer, %d "
        "preservados sin body", fetched, len(pending), len(enrichable), preserved,
    )

    if not enrichable:
        logger.info("Enricher: nada que re-enriquecer (todo preservado)")
        return 0

    enriched = enrich(enrichable)
    n = 0
    vistos = storage.get_porques()
    for item in enriched:
        if item.enriched_version is not None:
            storage.update_enrichment(item)
            n += 1
        # Lo que conteste la IA no borra un plazo que ya se había comprobado.
        visto = porque.juntar_marcas(vistos.get(item.id_hash, {}), porque.marcas_de(item))
        if visto:
            storage.guardar_porque(item.id_hash, visto)
        if item.extra.get("citas"):
            storage.guardar_citas(item.id_hash, item.extra["citas"])
    logger.info(
        "Enricher: %d/%d items recibieron enriquecimiento v%d",
        n, len(pending), ENRICHMENT_VERSION,
    )
    return n


def _fetch_body_full(url: str) -> str:
    """Descarga el body de una URL y devuelve texto plano SIN truncar.

    Usado por `enrich_pending` para repoblar `Item.extra["raw_text"]` con
    el cuerpo completo, de forma que `_extract_relevant_snippets` pueda
    localizar las menciones relevantes aunque vivan en el char 100k+.

    Comparte whitelist y validaciones con `_run_fetch_url` (la tool que
    usa el LLM), pero NO trunca a `MAX_FETCH_TEXT_CHARS` — el snippet
    extractor se encarga del recorte inteligente cuando construye el
    prompt. Si la URL no es válida o sale de whitelist, devuelve string
    vacío (caller maneja el caso).
    """
    if not url or not isinstance(url, str):
        return ""
    try:
        parsed = urlparse(url)
    except Exception:
        return ""
    if parsed.scheme not in ("http", "https"):
        return ""
    host = (parsed.hostname or "").lower()
    if host not in ALLOWED_FETCH_HOSTS:
        logger.debug("enrich_pending: URL fuera de whitelist (%s) — saltando", host)
        return ""

    try:
        resp = _get(url)
    except requests.RequestException as exc:
        logger.warning("enrich_pending: fetch de %s falló: %s", url, exc)
        return ""

    final_host = (urlparse(resp.url).hostname or "").lower()
    if final_host not in ALLOWED_FETCH_HOSTS:
        resp.close()
        return ""
    if resp.status_code != 200:
        resp.close()
        return ""

    body = bytearray()
    for chunk in resp.iter_content(chunk_size=8192):
        if not chunk:
            continue
        body.extend(chunk)
        if len(body) >= MAX_FETCH_BYTES:
            body = body[:MAX_FETCH_BYTES]
            break
    resp.close()

    content_type = (resp.headers.get("content-type") or "").lower()
    is_pdf = "pdf" in content_type or url.lower().endswith(".pdf")
    if is_pdf:
        return extract_pdf_text(bytes(body))
    return extract_clean_text(
        bytes(body), separator="\n", collapse_lines=True, enlaces_enteros=True
    )


# ---------------------------------------------------------------------------
# Loop interno con tool use
# ---------------------------------------------------------------------------

def _enrich_one(client, item: Item, uso: Optional[dict] = None,
                modelo: Optional[str] = None) -> dict[str, Any]:
    """Lanza la conversación con Sonnet hasta obtener el JSON final.

    Limita a `MAX_TOOL_ITERATIONS` para que un item no dispare un loop
    runaway; en la última vuelta se le quita la herramienta para que conteste.
    Si aun así no hay respuesta, excepción y el item queda sin enriquecer (lo
    captura el `try/except` del caller).
    """
    modelo = modelo or MODEL
    ajustes: dict[str, Any] = {"max_tokens": MAX_TOKENS}
    if modelo not in _MODELOS_SIN_ESFUERZO:
        ajustes = {"max_tokens": MAX_TOKENS_CON_ESFUERZO,
                   "output_config": {"effort": "low"}}
    user_content = _build_initial_user_content(item)
    messages: list[dict[str, Any]] = [
        {"role": "user", "content": user_content},
    ]

    for iteration in range(MAX_TOOL_ITERATIONS):
        # Caché (spec 002): el sistema y la herramienta se repiten en cada
        # llamada, y en el bucle cada vuelta reenvía todo lo anterior. Un
        # marcador en el sistema y otro en el último tool_result hacen que se
        # cobre al 10 % lo ya enviado. Máximo 4 marcadores: sistema + uno por
        # vuelta de herramienta (≤ 3 con MAX_TOOL_ITERATIONS = 4).
        # En la última vuelta no puede pedir más páginas: contesta con lo que
        # tiene. Si no, el item se quedaba sin resumir y volvía a gastar 4
        # llamadas cada día (plaza de San Fernando de Henares, 22/12/2026).
        ultima = ({"tool_choice": {"type": "none"}}
                  if iteration == MAX_TOOL_ITERATIONS - 1 else {})
        resp = client.messages.create(
            model=modelo,
            **ajustes,
            system=[{"type": "text", "text": SYSTEM_PROMPT,
                     "cache_control": {"type": "ephemeral"}}],
            tools=[FETCH_URL_TOOL],
            messages=messages,
            **ultima,
        )
        _sumar_uso(uso, resp)

        if resp.stop_reason == "tool_use":
            # Acumula la respuesta del modelo (incluye tool_use blocks) y
            # devuelve los tool_results en el siguiente turno user.
            messages.append({"role": "assistant", "content": resp.content})
            tool_results = []
            for block in resp.content:
                if getattr(block, "type", None) == "tool_use":
                    if block.name != "fetch_url":
                        result_text = (
                            f"ERROR: tool '{block.name}' no soportada"
                        )
                    else:
                        url = (block.input or {}).get("url", "")
                        result_text = _run_fetch_url(url)
                        if not result_text.startswith("ERROR"):
                            item.extra.setdefault("paginas", []).append((url, result_text))
                    tool_results.append({
                        "type": "tool_result",
                        "tool_use_id": block.id,
                        "content": result_text,
                    })
            if not tool_results:
                # stop_reason era tool_use pero no había bloques tool_use →
                # estado inconsistente, abortamos.
                raise RuntimeError("tool_use sin bloques tool_use")
            tool_results[-1]["cache_control"] = {"type": "ephemeral"}
            if iteration == MAX_TOOL_ITERATIONS - 2:
                # Sin decírselo, a veces contesta vacío (probado con la IA real).
                tool_results.append({"type": "text", "text": (
                    "No puedes consultar más páginas. Responde ahora con el JSON "
                    "final usando lo que ya tienes; pon null en lo que no sepas.")})
            messages.append({"role": "user", "content": tool_results})
            continue

        if resp.stop_reason in ("end_turn", "stop_sequence"):
            text = "".join(
                b.text for b in resp.content
                if getattr(b, "type", None) == "text"
            ).strip()
            if not text:
                raise ValueError("respuesta final vacía del LLM")
            return _parse_json_block(text)

        raise RuntimeError(
            f"stop_reason inesperado: {resp.stop_reason!r}"
        )

    raise RuntimeError(
        f"loop excedió {MAX_TOOL_ITERATIONS} iteraciones sin respuesta final"
    )


def _build_initial_user_content(item: Item) -> str:
    raw_text = ""
    if isinstance(item.extra, dict):
        raw_text = item.extra.get("raw_text", "") or ""

    # Construcción del bloque de texto auxiliar:
    # - Primeros ~4KB para contexto general (organismo, fechas iniciales).
    # - Snippets dirigidos con ventanas de 400 chars alrededor de cada
    #   palabra clave. Esto es decisivo para items BOE largos (>100KB)
    #   donde las plazas concretas viven más allá del char 80000 — un
    #   simple truncado al inicio nunca las ve.
    if raw_text:
        head = raw_text[:4000]
        snippets = _extract_relevant_snippets(raw_text, max_snippets=6)
        snippet_block = ""
        if snippets:
            snippet_block = (
                "\n\n[Fragmentos relevantes localizados por el matcher "
                "automático en el cuerpo descargado:]\n"
                + "\n---\n".join(snippets)
            )
        # Snippets de la sección de PLAZO (presupuesto aparte: la fecha de
        # cierre suele vivir lejos de las menciones de la especialidad, así que
        # no debe competir por el cupo de los snippets de arriba). Ventana algo
        # más amplia para arrastrar el "a partir del día siguiente a la
        # publicación en el BOE" completo.
        deadline_snippets = _extract_relevant_snippets(
            raw_text, window=500, max_snippets=2,
            keywords=_SNIPPET_KEYWORDS_DEADLINE,
        )
        if deadline_snippets:
            snippet_block += (
                "\n\n[Fragmentos del plazo de presentación localizados en el "
                "cuerpo (para extraer/calcular el deadline):]\n"
                + "\n---\n".join(deadline_snippets)
            )
        # Tope total para no saturar el prompt.
        body_section = (head + snippet_block)[:MAX_TEXT_CHARS]
    else:
        body_section = "(no disponible)"

    # Estado declarado por la fuente (hoy solo UAM: Resuelta/Abierta/Cerrada/
    # Próxima apertura). Se pasa como CONTEXTO para afinar `fase`; el prompt
    # aclara que NO es criterio de `is_relevant`.
    state = ""
    if isinstance(item.extra, dict):
        state = item.extra.get("state") or ""
    state_line = f"- Estado declarado por la fuente: {state}\n" if state else ""

    return (
        "Convocatoria detectada por el sistema:\n"
        f"- Fuente: {item.source}\n"
        f"- Categoría heurística: {item.categoria}\n"
        f"- Título: {item.titulo[:300]}\n"
        f"- URL: {item.url}\n"
        f"- Fecha de detección: {item.fecha}\n"
        f"{state_line}"
        f"- Texto adicional disponible:\n{body_section}\n\n"
        "Devuelve el JSON estructurado siguiendo el schema definido en las "
        "instrucciones del sistema. Llama a `fetch_url` solo si necesitas "
        "datos que no están arriba."
    )


# Keywords ordenadas por prioridad: las que confirman match positivo del
# extractor van primero (HIGH); las contextuales (WEAK / genéricas) detrás.
# Esto importa porque en items BOE largos las menciones genéricas de
# "Prevención de Riesgos Laborales" aparecen a lo largo del documento
# (lactancia, gestión, etc.) y saturarían el max_snippets antes de llegar
# a las menciones STRONG (que están en el listado de plazas, hacia el
# final). Procesamos HIGH primero para garantizar que llegan al prompt.
# Vienen del perfil activo (ver vigia/_default_profile.py).
_SNIPPET_KEYWORDS_HIGH = get_active_profile().enricher_snippet_keywords_high
_SNIPPET_KEYWORDS_LOW = get_active_profile().enricher_snippet_keywords_low
# Anclas para inyectar la sección de PLAZO/cierre, que suele vivir lejos de
# las menciones de la especialidad (ver _build_initial_user_content).
_SNIPPET_KEYWORDS_DEADLINE = list(
    get_active_profile().enricher_snippet_keywords_deadline
)


def _extract_relevant_snippets(
    text: str,
    window: int = 400,
    max_snippets: int = 6,
    keywords: Optional[list[str]] = None,
) -> list[str]:
    """Devuelve hasta `max_snippets` ventanas de ~`window` chars centradas
    en cada match de las keywords. Fusiona ventanas que se solapan para no
    duplicar contexto.

    Estrategia: procesa primero las keywords HIGH (prueba directa de la
    especialidad de Enfermería del Trabajo) hasta agotar `max_snippets`;
    si sobra cupo, rellena con keywords LOW (contexto de PRL/salud
    laboral). Sin esto, en items BOE largos los matches genéricos de
    "Prevención de Riesgos Laborales" en bloques tempranos del documento
    se comían todo el cupo antes de llegar a la sección de plazas.

    Pensado para inyectar al prompt del enricher cuando el cuerpo del
    item es demasiado largo para mandarlo entero (HTML BOE: 100-300KB).
    """
    if not text:
        return []

    text_lower = text.lower()
    half = window // 2

    def _find_spans(keywords: list[str]) -> list[tuple[int, int]]:
        spans: list[tuple[int, int]] = []
        for kw in keywords:
            start = 0
            while True:
                idx = text_lower.find(kw, start)
                if idx == -1:
                    break
                spans.append((idx, idx + len(kw)))
                start = idx + 1
                if len(spans) > 500:
                    break
            if len(spans) > 500:
                break
        return sorted(spans)

    def _spans_to_windows(
        spans: list[tuple[int, int]],
        existing: list[tuple[int, int]],
    ) -> list[tuple[int, int]]:
        out = list(existing)
        for s, e in spans:
            ws, we = max(0, s - half), min(len(text), e + half)
            # Fusionar con ventanas existentes que solapen (independiente
            # del orden de inserción HIGH/LOW).
            merged = False
            for i, (xs, xe) in enumerate(out):
                if ws <= xe and we >= xs:
                    out[i] = (min(xs, ws), max(xe, we))
                    merged = True
                    break
            if not merged:
                out.append((ws, we))
            if len(out) >= max_snippets:
                break
        return out

    if keywords is not None:
        # Lista explícita (p.ej. anclas de plazo): sin distinción HIGH/LOW.
        final_windows = _spans_to_windows(_find_spans(list(keywords)), [])
    else:
        # 1. Procesar HIGH primero (tomamos hasta max_snippets matches HIGH).
        high_windows = _spans_to_windows(_find_spans(_SNIPPET_KEYWORDS_HIGH), [])
        # 2. Si queda cupo, rellenar con LOW.
        final_windows = (
            high_windows
            if len(high_windows) >= max_snippets
            else _spans_to_windows(_find_spans(_SNIPPET_KEYWORDS_LOW), high_windows)
        )

    if not final_windows:
        return []

    # 3. Ordenar por offset y materializar el texto.
    final_windows.sort()
    snippets = []
    for ws, we in final_windows[:max_snippets]:
        snippet = text[ws:we].replace("\n", " ").strip()
        prefix = "…" if ws > 0 else ""
        suffix = "…" if we < len(text) else ""
        snippets.append(prefix + snippet + suffix)
    return snippets


# ---------------------------------------------------------------------------
# Tool runner — fetch_url con whitelist anti-SSRF
# ---------------------------------------------------------------------------

def _run_fetch_url(url: str) -> str:
    """Descarga la URL y devuelve texto extraído. Devuelve mensaje de error
    como string si algo falla (no lanza excepciones — el LLM debe poder
    seguir trabajando con el resto de información)."""
    if not url or not isinstance(url, str):
        return "ERROR: url ausente o no es string"

    try:
        parsed = urlparse(url)
    except Exception:
        return "ERROR: url malformada"

    if parsed.scheme not in ("http", "https"):
        return f"ERROR: scheme '{parsed.scheme}' no permitido (solo http/https)"

    host = (parsed.hostname or "").lower()
    if host not in ALLOWED_FETCH_HOSTS:
        return (
            f"ERROR: dominio '{host}' fuera de la whitelist. "
            f"Permitidos: {', '.join(sorted(ALLOWED_FETCH_HOSTS))}"
        )

    try:
        resp = _get(url)
    except requests.RequestException as exc:
        return f"ERROR: request fallida ({exc.__class__.__name__}: {exc})"

    # Validar el host final tras redirects (defensa adicional anti-SSRF).
    final_host = (urlparse(resp.url).hostname or "").lower()
    if final_host not in ALLOWED_FETCH_HOSTS:
        resp.close()
        return f"ERROR: redirect a dominio no permitido ('{final_host}')"

    if resp.status_code != 200:
        resp.close()
        return f"ERROR: HTTP {resp.status_code}"

    body = bytearray()
    for chunk in resp.iter_content(chunk_size=8192):
        if not chunk:
            continue
        body.extend(chunk)
        if len(body) >= MAX_FETCH_BYTES:
            body = body[:MAX_FETCH_BYTES]
            break
    resp.close()

    content_type = (resp.headers.get("content-type") or "").lower()
    is_pdf = "pdf" in content_type or url.lower().endswith(".pdf")

    if is_pdf:
        text = extract_pdf_text(bytes(body))
    else:
        text = extract_clean_text(
            bytes(body), separator="\n", collapse_lines=True, enlaces_enteros=True
        )

    if not text.strip():
        return "ERROR: contenido vacío tras extracción"

    if len(text) > MAX_FETCH_TEXT_CHARS:
        return text[:MAX_FETCH_TEXT_CHARS] + "\n[…texto truncado…]"
    return text


# ---------------------------------------------------------------------------
# Parsing y aplicación del JSON al Item
# ---------------------------------------------------------------------------

_JSON_FENCE_RE = re.compile(r"```(?:json)?\s*(\{.*?\})\s*```", re.DOTALL)


def _parse_json_block(text: str) -> dict[str, Any]:
    """Intenta extraer el JSON del texto del LLM.

    Acepta tres formatos:
      1. JSON puro (todo el texto es el objeto).
      2. JSON envuelto en ```json … ``` (markdown fence).
      3. Cualquier objeto JSON encerrado en {} dentro del texto.
    """
    text = text.strip()
    # 1. JSON directo
    if text.startswith("{") and text.endswith("}"):
        return json.loads(text)
    # 2. Fence ```json ... ```
    m = _JSON_FENCE_RE.search(text)
    if m:
        return json.loads(m.group(1))
    # 3. Primer { ... último } por matching de llaves
    start = text.find("{")
    end = text.rfind("}")
    if start != -1 and end != -1 and end > start:
        return json.loads(text[start:end + 1])
    raise ValueError("no se encontró bloque JSON en la respuesta del LLM")


# Conjuntos válidos para sanitizar valores enum del LLM. Los process_type vienen
# del perfil activo (cada bot declara los suyos en vigia/profile.py); el default
# genérico reproduce el conjunto histórico. _VALID_FASES es común a todos.
_VALID_PROCESS_TYPES = frozenset(get_active_profile().valid_process_types)
_VALID_FASES = {
    "convocatoria", "admitidos_provisional", "admitidos_definitivo",
    "examen", "calificacion", "propuesta_nombramiento", "otro",
}
_DATE_RE = re.compile(r"^\d{4}-\d{2}-\d{2}$")


def _apply_enrichment(item: Item, data: dict[str, Any]) -> None:
    """Vuelca el dict del LLM en el `Item`, validando tipos y enums.

    Cualquier valor no reconocido se baja a `None` o al fallback "otro".
    Esto evita corromper la BD con strings que el frontend no sabría pintar.
    """
    item.is_relevant = _coerce_bool(data.get("is_relevant"))
    item.relevance_reason = _coerce_str(data.get("relevance_reason"))

    pt = _coerce_str(data.get("process_type"))
    item.process_type = pt if pt in _VALID_PROCESS_TYPES else (
        "otro" if pt else None
    )
    # Tipos que el perfil no quiere (spec 003: enfermería excluye "temporal").
    # Se lee el perfil al usarlo, no al importar (regla 7 del núcleo).
    if (
        item.process_type in get_active_profile().excluded_process_types
        and item.is_relevant is not False
    ):
        item.is_relevant = False
        motivo = f"Excluido por el perfil: proceso de tipo «{item.process_type}»."
        item.relevance_reason = (
            f"{motivo} {item.relevance_reason}" if item.relevance_reason else motivo
        )

    item.summary = _coerce_str(data.get("summary"))
    item.organismo = _coerce_str(data.get("organismo"))
    item.centro = _coerce_str(data.get("centro"))
    item.plazas = _coerce_int(data.get("plazas"))

    deadline = _coerce_str(data.get("deadline_inscripcion"))
    item.deadline_inscripcion = deadline if (deadline and _DATE_RE.match(deadline)) else None
    # `deadline_estimated`: True si el LLM calculó la fecha de un plazo relativo
    # ("N días desde la publicación"). Solo tiene sentido si hay deadline.
    item.deadline_estimated = (
        bool(_coerce_bool(data.get("deadline_estimated")))
        if item.deadline_inscripcion else None
    )

    fpub = _coerce_str(data.get("fecha_publicacion_oficial"))
    item.fecha_publicacion_oficial = fpub if (fpub and _DATE_RE.match(fpub)) else None

    item.tasas_eur = _coerce_float(data.get("tasas_eur"))
    extra = item.extra or {}
    leido = "\n".join([extra.get("raw_text") or ""]
                      + [t for _, t in extra.get("paginas") or []])
    item.url_bases = enlaces.entera(_coerce_str(data.get("url_bases")), leido)
    item.url_inscripcion = enlaces.entera(_coerce_str(data.get("url_inscripcion")), leido)

    reqs = data.get("requisitos_clave")
    if isinstance(reqs, list):
        item.requisitos_clave = [str(x) for x in reqs if x is not None][:8]
    else:
        item.requisitos_clave = None

    fase = _coerce_str(data.get("fase"))
    item.fase = fase if fase in _VALID_FASES else (
        "otro" if fase else None
    )

    item.next_action = _coerce_str(data.get("next_action"))
    _corregir_plazo(item, _coerce_str(data.get("fase")))
    item.confidence = _coerce_float(data.get("confidence"))
    item.enriched_at = datetime.now(timezone.utc).isoformat()
    item.enriched_version = ENRICHMENT_VERSION


_MESES = ("enero febrero marzo abril mayo junio julio agosto septiembre octubre "
          "noviembre diciembre").split()


def _cambiar_fecha(texto: Optional[str], vieja: Optional[str], nueva: date) -> Optional[str]:
    """Sustituye en `texto` la fecha `vieja` (YYYY-MM-DD), escrita como sea."""
    if not texto or not vieja:
        return texto
    try:
        v = date.fromisoformat(vieja)
    except ValueError:  # la IA dio un día que no existe (30 de febrero)
        return texto
    texto = re.sub(rf"\b0?{v.day}/0?{v.month}/{v.year}\b", nueva.strftime("%d/%m/%Y"), texto)
    texto = texto.replace(vieja, nueva.isoformat())
    return re.sub(
        rf"\b{v.day} de {_MESES[v.month - 1]}\b(?: de {v.year}\b)?",
        f"{nueva.day} de {_MESES[nueva.month - 1]} de {nueva.year}", texto, flags=re.IGNORECASE)


def _poner_plazo(item: Item, nueva: date, estimado: bool) -> None:
    """Cambia la fecha de cierre, también en el resumen y la acción, que la citan: que
    no se contradigan."""
    for campo in ("next_action", "summary"):
        setattr(item, campo, _cambiar_fecha(
            getattr(item, campo), item.deadline_inscripcion, nueva))
    item.deadline_inscripcion = nueva.isoformat()
    item.deadline_estimated = estimado


def _corregir_plazo(item: Item, fase: Optional[str]) -> None:
    """Los plazos «N días desde la publicación» los cuenta el código, no la IA
    (ver `vigia/plazos.py`). Una fecha escrita en las bases no se toca, salvo que la web
    la dé en un campo suyo: entonces vale la del campo."""
    texto = (item.extra or {}).get("raw_text") or ""
    ficha = fecha_de_ficha(texto, get_active_profile().fecha_en_ficha.get(item.source))
    if ficha:
        if ficha.isoformat() != item.deadline_inscripcion:
            logger.info("Plazo de [%s] %s: %s según la IA, %s según su web",
                        item.source, item.titulo[:60], item.deadline_inscripcion, ficha)
        _poner_plazo(item, ficha, estimado=False)
        return
    escrita = item.deadline_inscripcion and not item.deadline_estimated
    if escrita:
        return
    if not texto:
        return  # sin las bases delante no hay con qué comprobarla
    calculada = None
    # Sin fecha de la IA solo se pone en convocatorias: en una lista o una nota,
    # un plazo suelto del texto no sería el de inscripción.
    if item.deadline_inscripcion or fase == "convocatoria":
        calculada = cierre_segun_texto(texto, item.source, item.fecha)
    # Si las bases no lo dejan claro, se queda la fecha de la IA aunque caiga en
    # festivo: correrla al siguiente día hábil podría darla más tarde de la real.
    if calculada and calculada.isoformat() != item.deadline_inscripcion:
        logger.info(
            "Plazo de [%s] %s: %s según la IA, %s contando los días",
            item.source, item.titulo[:60], item.deadline_inscripcion, calculada,
        )
        _poner_plazo(item, calculada, estimado=True)


def _coerce_bool(v: Any) -> Optional[bool]:
    if isinstance(v, bool):
        return v
    if isinstance(v, str):
        s = v.strip().lower()
        if s in ("true", "yes", "si", "sí", "1"):
            return True
        if s in ("false", "no", "0"):
            return False
    return None


def _coerce_str(v: Any) -> Optional[str]:
    if v is None:
        return None
    if isinstance(v, str):
        s = v.strip()
        return s or None
    return str(v)


def _coerce_int(v: Any) -> Optional[int]:
    if v is None or isinstance(v, bool):
        return None
    if isinstance(v, int):
        return v
    if isinstance(v, float):
        return int(v)
    if isinstance(v, str):
        s = v.strip()
        try:
            return int(s)
        except ValueError:
            try:
                return int(float(s))
            except ValueError:
                return None
    return None


def _coerce_float(v: Any) -> Optional[float]:
    if v is None or isinstance(v, bool):
        return None
    if isinstance(v, (int, float)):
        return float(v)
    if isinstance(v, str):
        try:
            return float(v.strip().replace(",", "."))
        except ValueError:
            return None
    return None


# ---------------------------------------------------------------------------
# Registro de uso (spec 002): tokens por run, para medir el gasto real
# ---------------------------------------------------------------------------

def _uso_vacio() -> dict:
    return {"llamadas": 0, "entrada": 0, "salida": 0, "cache_escrita": 0, "cache_leida": 0}


def _sumar_uso(uso: Optional[dict], resp) -> None:
    if uso is None:
        return
    uso["llamadas"] += 1
    u = getattr(resp, "usage", None)
    if u is None:
        return
    uso["entrada"] += getattr(u, "input_tokens", 0) or 0
    uso["salida"] += getattr(u, "output_tokens", 0) or 0
    uso["cache_escrita"] += getattr(u, "cache_creation_input_tokens", 0) or 0
    uso["cache_leida"] += getattr(u, "cache_read_input_tokens", 0) or 0


def _log_uso(quien: str, uso: dict, modelo: Optional[str] = None) -> None:
    if not uso["llamadas"]:
        return
    logger.info(
        "%s uso: %d llamadas, entrada %d, salida %d, caché escrita %d, caché leída %d (modelo %s)",
        quien, uso["llamadas"], uso["entrada"], uso["salida"],
        uso["cache_escrita"], uso["cache_leida"], modelo or MODEL,
    )
