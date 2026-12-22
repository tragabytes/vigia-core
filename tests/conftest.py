"""Ajustes comunes: los reintentos de red no esperan de verdad en los tests."""
import pytest


@pytest.fixture(autouse=True)
def _reintentos_sin_espera(monkeypatch):
    from vigia.sources import base

    monkeypatch.setattr(base, "_ESPERAS_REINTENTO", (0, 0))
