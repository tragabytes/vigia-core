"""
Un aviso guardado en la BD tiene que llegar aunque algo falle por el camino.

Fallos que impiden (revisión del 22/12/2026, spec 004):
- La BD se sube a la rama `state` aunque el run se caiga (`if: always()`), y
  los items se daban por vistos al guardarlos, antes de enviarlos: un fallo
  entre medias (enricher, dashboard, un dato raro en el mensaje) los perdía sin
  dejar rastro. Lo mismo con los recordatorios de cierre de plazo.
- Telegram rechaza el mensaje ENTERO por una etiqueta o entidad mal cortada, y
  el aviso se perdía con el run en verde.
"""
from __future__ import annotations

import logging
import sqlite3
from datetime import date, timedelta
from unittest.mock import MagicMock

import pytest

from vigia.storage import DeadlineReminder, Item, Storage
from tests.test_telegram_caido import (  # noqa: F401  (fixture)
    CHAT, _respuesta, _run_pipeline, telegram,
)


def _textos(post) -> list:
    return [c.kwargs["json"]["text"] for c in post.call_args_list]


def _item(**kw) -> Item:
    base = dict(source="boe", url="https://www.boe.es/x", titulo="Título",
                fecha=date.today(), categoria="oposicion")
    base.update(kw)
    return Item(**base)


# --- run que se cae entre guardar y enviar ---------------------------------

@pytest.mark.parametrize("paso", ["enricher.enrich", "send"])
def test_si_el_run_se_cae_antes_de_enviar_el_aviso_sale_en_el_siguiente(
    telegram, monkeypatch, tmp_path, paso,  # noqa: F811
):
    from vigia import main as main_module

    def _peta(*a, **k):
        raise RuntimeError("fallo inesperado")

    with monkeypatch.context() as m:
        m.setattr(f"vigia.main.{paso}", _peta)
        with pytest.raises(RuntimeError):
            _run_pipeline(m, tmp_path, MagicMock(return_value=_respuesta()))
    assert main_module.send is not _peta

    post = MagicMock(return_value=_respuesta())
    _run_pipeline(monkeypatch, tmp_path, post)
    assert sum("convocatoria enfermería" in t for t in _textos(post)) == 1

    post = MagicMock(return_value=_respuesta())
    _run_pipeline(monkeypatch, tmp_path, post)
    assert post.call_count == 0  # ya avisado: no se repite


def test_lo_ya_descartado_por_la_ia_no_se_rescata_como_aviso(
    telegram, monkeypatch, tmp_path,  # noqa: F811
):
    s = Storage(tmp_path / "seen.db")
    item = _item(titulo="Falso positivo")
    s.filter_new([item])
    item.is_relevant = False
    item.enriched_version = 6
    s.update_enrichment(item)
    s.close()

    post = MagicMock(return_value=_respuesta())
    _run_pipeline(monkeypatch, tmp_path, post)
    assert not any("Falso positivo" in t for t in _textos(post))


def test_get_unnotified_devuelve_el_item_completo(tmp_path):
    s = Storage(tmp_path / "seen.db")
    item = _item()
    s.filter_new([item])
    item.is_relevant = True
    item.plazas = 3
    item.requisitos_clave = ["EIR", "2 años"]
    item.deadline_inscripcion = "2027-01-21"
    item.deadline_estimated = True
    item.enriched_version = 6
    s.update_enrichment(item)

    (r,) = s.get_unnotified()
    assert (r.id_hash, r.titulo, r.fecha) == (item.id_hash, "Título", date.today())
    assert (r.is_relevant, r.plazas, r.deadline_estimated) == (True, 3, True)
    assert r.requisitos_clave == ["EIR", "2 años"]
    assert s.get_unnotified(exclude=[item.id_hash]) == []
    s.clear_unnotified()
    assert s.get_unnotified() == []


def test_una_bd_antigua_no_rescata_lo_que_ya_tenia(tmp_path):
    """La primera vez que corre esta versión, el histórico no se re-avisa."""
    path = tmp_path / "seen.db"
    s = Storage(path)
    s.save(_item())
    s.close()
    conn = sqlite3.connect(str(path))
    conn.execute("DROP TABLE unnotified")
    conn.commit()
    conn.close()
    assert Storage(path).get_unnotified() == []


def test_recordatorio_que_no_llego_a_salir_se_reintenta(
    telegram, monkeypatch, tmp_path,  # noqa: F811
):
    s = Storage(tmp_path / "seen.db")
    item = _item(titulo="Oposición que cierra pronto")
    s.save(item)
    item.is_relevant = True
    item.deadline_inscripcion = (date.today() + timedelta(days=2)).isoformat()
    item.enriched_version = 6
    s.update_enrichment(item)
    s.close()

    def _peta(*a, **k):
        raise RuntimeError("fallo inesperado")

    with monkeypatch.context() as m:
        m.setattr("vigia.main.send", _peta)
        with pytest.raises(RuntimeError):
            _run_pipeline(m, tmp_path, MagicMock(return_value=_respuesta()))

    post = MagicMock(return_value=_respuesta())
    _run_pipeline(monkeypatch, tmp_path, post)
    assert any("Oposición que cierra pronto" in t for t in _textos(post))

    post = MagicMock(return_value=_respuesta())
    _run_pipeline(monkeypatch, tmp_path, post)
    assert post.call_count == 0


# --- mensaje que Telegram no puede leer -------------------------------------

def test_formato_rechazado_sale_en_texto_plano(telegram, monkeypatch):  # noqa: F811
    post = MagicMock(side_effect=[_respuesta(False, 400), _respuesta()])
    monkeypatch.setattr(telegram.requests, "post", post)

    assert telegram._send_chunk("<b>Plaza</b> en I+D &amp; más <i>sin cerrar") == []
    segundo = post.call_args_list[1].kwargs["json"]
    assert "parse_mode" not in segundo
    assert segundo["text"] == "Plaza en I+D & más sin cerrar"


def test_destinatario_que_bloqueo_el_bot_no_se_reintenta(telegram, monkeypatch, caplog):  # noqa: F811
    post = MagicMock(return_value=_respuesta(False, 403))
    monkeypatch.setattr(telegram.requests, "post", post)
    with caplog.at_level(logging.ERROR):
        assert telegram._send_chunk("<b>hola</b>") == []
    assert post.call_count == 1
    assert CHAT not in caplog.text  # el log de Actions es público


def test_recortar_requisitos_no_parte_una_entidad(telegram):  # noqa: F811
    for relleno in range(210, 221):
        item = _item(requisitos_clave=["a" * relleno + "&&&&"])
        linea = next(x for x in telegram._format_item(item, date.today())
                     if x.startswith("📋"))
        assert "&" not in linea.replace("&amp;", "")


def test_un_item_que_no_se_puede_pintar_no_tumba_el_mensaje(telegram):  # noqa: F811
    roto = _item(titulo="Roto", url="https://www.boe.es/roto", plazas=2,
                 tasas_eur="no es un número")
    mensaje = telegram._build_message([roto, _item(titulo="Bueno")], [], date.today())
    assert "Roto" in mensaje and "https://www.boe.es/roto" in mensaje
    assert "Bueno" in mensaje


def test_un_recordatorio_que_no_se_puede_pintar_no_tumba_el_mensaje(telegram):  # noqa: F811
    roto = DeadlineReminder(id_hash="x", titulo="Roto", url="https://www.boe.es/roto",
                            deadline_inscripcion="2027-01-01", organismo=7)
    assert "Roto" in telegram._build_message([], [], date.today(), [roto])
