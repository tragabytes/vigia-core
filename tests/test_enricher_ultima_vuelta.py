"""
La IA no puede quedarse pidiendo páginas sin contestar.

Caso real: la plaza de San Fernando de Henares (BOE-A-2026-24666, 22/12/2026)
agotó las 4 vueltas pidiendo páginas y se quedó sin resumir; lo mismo pasaba a
diario desde abril con una oferta del Canal de Isabel II que llegó por CODEM.
"""
from __future__ import annotations

from datetime import date
from types import SimpleNamespace

from vigia import enricher
from vigia.storage import Item


def test_en_la_ultima_vuelta_contesta_con_lo_que_tiene(monkeypatch):
    monkeypatch.setattr(enricher, "_run_fetch_url", lambda url: "ERROR: 404")
    llamadas = []

    def create(**kw):
        llamadas.append(kw.get("tool_choice"))
        if kw.get("tool_choice") == {"type": "none"}:
            assert "Responde ahora" in kw["messages"][-1]["content"][-1]["text"]
            return SimpleNamespace(
                stop_reason="end_turn", usage=None,
                content=[SimpleNamespace(type="text", text='{"is_relevant": true}')])
        return SimpleNamespace(
            stop_reason="tool_use", usage=None,
            content=[SimpleNamespace(type="tool_use", id="t", name="fetch_url",
                                     input={"url": "https://www.boe.es/x"})])

    cliente = SimpleNamespace(messages=SimpleNamespace(create=create))
    item = Item(source="boe", url="https://www.boe.es/x", titulo="Plaza",
                fecha=date(2026, 11, 24), categoria="oposicion")

    assert enricher._enrich_one(cliente, item)["is_relevant"] is True
    assert llamadas == [None] * (enricher.MAX_TOOL_ITERATIONS - 1) + [{"type": "none"}]
