"""
Corregir el prompt tiene que rescatar la convocatoria que lo motivó.

Fallo que impide: la IA descartó el 21/12/2026 la oposición EGOA Sanidad y
Consumo (31 plazas de Enfermería, cierra el 21/1/2027). Con el prompt arreglado
seguiría sin avisarse nunca, porque ya está en la base como vista y descartada.
"""
from __future__ import annotations

from dataclasses import replace
from datetime import date, timedelta
from unittest.mock import MagicMock

import pytest

from tests.test_telegram_caido import (  # noqa: F401  (fixture)
    _OkSource, _respuesta, _SinDetalles, telegram,
)
from vigia import enricher, main as main_module, notifier, profile, storage
from vigia.storage import Item, Storage

URL = "https://www.boe.es/diario_boe/txt.php?id=BOE-A-2026-26700"
AYER = (date.today() - timedelta(days=1)).isoformat()


def _descartada(tmp_path):
    s = Storage(tmp_path / "seen.db")
    item = Item(source="boe", url=URL, titulo="Escala de Gestión, Sanidad y Consumo",
                fecha=date.today(), categoria="oposicion")
    s.filter_new([item])
    s.clear_unnotified()
    item.is_relevant, item.enriched_version, item.enriched_at = False, 6, AYER + "T08:00:00"
    s.update_enrichment(item)
    s.clear_unnotified()
    s.close()


def _daily(monkeypatch, tmp_path, dice):
    """Un daily con la IA contestando `dice`; devuelve (mensajes, preguntadas)."""
    preguntadas = []

    def _enrich(items):
        for it in items:
            preguntadas.append(it.url)
            it.is_relevant, it.enriched_version = dice, 6
            it.enriched_at = date.today().isoformat() + "T08:00:00"
        return items

    post = MagicMock(return_value=_respuesta())
    monkeypatch.setattr(enricher, "enrich", _enrich)
    monkeypatch.setattr(enricher, "_fetch_body_full", lambda url: "cuerpo")
    monkeypatch.setattr(main_module, "SOURCE_REGISTRY", {"ok_source": _OkSource})
    monkeypatch.setattr(main_module, "SOURCES_ENABLED", ["ok_source"])
    monkeypatch.setattr(main_module, "DetailWatcher", _SinDetalles)
    monkeypatch.setattr(main_module, "DASHBOARD_OUT_DIR", str(tmp_path / "d"))
    monkeypatch.setattr(storage, "DB_PATH", tmp_path / "seen.db")
    monkeypatch.setattr(notifier.requests, "post", post)
    monkeypatch.setenv("ANTHROPIC_API_KEY", "x")
    monkeypatch.setattr("sys.argv", ["main.py"])
    main_module.main()
    return " ".join(c.kwargs["json"]["text"] for c in post.call_args_list), preguntadas


@pytest.fixture
def perfil(monkeypatch):
    monkeypatch.setattr(profile, "_active_profile", replace(
        profile.get_active_profile(),
        volver_a_preguntar=((URL, date.today().isoformat()),)))


@pytest.mark.parametrize("dice", [True, False])
def test_se_juzga_otra_vez_una_sola_vez_y_avisa_si_ahora_es_que_si(
    telegram, monkeypatch, tmp_path, perfil, dice,  # noqa: F811
):
    _descartada(tmp_path)
    texto, preguntadas = _daily(monkeypatch, tmp_path, dice)
    assert URL in preguntadas
    assert (URL in texto) is dice

    texto, preguntadas = _daily(monkeypatch, tmp_path, dice)
    assert URL not in preguntadas and URL not in texto


def test_sin_pedirlo_lo_descartado_no_se_toca(
    telegram, monkeypatch, tmp_path,  # noqa: F811
):
    monkeypatch.setattr(profile, "_active_profile", replace(
        profile.get_active_profile(), volver_a_preguntar=()))
    _descartada(tmp_path)
    texto, preguntadas = _daily(monkeypatch, tmp_path, True)
    assert URL not in preguntadas and URL not in texto
