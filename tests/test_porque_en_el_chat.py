"""«¿Por qué me llega?», dentro de cada aviso de Telegram (spec 006, fase 4).

Las tres frases del panel, en una cita que Telegram enseña plegada: tres líneas a la vista y
el resto al tocarla. Lo que impide casi todo esto falla en silencio: una cita partida entre
dos mensajes, o un mensaje que Telegram no admite, no dan error aquí: dejan a alguien sin
sus avisos.
"""
from __future__ import annotations

import html
import re
from datetime import date, timedelta
from html.parser import HTMLParser
from unittest.mock import MagicMock

import pytest

from vigia import mensaje_claro, motivos, notifier, porque
from vigia.storage import Storage
from tests.test_porque import (  # noqa: F401  (fixtures)
    AVISOS, HOY, _comprobado, _item, _la_de_las_rozas, _primeras, panel, reales, vuelta,
)
from tests.test_telegram_caido import CHAT, _respuesta, _timeout, telegram  # noqa: F401

PREGUNTA, PRUEBA = "¿Por qué me llega?", "Enséñamelo en el anuncio"


def _abierta(titulo="Plaza de Enfermero/a del Trabajo", url="https://x.es/1", dia="2026-12-23", **kw):
    return _item(titulo, url, dia, **{"fase": "convocatoria", "enriched_version": 6,
                                      "deadline_inscripcion": "2027-01-10", **kw})


def _avisos(items, hoy=HOY):
    return mensaje_claro.bloques(items, hoy, con_porque=True)


def _se_lee(texto):
    """Lo que ve quien lo recibe: sin etiquetas."""
    return html.unescape(re.sub(r"<[^>]+>", "", texto))


def _cita(aviso):
    """Las líneas de la cita de un aviso, como se leen."""
    (dentro,) = re.findall(r"<blockquote expandable>(.*?)</blockquote>", "\n".join(aviso), re.S)
    return _se_lee(dentro).split("\n")


# --- lo que se lee ------------------------------------------------------------

def test_las_tres_frases_van_dentro_del_aviso(panel):
    abierta = _abierta()
    (p,) = panel([abierta])
    (aviso,) = _avisos([abierta], HOY)
    # Plegada se ven tres líneas: la pregunta y, sin tocar nada, el motivo (R-004).
    assert _cita(aviso) == [PREGUNTA, "Porque dice «Enfermero/a del Trabajo».",
                            "Hoy ha salido en el BOE.", "Ahora lee las bases antes de apuntarte.",
                            PRUEBA]
    assert aviso[-1].startswith("<blockquote")  # al final: lo primero es si puede apuntarse
    assert f'#p/{p["id"]}/porque">{PRUEBA}</a>' in aviso[-1]


@pytest.mark.parametrize("dia,ids,linea", AVISOS, ids=[f"{d} {i[:10]}" for d, i, _ in AVISOS])
def test_el_chat_responde_lo_mismo_que_el_panel(reales, panel, dia, ids, linea):
    """R-007, con los 19 avisos de verdad y lo que se sabía cada día."""
    items, nombres = reales
    del_dia = [_comprobado(i) for i in items if i.id_hash[:10] in ids.split()]
    cuando, hoy = max(i.first_seen_at for i in del_dia), date.fromisoformat(dia)
    ps = panel([i for i in items if i.first_seen_at <= cuando], nombres)
    p = next(p for p in ps if del_dia[0].id_hash[:10] in p["ids"])
    texto = [l for b in _avisos(del_dia, hoy) for l in b]
    if len(texto) == 1:  # la línea del final: la respuesta, en el panel
        assert f'#p/{p["id"]}/porque">{PREGUNTA}</a>' in texto[0]
        return
    pregunta, por_que, que_dia, ahora, *_ = _cita(texto)
    assert (pregunta, por_que) == (PREGUNTA, p["porque"]["p"])
    assert ahora == porque.tramo(p["dice"], hoy)["n"]
    f, (mismo_dia, despues) = p["porque"]["h"]["f"], p["porque"]["h"]["t"]
    # Y habla de este aviso, no del anterior: el 22/12/2026 el del Canal contaba el listado
    # de notas de ese día, y la respuesta era «El 26 de abril la vi por primera vez».
    assert que_dia == (f"Hoy {mismo_dia}" if f == dia else f"El {porque.dia_y_mes(f)} {despues}")
    assert f == dia or despues == "salió en el BOCM."


def test_lo_que_no_ha_salido_hoy_lleva_su_dia():
    """El BOCM del 22/12/2026 se leyó dos días después. «Ayer» no: el mensaje se lee otro día."""
    h = {"f": "2026-12-22", "t": ["ha salido en el BOCM.", "salió en el BOCM."]}
    assert motivos.que_dia(h, date(2026, 12, 22)) == "Hoy ha salido en el BOCM."
    assert motivos.que_dia(h, date(2026, 12, 23)) == "El 22 de diciembre salió en el BOCM."
    assert motivos.que_dia(h, date(2027, 12, 1)) == "El 22 de diciembre de 2026 salió en el BOCM."


@pytest.mark.parametrize("cosmetico,dicho", [
    (None, "Hoy ha cambiado su web."),  # avisado sin saber qué: aquel día no contestó la IA
    (False, "El 1 de noviembre la vi por primera vez.")])  # la IA dijo que no era nada: no se avisó
def test_un_cambio_sin_explicar_tambien_es_lo_de_hoy(panel, cosmetico, dicho):
    antes = _abierta(dia="2026-11-01", source="codem")
    cambio = _abierta("Plaza de Enfermero/a del Trabajo [snapshot 798aa39c13]", "https://x.es/1#2",
                      source="codem", change_substantive=cosmetico)
    panel([antes, cambio])
    (aviso,) = _avisos([cambio], HOY)
    assert _cita(aviso)[2] == dicho


def test_solo_se_ofrece_ensenarlo_si_hay_que_ensenar(panel, monkeypatch):
    """De las 302 convocatorias de docencia, 97 no tienen nada marcado: vienen de un portal
    de un solo tema, o de TES, que no se deja leer."""
    suelta = _abierta("Una plaza cualquiera")
    (p,) = panel([suelta])
    assert not any("m" in c for c in p["porque"]["c"])
    (aviso,) = _avisos([suelta], HOY)
    assert len(_cita(aviso)) == 4 and PRUEBA not in "\n".join(aviso)


def test_lo_ya_cerrado_responde_en_el_panel(panel):
    """Las Rozas, el aviso por el que se hizo todo esto: es una línea y ahí no cabe una cita."""
    cerrada = _la_de_las_rozas()
    (p,) = panel([cerrada])
    ((linea,),) = _avisos([cerrada], HOY)
    assert _se_lee(linea).endswith(f" · {PREGUNTA}") and "<blockquote" not in linea
    assert f'#p/{p["id"]}/porque">{PREGUNTA}</a>' in linea


def test_un_recordatorio_tambien_lo_responde(vuelta, tmp_path):
    hoy, s = date.today(), Storage(tmp_path / "seen.db")
    abierta = _abierta(dia=(hoy - timedelta(days=9)).isoformat(), is_relevant=True,
                       deadline_inscripcion=(hoy + timedelta(days=3)).isoformat())
    s.save(abierta)
    s.update_enrichment(abierta)
    s.close()
    _, (rem,) = vuelta()
    cita = _cita(notifier._format_reminder(rem))
    assert cita[1] == "Porque dice «Enfermero/a del Trabajo»."
    assert cita[2].startswith("El ") and cita[2].endswith(" salió en el BOE.")


def test_lo_que_viene_de_fuera_no_rompe_el_formato(panel):
    """Telegram rechaza el mensaje entero por un «<» suelto."""
    rara = _abierta("Plaza de Enfermería <i>I+D & más del Trabajo")
    (p,) = panel([rara])
    p["porque"]["p"] = "Porque dice «I+D & <Enfermería>»."
    mensaje_claro.PROCESOS[p["id"]] = p
    (aviso,) = _avisos([rara], HOY)
    assert "«I+D &amp; &lt;Enfermería&gt;»" in aviso[-1]
    _bien_escrito("\n".join(aviso))


# --- si algo falla ------------------------------------------------------------

@pytest.mark.parametrize("roto", ["sin porqué", "a medias", "revienta"])
def test_si_falla_la_respuesta_el_aviso_llega_como_antes(panel, monkeypatch, roto):
    """R-008: el mismo aviso sin la cita, no el formato de hace un mes."""
    items = [_abierta(), _la_de_las_rozas()]
    panel(items)
    con = [l for b in _avisos(items, HOY) for l in b]
    for p in mensaje_claro.PROCESOS.values():
        if roto == "sin porqué":
            p.pop("porque", None)
        elif roto == "a medias":
            p["porque"] = {"p": None}
    if roto == "revienta":
        monkeypatch.setattr(motivos, "que_dia", MagicMock(side_effect=RuntimeError("dato raro")))
    sin = [l for b in _avisos(items, HOY) for l in b]
    assert sin[:-1] == [l for l in con[:-1] if "<blockquote" not in l]
    assert sin[0].startswith("🟢 <b>Puedes apuntarte") and sin[-1].startswith("⚪️ <b>Ya no puedes")


# --- que Telegram lo admita ---------------------------------------------------

class _Etiquetas(HTMLParser):
    """Las de Telegram, cerradas en su orden."""

    def __init__(self):
        super().__init__()
        self.abiertas = []

    def handle_starttag(self, tag, attrs):
        assert tag in ("a", "b", "i", "blockquote"), tag
        self.abiertas.append(tag)

    def handle_endtag(self, tag):
        assert self.abiertas and self.abiertas.pop() == tag, tag


def _bien_escrito(texto):
    lector = _Etiquetas()
    lector.feed(texto)
    lector.close()
    assert not lector.abiertas, texto[-80:]


def _formatos(texto):
    """Los que gasta de los 100 de Telegram: las etiquetas y los enlaces que pone él solo en
    cada dirección suelta (6, en el mensaje de prueba del 24/12/2026)."""
    return len(re.findall(r"<[a-z]", texto)) + len(
        re.findall(r"\w\.\w+(?=[/, ]|$)", _se_lee(texto), re.M))


def _un_dia_cargado(cuantas=32):
    """Como el 23/12/2026 en docencia, con las direcciones largas de verdad."""
    larga = "https://sede.unauniversidadcualquiera.example.org/empleo/convocatorias/detalle.aspx?id="
    return [_abierta(f"Plaza {n} de Enfermero/a del Trabajo", f"{larga}{n}", source="codem",
                     organismo="Academia <Madrid> & Asociados", url_bases=f"{larga}{n}&doc=bases",
                     url_inscripcion=f"{larga}{n}&doc=inscripcion", process_type="oposicion",
                     next_action=f"Enviar la solicitud {n} por jobs.example.org/{n}, con copia a "
                                 f"centro{n}.example.org, antes del 10/01/2027.")
            for n in range(cuantas)]


def test_un_dia_cargado_no_trae_mas_mensajes_ni_rompe_ninguno(panel):
    """La respuesta alargaba los mensajes de docencia: de 43 a 56 en un mes (R7). El bot
    contaba también la dirección de cada enlace, que Telegram no cuenta."""
    items = _un_dia_cargado()
    panel(items)
    mensaje = notifier._build_message(items, [], HOY)
    trozos = notifier._split(mensaje)
    assert len(trozos) <= 6  # los que salían sin la cita
    for t in trozos:
        _bien_escrito(t)
        # Telegram: 4.096 letras a la vista, y los emojis cuentan doble.
        assert len(_se_lee(t).encode("utf-16-le")) // 2 <= 4096 and _formatos(t) <= 100
    juntos = "\n".join(trozos)
    assert all(f"Enviar la solicitud {n} por" in juntos for n in range(32))
    assert juntos.count("<blockquote expandable>") == 32


def test_muchos_formatos_tambien_parten_el_mensaje(panel):
    """Pasado de cien, Telegram deja de pintar los enlaces. Con avisos cortos se acaban
    antes los formatos que las letras."""
    cortas = [_abierta(f"Enfermero/a del Trabajo {n}", f"https://x.es/{n}", source="codem",
                       url_bases=f"https://x.es/{n}/bases", url_inscripcion=f"https://x.es/{n}/pide",
                       next_action="Pídela en a.example.org/x o en b.example.org.")
              for n in range(60)]
    panel(cortas)
    trozos = notifier._split(notifier._build_message(cortas, [], HOY))
    assert "\n".join(trozos).count("🎯 Pídela en a.example.org/x") == 60
    assert max(map(_formatos, trozos)) <= 100


def test_un_aviso_que_no_cabe_se_parte_sin_partir_la_cita(panel):
    enorme = _abierta(organismo="Organismo " * 430)
    panel([enorme])
    trozos = notifier._split(notifier._build_message([enorme], [], HOY))
    assert len(trozos) > 1
    for t in trozos:
        _bien_escrito(t)
    assert sum(t.count("<blockquote") for t in trozos) == 1


def test_en_texto_plano_la_cita_no_deja_etiquetas(panel):
    """R16: el plan B, cuando Telegram rechaza el formato."""
    abierta = _abierta()
    (p,) = panel([abierta])
    plano = notifier._plain(notifier._build_message([abierta], [], HOY))
    assert "<" not in plano and f"{PREGUNTA}\nPorque dice «" in plano
    assert re.search(rf"{PRUEBA}: https://\S+#p/{p['id']}/porque\n", plano)


def test_en_texto_plano_tambien_cabe(telegram, panel, monkeypatch):  # noqa: F811
    """Con las direcciones a la vista ya no cabe en uno: Telegram rechazaría también el plan B."""
    items = _un_dia_cargado(7)
    panel(items)
    (trozo,) = telegram._split(telegram._build_message(items, [], HOY))
    assert len(telegram._plain(trozo)) > 4096
    post = MagicMock(side_effect=[_respuesta(False, 400)] + [_respuesta()] * 9)
    monkeypatch.setattr(telegram.requests, "post", post)
    assert telegram._send_chunk(trozo, silencio=True) == []
    planos = [c.kwargs["json"] for c in post.call_args_list[1:]]
    assert len(planos) > 1 and all(len(j["text"]) <= 4096 for j in planos)
    assert all("parse_mode" not in j and j["disable_notification"] for j in planos)
    assert all(f"Enviar la solicitud {n} por" in "\n".join(j["text"] for j in planos) for n in range(7))

    # Si Telegram deja de contestar a medias, se guarda para mañana: mejor repetido que perdido.
    monkeypatch.setattr(telegram.requests, "post", MagicMock(
        side_effect=[_respuesta(False, 400), _respuesta()] + [_respuesta(False, 503)] * 9))
    assert telegram._send_chunk(trozo) == [CHAT]


# --- lo que llega con retraso ----------------------------------------------------

@pytest.mark.parametrize("fuente,titulo,seguia", [
    ("boe", "Una plaza", False), ("bocm", "Una plaza", True), ("codem", "Una plaza", False),
    ("codem", "Una plaza [snapshot a6e46f08cf]", True), ("codem", "Una plaza", True)])
def test_en_un_reenvio_ya_no_es_hoy(telegram, monkeypatch, fuente, titulo, seguia):  # noqa: F811
    """R15: el mensaje que Telegram no aceptó sale al día siguiente, o al otro."""
    antes, despues = motivos._que_dia(_item(titulo, source=fuente), HOY, seguia)["t"]
    guardado = f"<blockquote expandable><b>{PREGUNTA}</b>\nPorque sí.\nHoy {antes}\nAhora nada.</blockquote>"
    post = MagicMock(return_value=_respuesta())
    monkeypatch.setattr(telegram.requests, "post", post)
    assert telegram.resend_pending([(telegram._destination(CHAT), guardado, "2026-12-22")]) == []
    texto = post.call_args.kwargs["json"]["text"]
    assert f"\nEse día {despues}\n" in texto and "Hoy" not in texto


def test_un_titulo_que_empieza_por_hoy_no_se_toca():
    assert motivos.ese_dia("Hoy es tu día: profesor/a") == "Hoy es tu día: profesor/a"
