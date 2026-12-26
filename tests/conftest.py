"""Ajustes comunes: ningún test sale a internet, y los reintentos de red no esperan de
verdad."""
import socket

import pytest

_getaddrinfo = socket.getaddrinfo


@pytest.fixture(autouse=True)
def _sin_internet(monkeypatch):
    """Una web que no contesta desde GitHub (el BOE, a ratos) dejaba el CI colgado más de
    diez minutos: había tests que la pedían de verdad sin que se notara."""
    def solo_aqui(host, *a, **k):
        if host not in ("127.0.0.1", "localhost"):
            raise socket.gaierror(f"los tests no salen a internet: {host}")
        return _getaddrinfo(host, *a, **k)

    monkeypatch.setattr(socket, "getaddrinfo", solo_aqui)


@pytest.fixture(autouse=True)
def _reintentos_sin_espera(monkeypatch):
    from vigia.sources import base

    monkeypatch.setattr(base, "_ESPERAS_REINTENTO", (0, 0))
