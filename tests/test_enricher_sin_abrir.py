"""
Un «no» de la IA dado sin haber podido abrir la página no es definitivo.

Fallo que impide: Policía Nacional (BOE-A-2026-795, que sí traía plazas de
Enfermería del Trabajo) y Elche quedaron descartadas para siempre porque el BOE
no respondió justo cuando la IA quiso leerlas; el motivo guardado decía «no se
ha podido confirmar el contenido por timeout».
"""
from __future__ import annotations

import json
from datetime import date, datetime, timedelta
from types import SimpleNamespace
from unittest.mock import MagicMock, patch

import pytest
import requests

from vigia import enricher
from vigia.storage import Item, Storage

NO = json.dumps({"is_relevant": False, "relevance_reason": "sin evidencia"})
SI = json.dumps({"is_relevant": True, "summary": "plaza"})


def _final(texto):
    return SimpleNamespace(
        stop_reason="end_turn", usage=None,
        content=[SimpleNamespace(type="text", text=texto)],
    )


def _abre(url="https://www.boe.es/x"):
    return SimpleNamespace(
        stop_reason="tool_use", usage=None,
        content=[SimpleNamespace(type="tool_use", name="fetch_url", id="1",
                                 input={"url": url})],
    )


def _pagina(status=200):
    return MagicMock(
        status_code=status, url="https://www.boe.es/x",
        headers={"content-type": "text/html"},
        iter_content=lambda chunk_size: [b"<html><body>" + b"texto " * 200 + b"</body></html>"],
    )


@pytest.fixture
def pregunta(monkeypatch):
    """Pregunta por un item con respuestas de la IA y de la web fijadas."""
    monkeypatch.setenv("ANTHROPIC_API_KEY", "k")
    monkeypatch.setattr(enricher, "TESTIGO", None)
    monkeypatch.setattr("time.sleep", lambda s: None)

    def _run(item, respuestas, web):
        cliente = MagicMock()
        cliente.messages.create.side_effect = respuestas
        with patch("anthropic.Anthropic", return_value=cliente), \
                patch.object(enricher.requests, "get", side_effect=web) as get:
            enricher.enrich([item])
        return get
    return _run


def _item(visto=None, texto=""):
    i = Item(source="boe", url="https://www.boe.es/x", titulo="Una plaza",
             fecha=date.today(), categoria="oposicion", extra={"raw_text": texto})
    if visto:
        i.first_seen_at = visto
    return i


CAIDA = requests.exceptions.ConnectTimeout("timeout")


def test_no_a_ciegas_queda_en_espera(pregunta):
    item = _item()
    pregunta(item, [_abre(), _final(NO)], CAIDA_SIEMPRE)
    assert item.enriched_version is None and item.is_relevant is None
    assert item.extra["en_espera_hasta"] > date.today().isoformat()


def CAIDA_SIEMPRE(*a, **k):
    raise CAIDA


def test_un_corte_suelto_se_reintenta_y_la_respuesta_vale(pregunta):
    item = _item()
    pregunta(item, [_abre(), _final(NO)], [CAIDA, _pagina(), _pagina()])
    assert item.is_relevant is False
    assert "en_espera_hasta" not in item.extra


@pytest.mark.parametrize("item,respuesta,web", [
    # 404: mañana daría lo mismo.
    (_item(), NO, lambda *a, **k: _pagina(404)),
    # Un «sí» se avisa siempre, haya abierto la página o no.
    (_item(), SI, CAIDA_SIEMPRE),
    # Tenía el texto del boletín: el «no» está fundado.
    (_item(texto="cuerpo " * 200), NO, CAIDA_SIEMPRE),
    # Ya se ha preguntado varios días: se acepta lo que haya.
    (_item(visto=datetime.utcnow() - timedelta(days=enricher.DIAS_EN_ESPERA)),
     NO, CAIDA_SIEMPRE),
])
def test_respuestas_que_si_son_definitivas(pregunta, item, respuesta, web):
    pregunta(item, [_abre(), _final(respuesta)], web)
    assert item.enriched_version is not None
    assert "en_espera_hasta" not in item.extra


def test_en_espera_sale_cuando_la_ia_contesta_o_vence(tmp_path):
    s = Storage(tmp_path / "seen.db")
    hoy = date.today()
    item = _item()
    s.filter_new([item])
    s.hold_unnotified(item.id_hash, (hoy + timedelta(days=5)).isoformat())
    s.clear_unnotified()
    assert s.get_unnotified() == []
    assert [i.id_hash for i in s.get_unnotified(today=hoy + timedelta(days=5))] == [item.id_hash]

    item.is_relevant = True
    item.enriched_version = 6
    s.update_enrichment(item)
    assert [i.is_relevant for i in s.get_unnotified()] == [True]
    s.clear_unnotified()
    assert s.get_unnotified(today=hoy + timedelta(days=9)) == []


def test_el_reintento_diario_no_insiste_para_siempre(tmp_path, monkeypatch):
    s = Storage(tmp_path / "seen.db")
    s.save(_item(visto=datetime.utcnow() - timedelta(days=enricher.DIAS_DE_REINTENTO + 2)))
    monkeypatch.setenv("ANTHROPIC_API_KEY", "k")
    with patch.object(enricher, "enrich") as enrich, \
            patch.object(enricher, "_fetch_body_full", return_value="cuerpo"):
        assert enricher.enrich_pending(s, solo_sin_resumir=True) == 0
        assert not enrich.called
        # El mantenimiento manual sí los coge.
        enrich.side_effect = lambda items: items
        enricher.enrich_pending(s)
        assert enrich.called


def test_run_completo_no_avisa_lo_que_esta_en_espera_y_luego_si(tmp_path, monkeypatch):
    from tests.test_telegram_caido import _respuesta, _run_pipeline
    from vigia import notifier

    monkeypatch.setattr(notifier, "TELEGRAM_BOT_TOKEN", "t")
    monkeypatch.setattr(notifier, "TELEGRAM_CHAT_ID", "1")

    def _espera(items):
        for i in items:
            i.extra["en_espera_hasta"] = (date.today() + timedelta(days=5)).isoformat()
        return items

    post = MagicMock(return_value=_respuesta())
    with monkeypatch.context() as m:
        m.setattr("vigia.main.enricher.enrich", _espera)
        _run_pipeline(m, tmp_path, post)
    assert post.call_count == 0

    # Al día siguiente la IA lo lee y dice que sí.
    s = Storage(tmp_path / "seen.db")
    (item,) = [Item(source=r[0], url=r[1], titulo=r[2], fecha=date.today(), categoria="x",
                    id_hash=r[3]) for r in s._conn.execute(
        "SELECT source, url, titulo, id_hash FROM items")]
    item.is_relevant, item.enriched_version, item.summary = True, 6, "Resumen nuevo"
    s.update_enrichment(item)
    s.close()
    _run_pipeline(monkeypatch, tmp_path, post)
    assert post.call_count == 1
    assert "Resumen nuevo" in post.call_args.kwargs["json"]["text"]
