"""
Telegram caído o lento no debe hacer perder avisos.

Fallo que impide: el 4/12 y el 16/12/2026 (enfermería) y el 18/12/2026
(docencia) Telegram tardó más de 15 s en responder; el envío lanzó
`ReadTimeout`, el run terminó en rojo y la BD de estado se guardó igualmente
(`if: always()`) con los avisos ya marcados como vistos: no se reintentaron
nunca. El 18/12 se perdió así la oposición de Secundaria de la Generalitat
Valenciana con Geografía e Historia (BOE-A-2026-26512).

Ahora: cada envío se reintenta; si Telegram sigue sin responder, el mensaje
se guarda en la BD y sale en el siguiente run, marcado «Con retraso».
"""
from __future__ import annotations

import sqlite3
from datetime import date
from unittest.mock import MagicMock

import pytest
import requests

from vigia.sources.base import RawItem, Source

CHAT = "123456789"


class _OkSource(Source):
    name = "ok_source"

    def fetch(self, since_date: date) -> list[RawItem]:
        return [
            RawItem(
                source=self.name,
                url="http://example.com/1",
                title="convocatoria enfermería del trabajo prueba",
                date=date.today(),
                text="",
            )
        ]


class _SinDetalles:
    """DetailWatcher inerte: el real haría GET a las URLs de la BD."""

    def __init__(self, storage):
        self.last_errors: list[str] = []

    def run(self):
        return []


def _respuesta(ok=True, status=200):
    return MagicMock(ok=ok, status_code=status, text="")


def _timeout(*args, **kwargs):
    raise requests.exceptions.ReadTimeout("read timeout=15")


@pytest.fixture
def telegram(monkeypatch):
    """Credenciales de prueba y sin esperas reales entre reintentos."""
    from vigia import notifier

    monkeypatch.setattr(notifier, "TELEGRAM_BOT_TOKEN", "t")
    monkeypatch.setattr(notifier, "TELEGRAM_CHAT_ID", CHAT)
    monkeypatch.setattr("time.sleep", lambda s: None)
    return notifier


def _run_pipeline(monkeypatch, tmp_path, post):
    from vigia import main as main_module
    from vigia import notifier, storage

    monkeypatch.setattr(main_module, "SOURCE_REGISTRY", {"ok_source": _OkSource})
    monkeypatch.setattr(main_module, "SOURCES_ENABLED", ["ok_source"])
    monkeypatch.setattr(main_module, "DetailWatcher", _SinDetalles)
    monkeypatch.setattr(storage, "DB_PATH", tmp_path / "seen.db")
    monkeypatch.setattr(
        main_module, "DASHBOARD_OUT_DIR", str(tmp_path / "dashboard"),
    )
    monkeypatch.delenv("ANTHROPIC_API_KEY", raising=False)
    monkeypatch.setattr(notifier.requests, "post", post)
    monkeypatch.setattr("sys.argv", ["main.py"])
    main_module.main()


# ---------------------------------------------------------------------------
# Reintento de cada envío
# ---------------------------------------------------------------------------

def test_reintenta_si_telegram_no_responde(telegram, monkeypatch):
    post = MagicMock(side_effect=[
        requests.exceptions.ReadTimeout("read timeout=15"),
        requests.exceptions.ConnectionError("reset"),
        _respuesta(),
    ])
    monkeypatch.setattr(telegram.requests, "post", post)

    assert telegram._send_chunk("hola") == []
    assert post.call_count == 3


def test_reintenta_si_telegram_da_error_de_servidor(telegram, monkeypatch):
    post = MagicMock(side_effect=[_respuesta(False, 502), _respuesta()])
    monkeypatch.setattr(telegram.requests, "post", post)

    assert telegram._send_chunk("hola") == []
    assert post.call_count == 2


def test_rechazo_definitivo_no_se_reintenta_ni_queda_pendiente(
    telegram, monkeypatch,
):
    """Un 400 (p. ej. «can't parse entities») se repetiría igual mañana: si se
    guardara como pendiente bloquearía todos los días siguientes."""
    post = MagicMock(return_value=_respuesta(False, 400))
    monkeypatch.setattr(telegram.requests, "post", post)

    assert telegram._send_chunk("hola") == []
    assert post.call_count == 1


def test_un_destinatario_caido_no_impide_el_envio_al_resto(
    telegram, monkeypatch,
):
    monkeypatch.setattr(telegram, "TELEGRAM_CHAT_ID", "111,222")

    def post(url, json, **kwargs):
        if json["chat_id"] == "111":
            raise requests.exceptions.ReadTimeout("read timeout=15")
        return _respuesta()

    enviados = MagicMock(side_effect=post)
    monkeypatch.setattr(telegram.requests, "post", enviados)

    assert telegram._send_chunk("hola") == ["111"]
    chats = [c.kwargs["json"]["chat_id"] for c in enviados.call_args_list]
    assert "222" in chats


# ---------------------------------------------------------------------------
# Lo que no sale hoy, sale en el siguiente run
# ---------------------------------------------------------------------------

def test_aviso_no_enviado_sale_en_el_siguiente_run(
    telegram, monkeypatch, tmp_path,
):
    # Run 1: Telegram no responde ni tras reintentar → run en rojo.
    with pytest.raises(SystemExit) as salida:
        _run_pipeline(monkeypatch, tmp_path, MagicMock(side_effect=_timeout))
    assert salida.value.code == 1

    # Run 2: Telegram ya responde; la fuente no trae nada nuevo (el item ya
    # está en la BD), pero el aviso pendiente sale con la marca de retraso.
    post = MagicMock(return_value=_respuesta())
    _run_pipeline(monkeypatch, tmp_path, post)

    textos = [c.kwargs["json"]["text"] for c in post.call_args_list]
    assert any(
        "convocatoria enfermería del trabajo prueba" in t and "Con retraso" in t
        for t in textos
    )

    # Run 3: ya entregado, no se repite.
    post = MagicMock(return_value=_respuesta())
    _run_pipeline(monkeypatch, tmp_path, post)
    assert post.call_count == 0


def test_pendiente_que_vuelve_a_fallar_se_conserva(
    telegram, monkeypatch, tmp_path,
):
    with pytest.raises(SystemExit):
        _run_pipeline(monkeypatch, tmp_path, MagicMock(side_effect=_timeout))
    with pytest.raises(SystemExit):
        _run_pipeline(monkeypatch, tmp_path, MagicMock(side_effect=_timeout))

    post = MagicMock(return_value=_respuesta())
    _run_pipeline(monkeypatch, tmp_path, post)
    textos = [c.kwargs["json"]["text"] for c in post.call_args_list]
    # Un solo reenvío (no uno por cada run fallido) y con la fecha original.
    assert sum("Con retraso" in t for t in textos) == 1
    assert date.today().strftime("%d/%m/%Y") in textos[0]


def test_la_bd_publica_no_guarda_el_chat_id(telegram, monkeypatch, tmp_path):
    """La rama `state` es pública: el pendiente identifica al destinatario
    sin dejar su chat_id a la vista."""
    with pytest.raises(SystemExit):
        _run_pipeline(monkeypatch, tmp_path, MagicMock(side_effect=_timeout))

    conn = sqlite3.connect(str(tmp_path / "seen.db"))
    filas = conn.execute("SELECT * FROM pending_messages").fetchall()
    conn.close()
    assert filas
    assert not any(CHAT in str(campo) for fila in filas for campo in fila)
