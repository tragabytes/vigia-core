"""
Notificador Telegram.

Recibe lista de Item (ya filtrados por el extractor y opcionalmente
enriquecidos por enricher.py) y envía un mensaje Markdown agrupado.

El flujo es:
    extractor.py → [enricher.py en el futuro] → notifier.py

Para interponer enricher.py bastará con:
    items = enricher.enrich(items)   # nueva línea en main.py
Sin tocar nada de este módulo.
"""
from __future__ import annotations

import hmac
import html
import logging
import re
import time
from datetime import date
from typing import Optional

PROCESS_TYPE_LABEL = {
    "oposicion":          "Oposición",
    "bolsa":              "Bolsa",
    "concurso_traslados": "Concurso traslados",
    "interinaje":         "Interinaje",
    "temporal":           "Contrato temporal",
    "otro":               "Otro",
}

FASE_LABEL = {
    "convocatoria":           "Convocatoria",
    "admitidos_provisional":  "Admitidos provisional",
    "admitidos_definitivo":   "Admitidos definitivo",
    "examen":                 "Fechas de examen",
    "calificacion":           "Calificación",
    "propuesta_nombramiento": "Propuesta de nombramiento",
    "otro":                   "Actualización",
}

import requests

from vigia import calendario, motivos, no_encaja
from vigia.config import TELEGRAM_BOT_TOKEN, TELEGRAM_CHAT_ID, USER_AGENT
from vigia.profile import get_active_profile
from vigia.storage import DeadlineReminder, Item

logger = logging.getLogger(__name__)

TELEGRAM_API = "https://api.telegram.org/bot{token}/sendMessage"
MAX_MESSAGE_LEN = 4096  # límite de Telegram
MAX_FORMATOS = 75  # de 100: Telegram gasta más, que enlaza él solo cada dirección suelta

# Segundos de espera entre intentos de un mismo envío (3 intentos en total).
# El 4/12, el 16/12 y el 18/12/2026 Telegram tardó más de 15 s en responder y
# esos avisos se perdieron (DECISIONES D48).
_RETRY_WAITS = (5, 15)


class TelegramUnavailable(Exception):
    """Telegram no respondió tras los reintentos (red, timeout, 429, 5xx).

    `pending` = [(destino, texto, fecha_iso)] de lo que no llegó, para que
    main.py lo guarde en la BD y lo reenvíe en el siguiente run. `destino` es
    la huella de `_destination()`, no el chat_id: la BD de estado es pública.
    """

    def __init__(self, pending: list[tuple[str, str, str]]) -> None:
        super().__init__(f"Telegram no respondió: {len(pending)} envíos sin entregar")
        self.pending = pending

# La URL pública del dashboard (rama gh-pages) viene del perfil activo
# (profile.dashboard_url); se incluye al final de cada notificación para que
# el destinatario pueda inspeccionar el histórico desde un sitio estable.


def send(
    items: list[Item],
    errors: list[tuple[str, str]],
    run_date: Optional[date] = None,
    reminders: Optional[list[DeadlineReminder]] = None,
    citas: Optional[list] = None,
) -> None:
    """
    Envía el resumen del día a Telegram.

    :param items:     Hallazgos nuevos ya deduplicados.
    :param errors:    Lista de (nombre_fuente, mensaje_error) para fuentes que fallaron.
    :param run_date:  Fecha de la ejecución; si None, usa hoy.
    :param reminders: Recordatorios de cierre de plazo a incluir en una sección
                      aparte ("Cierran pronto"). None/[] = sin recordatorios.
    :param citas:     Lo del calendario del perfil que toca hoy (spec 009).
    """
    if not TELEGRAM_BOT_TOKEN or not TELEGRAM_CHAT_ID:
        logger.warning("Credenciales Telegram no configuradas — notificación omitida")
        return

    today = run_date or date.today()
    message = _build_message(items, errors, today, reminders or [], citas or [])
    silencio = not reminders and not citas and _no_merece_sonar(items, today)

    pending: list[tuple[str, str, str]] = []
    for chunk in _split(message):
        for chat_id in _send_chunk(chunk, silencio=silencio):
            # La base es pública: se guarda sin decir qué no encaja (spec 010).
            pending.append((_destination(chat_id), no_encaja.en_publico(chunk),
                            today.isoformat()))
    if pending:
        raise TelegramUnavailable(pending)


def resend_pending(
    pending: list[tuple[str, str, str]],
) -> list[tuple[str, str, str]]:
    """Reenvía lo que Telegram no aceptó en runs anteriores.

    Cada mensaje sale con una línea delante que dice de qué día es, porque
    los «en N días» / «Cierra mañana» se calcularon aquel día. Devuelve lo
    que sigue sin entregarse, en el mismo formato, para volver a guardarlo.
    Si el destinatario ya no está en TELEGRAM_CHAT_ID, se descarta.
    """
    if not pending:
        return []
    if not TELEGRAM_BOT_TOKEN or not TELEGRAM_CHAT_ID:
        logger.warning("Credenciales Telegram no configuradas — reenvío omitido")
        return pending
    by_destination = {_destination(c): c for c in _chat_ids()}
    still_pending: list[tuple[str, str, str]] = []
    for destination, text, fecha_iso in pending:
        chat_id = by_destination.get(destination)
        if chat_id is None:
            logger.warning("Aviso pendiente para un destinatario que ya no está — descartado")
            continue
        try:
            fecha_es = date.fromisoformat(fecha_iso).strftime("%d/%m/%Y")
        except ValueError:
            fecha_es = fecha_iso
        header = (
            f"📬 <b>Con retraso</b>: aviso del {fecha_es} que no llegó "
            "porque Telegram no respondió ese día."
        )
        for chunk in _split(header + "\n\n" + motivos.ese_dia(text)):
            if _send_chunk(chunk, [chat_id]):
                still_pending.append((destination, text, fecha_iso))
                break
    return still_pending


def send_test(message: Optional[str] = None) -> None:
    """Envía un mensaje de prueba para validar credenciales."""
    if message is None:
        message = get_active_profile().test_message
    if not TELEGRAM_BOT_TOKEN or not TELEGRAM_CHAT_ID:
        raise RuntimeError(
            "TELEGRAM_BOT_TOKEN y TELEGRAM_CHAT_ID deben estar en las variables de entorno"
        )
    if _send_chunk(message):
        raise RuntimeError("Telegram no respondió tras varios intentos")
    logger.info("Mensaje de prueba enviado correctamente")


# ---------------------------------------------------------------------------
# Funciones internas
# ---------------------------------------------------------------------------

def _build_message(
    items: list[Item],
    errors: list[tuple[str, str]],
    today: date,
    reminders: Optional[list[DeadlineReminder]] = None,
    citas: Optional[list] = None,
) -> str:
    profile = get_active_profile()
    reminders = reminders or []
    fecha_str = today.strftime("%d/%m/%Y")
    lines: list[str] = [f"🔔 <b>{profile.display_name} — {fecha_str}</b>\n"]

    if items and profile.mensaje_claro:
        from vigia import mensaje_claro  # usa este módulo: evita el ciclo

        for block in mensaje_claro.bloques(items, today, con_porque=True):
            lines.extend(block)
            lines.append("")
    elif items:
        for item in items:
            lines.extend(_safe_block(_format_item, item, today))
            lines.append("")
    elif not reminders and not citas:
        # Sólo "sin novedades" si tampoco hay recordatorios que mostrar.
        lines.append("Sin novedades hoy.\n")

    if reminders:
        lines.append("⏰ <b>Cierran pronto</b>\n")
        for rem in reminders:
            lines.extend(_safe_block(_format_reminder, rem))
            lines.append("")

    for cita in citas or []:
        lines.extend(calendario.bloque(cita))
        lines.append("")

    # `errors` se sigue recibiendo (firma estable para llamadores y mocks de
    # tests), pero por decisión de producto NO se renderiza al usuario: los
    # fallos de fuentes (timeouts, 5xx, 4xx) son ruido de infraestructura no
    # accionable para el destinatario. La visibilidad para el operador se
    # mantiene en los logs de Actions y el dashboard. Ver main.py: con solo
    # errores (sin novedades ni recordatorios) no se llega a enviar nada.

    lines.append("")
    lines.append(f"🛰️ Panel completo: {profile.dashboard_url}")

    return "\n".join(lines)


def _no_merece_sonar(items: list[Item], today: date) -> bool:
    """Lo único del día es algo que ya estaba cerrado (spec 006). Ante un fallo, suena."""
    if not items or not get_active_profile().mensaje_claro:
        return False
    from vigia import mensaje_claro

    try:
        return mensaje_claro.solo_ya_cerrados(items, today)
    except Exception as exc:
        logger.error("No se pudo mirar si el aviso merece sonar: %s", exc)
        return False


def _safe_block(formatter, obj, *args) -> list[str]:
    """Bloque de un aviso; si un dato raro lo rompe, título y enlace.

    Sin esto, un solo item que no se pudiera pintar tumbaría el mensaje entero,
    hoy y todos los días siguientes (se reintenta hasta que sale)."""
    try:
        return formatter(obj, *args)
    except Exception as exc:
        logger.error("No se pudo formatear el aviso de %s: %s", obj.url, exc)
        return [f"<b>{_escape(str(obj.titulo))}</b>", f"🔗 {_escape(str(obj.url))}"]


def _format_reminder(rem: DeadlineReminder) -> list[str]:
    """Bloque compacto para un recordatorio de cierre de plazo.

    Recuerda una convocatoria YA conocida (no es un alta), así que basta
    con título, cuándo cierra y el enlace para apuntarse.
    """
    days = rem.days_left
    if days <= 0:
        when = "HOY"
    elif days == 1:
        when = "mañana"
    else:
        when = f"en {days} días"
    head = f"⏰ <b>Cierra {when}</b>"
    if rem.organismo:
        head += f" — {_escape(rem.organismo)}"
    block = [head, f"<b>{_escape(rem.titulo)}</b>"]
    if rem.veredicto:  # lleva la fecha dentro, y dice para quién es
        icono, negrita, resto = rem.veredicto
        block.append(f"{icono} {_escape(negrita)} {_escape(resto)}")
    else:
        try:
            fecha_es = date.fromisoformat(rem.deadline_inscripcion).strftime("%d/%m/%Y")
            sufijo = " (estimada)" if rem.deadline_estimated else ""
            block.append(f"📅 Cierre: {fecha_es}{sufijo}")
        except (ValueError, TypeError):
            pass
    link = rem.url_inscripcion or rem.url
    block.append(f"✍️ {_escape(link)}")
    if rem.porque:
        block.append(rem.porque)
    return block


def _format_item(item: Item, today: date) -> list[str]:
    """Bloque por convocatoria, aprovechando los campos del enricher v2.

    Si el enricher v2 no ha corrido (sin API key, fallo, item legacy), las
    líneas de plazas/cierre/tasa/bases simplemente se omiten — el formato
    degrada al del enricher v1 (header + título + categoría + summary + url).

    Si el item es un snapshot evolutivo (hash-watcher o DetailWatcher) y el
    diff_summarizer lo ha marcado como cambio sustantivo, el header dice
    "🟡 ACTUALIZACIÓN" en vez de "🟢 NUEVO" e incluye el resumen del
    cambio si está disponible.
    """
    block: list[str] = []
    is_update = item.change_substantive is True
    if is_update:
        header = f"🟡 <b>ACTUALIZACIÓN en {_escape(item.source.upper())}</b>"
        if item.change_summary:
            header += f": {_escape(item.change_summary)}"
    else:
        header = f"🟢 <b>NUEVO en {_escape(item.source.upper())}</b>"
    if item.organismo:
        header += f" — {_escape(item.organismo)}"
    block.append(header)
    block.append(f"<b>{_escape(item.titulo)}</b>")

    # Línea de proceso: tipo · plazas · tasa
    proc_bits: list[str] = []
    if item.process_type:
        proc_bits.append(PROCESS_TYPE_LABEL.get(item.process_type, item.process_type))
    if item.plazas:
        proc_bits.append(f"{item.plazas} plazas")
    if item.tasas_eur is not None:
        proc_bits.append(_format_eur(item.tasas_eur) + " tasa")
    if proc_bits:
        block.append("📊 " + " · ".join(_escape(b) for b in proc_bits))

    # Cierre con countdown
    if item.deadline_inscripcion:
        countdown = _format_countdown(
            item.deadline_inscripcion, today,
            estimated=bool(item.deadline_estimated),
        )
        if countdown:
            block.append(f"⏰ {_escape(countdown)}")

    # Fase del proceso si no es la inicial (evita ruido en convocatorias nuevas)
    if item.fase and item.fase not in ("convocatoria", "otro"):
        fase_label = FASE_LABEL.get(item.fase, item.fase)
        block.append(f"🪪 Fase: {_escape(fase_label)}")

    # Estado declarado por la fuente (hoy solo UAM: Resuelta/Abierta/Cerrada/
    # Próxima apertura). Glifo distinto al de Fase para no confundir ambas líneas.
    state = (item.extra or {}).get("state")
    if state:
        block.append(f"🏷️ Estado: {_escape(state)}")

    # Requisitos clave (enricher v2): vía de acceso (EIR/habilitación),
    # especialidad exigida, experiencia… lo que el usuario necesita para
    # saber si encaja sin abrir las bases.
    if item.requisitos_clave:
        reqs = " · ".join(r for r in item.requisitos_clave if r)
        if reqs:
            block.append(f"📋 Requisitos: {_escape(_truncate(reqs, 220))}")

    # Acción inmediata
    if item.next_action:
        block.append(f"🎯 {_escape(item.next_action)}")

    # Summary (si existe; solo cuando aporta más allá del título)
    if item.summary:
        block.append(f"<i>{_escape(item.summary)}</i>")

    # Enlaces — anuncio principal siempre; bases si difieren del anuncio.
    # Telegram autodetecta URLs crudas en HTML mode, pero los caracteres
    # especiales del HTML (& < >) deben escaparse en el atributo y el texto.
    block.append(f"🔗 {_escape(item.url)}")
    if item.url_bases and item.url_bases != item.url:
        block.append(f"📎 Bases: {_escape(item.url_bases)}")
    # Enlace directo de inscripción si el enricher lo encontró y aporta
    # (distinto del anuncio y de las bases) — el "dónde apuntarse".
    if item.url_inscripcion and item.url_inscripcion not in (item.url, item.url_bases):
        block.append(f"✍️ Inscripción: {_escape(item.url_inscripcion)}")

    # Categoría legacy al final como tag (consume poco y mantiene continuidad
    # con el layout previo)
    block.append(f"📌 {_escape(item.categoria)}")
    return block


def _format_countdown(
    deadline_iso: str, today: date, estimated: bool = False
) -> Optional[str]:
    """Devuelve 'Cierre: DD/MM/YYYY (en N días)' o variantes según signo.
    Si `estimated`, añade '(estimada)' — el plazo se calculó de una expresión
    relativa, no de una fecha escrita literalmente."""
    try:
        dl = date.fromisoformat(deadline_iso)
    except (ValueError, TypeError):
        return None
    days = (dl - today).days
    fecha_es = dl.strftime("%d/%m/%Y")
    if days < 0:
        base = f"Cierre: {fecha_es} (cerrado hace {-days} días)"
    elif days == 0:
        base = f"Cierre: {fecha_es} (HOY)"
    elif days == 1:
        base = f"Cierre: {fecha_es} (mañana)"
    else:
        base = f"Cierre: {fecha_es} (en {days} días)"
    return base + " — fecha estimada" if estimated else base


def _format_eur(amount: float) -> str:
    """Formatea importes con separador decimal de coma. 30.0 → '30€', 30.5 → '30,50€'."""
    if abs(amount - round(amount)) < 0.005:
        return f"{int(round(amount))}€"
    return f"{amount:.2f}€".replace(".", ",")


def _truncate(text: str, limit: int) -> str:
    """Recorta `text` a `limit` chars con elipsis, para no inflar el mensaje.
    Se aplica ANTES de escapar: cortar por medio de un `&amp;` hace que
    Telegram rechace el mensaje entero."""
    if len(text) <= limit:
        return text
    return text[: limit - 1].rstrip() + "…"


def _escape(text: str) -> str:
    """Escapa caracteres especiales para parse_mode HTML de Telegram.

    Telegram HTML reconoce solo `< > &` como caracteres reservados; el
    resto (incluido `_` que rompía Markdown v1 cuando aparecía en URLs
    de PDFs anexos) pasa intacto y no dispara `can't parse entities`.
    """
    return (
        text.replace("&", "&amp;")
            .replace("<", "&lt;")
            .replace(">", "&gt;")
    )


def _cabe(text: str) -> bool:
    """¿Va en un solo mensaje? Telegram solo cuenta lo que se ve, y aquí se contaba todo:
    con «¿Por qué me llega?» habrían salido más mensajes. Con citas no se cuentan los
    enlaces, que eran casi la mitad; las negritas sí, de margen: un emoji son dos letras."""
    letras = re.sub(r"</?(?:a|blockquote)\b[^>]*>", "", text) if "<blockquote" in text else text
    return len(letras) <= MAX_MESSAGE_LEN and len(re.findall(r"<[abi]", text)) <= MAX_FORMATOS


def _split(text: str) -> list[str]:
    """Divide el mensaje en trozos que no superen el límite de Telegram.

    Corta entre avisos (líneas en blanco) y, si un aviso no cabe solo, entre
    líneas: cada `<b>…</b>` o `<i>…</i>` va en una línea y una cita no se parte,
    así que ningún trozo queda con una etiqueta abierta. Cortar por posición
    fija la partía y Telegram rechazaba el trozo entero (docencia, 19/10/2026).
    Solo una línea que no quepa sola se corta a pelo, como antes.
    """
    if _cabe(text):
        return [text]
    chunks: list[str] = []
    current = ""
    blocks = text.split("\n\n")
    # El enlace del panel va con el último aviso: solo, sería un mensaje vacío.
    blocks[-2:] = ["\n\n".join(blocks[-2:])]
    for block in blocks:
        pieces = [block]
        if not _cabe(block):  # por líneas, menos las de dentro de una cita
            pieces = re.split(r"\n(?!(?:(?!<blockquote).)*</blockquote>)", block, flags=re.S)
        for piece in pieces:
            sep = "\n\n" if piece is block else "\n"
            if current and _cabe(current + sep + piece):
                current += sep + piece
                continue
            if current:
                chunks.append(current)
            while not _cabe(piece):
                chunks.append(piece[:MAX_MESSAGE_LEN])
                piece = piece[MAX_MESSAGE_LEN:]
            current = piece
    if current:
        chunks.append(current)
    return chunks


def _chat_ids() -> list[str]:
    """Lista de chat IDs destinatarios. Acepta TELEGRAM_CHAT_ID con un solo
    ID o varios separados por comas (p. ej. "123,456,-1001234")."""
    return [c.strip() for c in TELEGRAM_CHAT_ID.split(",") if c.strip()]


def _destination(chat_id: str) -> str:
    """Huella de un chat_id para guardarla en la BD de estado (rama `state`,
    pública) sin publicar el id. Lleva el token como clave para que no se
    pueda deshacer probando números; si se cambia el token, los pendientes
    antiguos no casan con nadie y se descartan."""
    return hmac.new(
        TELEGRAM_BOT_TOKEN.encode(), chat_id.encode(), "sha256",
    ).hexdigest()[:16]


def _send_chunk(
    text: str, chat_ids: Optional[list[str]] = None, silencio: bool = False,
) -> list[str]:
    """Envía un trozo a cada destinatario. Devuelve los chat_id a los que no
    llegó porque Telegram no respondió ni tras reintentar; quien falle no
    impide el envío al resto."""
    url = TELEGRAM_API.format(token=TELEGRAM_BOT_TOKEN)
    chat_ids = _chat_ids() if chat_ids is None else chat_ids
    n_ok = 0
    failed: list[str] = []
    for chat_id in chat_ids:
        result = _post(url, chat_id, text, silencio)
        if result == "ok":
            n_ok += 1
        elif result == "no_response":
            failed.append(chat_id)
    # Sin esta línea, el log de Actions solo enseñaba los envíos fallidos.
    logger.info(
        "Telegram: mensaje enviado a %d/%d destinatarios", n_ok, len(chat_ids)
    )
    return failed


def _plain(text: str) -> str:
    """El mensaje sin formato: fuera etiquetas y entidades, con los enlaces a la
    vista."""
    text = re.sub(r'<a href="([^"]*)">(.*?)</a>', r"\2: \1", text)
    return html.unescape(re.sub(r"</?(?:[bi]|blockquote(?: expandable)?)>", "", text))


def _post(url: str, chat_id: str, text: str, silencio: bool = False) -> str:
    """Envía con formato y, si Telegram rechaza el formato (400), sin él: antes
    el aviso se perdía entero por una etiqueta mal cerrada."""
    result = _post_once(url, chat_id, text, "HTML", silencio)
    if result == "bad_format":
        plain = _plain(text)
        if plain != text:
            logger.warning("Telegram rechazó el formato — se envía en texto plano")
            for trozo in _split(plain):  # con las direcciones a la vista, puede no caber
                result = _post_once(url, chat_id, trozo, None, silencio)
                if result != "ok":
                    break
    return "rejected" if result == "bad_format" else result


def _post_once(
    url: str, chat_id: str, text: str, parse_mode: Optional[str], silencio: bool = False,
) -> str:
    """Un envío con reintentos. Devuelve "ok", "bad_format" (400: puede ser el
    formato), "rejected" (otro 4xx: repetirlo daría lo mismo) o "no_response" (red, timeout, 429
    o 5xx en todos los intentos).

    Si Telegram llegó a entregar pero la respuesta se perdió, el reintento
    duplica el mensaje: se prefiere un duplicado a un aviso perdido."""
    payload = {
        "chat_id": chat_id,
        "text": text,
        "disable_web_page_preview": True,
    }
    if parse_mode:
        payload["parse_mode"] = parse_mode
    if silencio:
        payload["disable_notification"] = True
    for wait in _RETRY_WAITS + (None,):
        try:
            resp = requests.post(
                url,
                json=payload,
                headers={"User-Agent": USER_AGENT},
                timeout=15,
            )
        except requests.RequestException as exc:
            reason = type(exc).__name__
        else:
            if resp.ok:
                return "ok"
            if resp.status_code != 429 and resp.status_code < 500:
                logger.error(
                    "Telegram error destino=%s status=%s body=%s",
                    # Huella y no el chat_id: el log de Actions es público.
                    _destination(chat_id), resp.status_code, resp.text[:200],
                )
                return "bad_format" if resp.status_code == 400 else "rejected"
            reason = f"status={resp.status_code}"
        if wait is None:
            break
        logger.warning("Telegram no responde (%s) — reintento en %d s", reason, wait)
        time.sleep(wait)
    logger.error("Telegram no respondió tras %d intentos (%s)", len(_RETRY_WAITS) + 1, reason)
    return "no_response"
