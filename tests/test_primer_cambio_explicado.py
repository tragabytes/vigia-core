"""
El primer cambio de una página ya avisada tiene que decir QUÉ ha cambiado.

Fallo que impide: el aviso solo decía «ha cambiado», y llegaba también si lo
único distinto era la fecha de «Última actualización». Se comparaba con el
texto guardado en `items`, que en el primer cambio no existe; el anterior sí
está en `detail_snapshots`.
"""
from __future__ import annotations

from datetime import date
from unittest.mock import MagicMock, patch

from tests.test_telegram_caido import _respuesta, telegram  # noqa: F401  (fixture)
from vigia import diff_summarizer, main as main_module, notifier, storage
from vigia.sources.base import Source
from vigia.storage import Item, Storage
from vigia.watchers import detail_watcher

URL = "https://canal.example.com/245"
FICHA = "<main><p>Enfermería del Trabajo</p><p>Última actualización: {}</p>{}</main>"


class _Nada(Source):
    name = "nada"

    def fetch(self, since_date):
        return []


def _daily(monkeypatch, tmp_path, html):
    """Un daily en el que la página vigilada contesta `html`. Devuelve
    (mensajes de Telegram, diffs que se le pasaron a la IA)."""
    diffs = []

    def _ia(antes, ahora):
        diffs.append((antes, ahora))
        return True, "Sale la lista de admitidos"

    post = MagicMock(return_value=_respuesta())
    monkeypatch.setattr(diff_summarizer, "_classify_via_llm", _ia)
    monkeypatch.setattr(main_module, "SOURCE_REGISTRY", {"nada": _Nada})
    monkeypatch.setattr(main_module, "SOURCES_ENABLED", ["nada"])
    monkeypatch.setattr(main_module, "DASHBOARD_OUT_DIR", str(tmp_path / "d"))
    monkeypatch.setattr(storage, "DB_PATH", tmp_path / "seen.db")
    monkeypatch.setattr(notifier.requests, "post", post)
    monkeypatch.delenv("ANTHROPIC_API_KEY", raising=False)
    monkeypatch.setattr("sys.argv", ["main.py"])
    pagina = MagicMock(status_code=200, text=html, headers={}, url=URL)
    with patch.object(detail_watcher.requests, "get", return_value=pagina):
        main_module.main()
    return " ".join(c.kwargs["json"]["text"] for c in post.call_args_list), diffs


def test_el_primer_cambio_se_explica_y_el_cosmetico_no_avisa(
    telegram, monkeypatch, tmp_path,  # noqa: F811
):
    s = Storage(tmp_path / "seen.db")
    s.save(Item(source="canal_isabel_ii", url=URL, fecha=date.today(),
                titulo="Enfermero/a del Trabajo", categoria="oposicion"))
    s.close()

    # Primera visita: solo se guarda. Luego cambia solo la fecha de la página.
    assert _daily(monkeypatch, tmp_path, FICHA.format("1 de mayo", ""))[0] == ""
    texto, diffs = _daily(monkeypatch, tmp_path, FICHA.format("2 de mayo", ""))
    assert texto == "" and diffs == []

    texto, diffs = _daily(
        monkeypatch, tmp_path, FICHA.format("3 de mayo", "<p>Lista de admitidos</p>"))
    ((antes, ahora),) = diffs
    assert "2 de mayo" in antes and "admitidos" not in antes
    assert "Lista de admitidos" in ahora
    assert "Sale la lista de admitidos" in texto
