"""
Una fuente que lleva días sin leerse tiene que llegarle a alguien.

Fallos que impide (45 dailies de cada bot, oct-dic 2026): Workday estuvo 34 días
y TES 30 sin leerse con la issue de salud abierta y sin asignar, y CODEM falló 6
días seguidos con el probe en verde. Además, el vigilante de detalles pedía cada
día páginas que la web había retirado (404).
"""
from __future__ import annotations

import json
from datetime import date, timedelta
from unittest.mock import MagicMock, patch

import pytest
import requests

from tests.test_health_alert import _install, _write_status
from vigia import dashboard, health_alert
from vigia.sources.base import RawItem, Source
from vigia.storage import Item, Storage
from vigia.watchers import detail_watcher
from vigia.watchers.detail_watcher import DetailWatcher

HOY = date(2026, 12, 22)


def _db(tmp_path):
    return Storage(tmp_path / "seen.db")


def test_la_racha_cuenta_dias_distintos_y_un_acierto_la_cierra(tmp_path):
    s = _db(tmp_path)
    s.anotar_resultado("lectura", "codem", "timeout", HOY)
    s.anotar_resultado("lectura", "codem", "timeout", HOY)  # segundo run del día
    s.anotar_resultado("lectura", "codem", "reset", HOY + timedelta(days=1))
    s.anotar_resultado("probe", "codem", "500", HOY)
    assert s.get_rachas("lectura") == {
        "codem": {"dias": 2, "desde": "2026-12-22", "error": "reset"}}
    s.anotar_resultado("lectura", "codem", None, HOY + timedelta(days=2))
    assert s.get_rachas("lectura") == {}
    assert s.get_rachas("probe")["codem"]["dias"] == 1


def test_el_status_de_las_fuentes_dice_cuanto_lleva_fallando(tmp_path):
    s = _db(tmp_path)
    for d in range(3):
        s.anotar_resultado("lectura", "codem", "timeout", HOY + timedelta(days=d))
    probe = [{"name": n, "status": "ok", "code": 200, "url": "u", "detail": ""}
             for n in ("codem", "boe")]
    dashboard.export_all(s, tmp_path / "out", probe_results=probe)
    filas = {f["name"]: f for f in json.loads(
        (tmp_path / "out" / "sources_status.json").read_text())}
    assert filas["codem"]["dias_fallando"] == 3
    assert filas["codem"]["ultimo_error"] == "timeout"
    assert "dias_fallando" not in filas["boe"]


# --- issue de salud ---------------------------------------------------------

def _fila(dias, status="ok"):
    return {"name": "codem", "status": status, "code": 200, "detail": "", "url": "u",
            "dias_fallando": dias, "fallando_desde": "2026-12-20",
            "ultimo_error": "Read timed out"}


@pytest.fixture
def owner(monkeypatch):
    monkeypatch.setenv("GITHUB_REPOSITORY_OWNER", "laureano")


def test_probe_ok_pero_tres_dias_sin_leer_abre_issue_asignada(monkeypatch, tmp_path, owner):
    fake = _install(monkeypatch, open_issues=[])
    health_alert.run_health_issue(_write_status(tmp_path, [_fila(3)]))
    (post,) = [c for c in fake.calls if c[0] == "POST"]
    assert post[2]["assignees"] == ["laureano"]
    assert "Read timed out" in post[2]["body"] and "2026-12-20" in post[2]["body"]


def test_dos_dias_sin_leer_no_avisan(monkeypatch, tmp_path, owner):
    fake = _install(monkeypatch, open_issues=[])
    health_alert.run_health_issue(_write_status(tmp_path, [_fila(2)]))
    assert [c[0] for c in fake.calls] == ["GET"]


def test_al_tercer_dia_la_issue_abierta_se_comenta_y_se_asigna_una_vez(
    monkeypatch, tmp_path, owner,
):
    abierta = [{"number": 7, "body": health_alert._MARKER + "\n<!-- set:codem -->"}]
    fake = _install(monkeypatch, abierta)
    health_alert.run_health_issue(_write_status(tmp_path, [_fila(3, "error")]))
    parche = next(c for c in fake.calls if c[0] == "PATCH")
    comentario = next(c for c in fake.calls if c[0] == "POST")
    assert parche[2]["assignees"] == ["laureano"]
    assert "3 días" in comentario[2]["body"]

    # Al cuarto día no se repite, ni se reasigna si Laureano se la quitó.
    abierta[0]["body"] = parche[2]["body"]
    fake = _install(monkeypatch, abierta)
    health_alert.run_health_issue(_write_status(tmp_path, [_fila(4, "error")]))
    assert not any(c[0] == "POST" for c in fake.calls)
    assert "assignees" not in next(c for c in fake.calls if c[0] == "PATCH")[2]


# --- el pipeline apunta cómo ha ido cada fuente -----------------------------

def _fuente(nombre, items, errores):
    class _F(Source):
        name = nombre

        def fetch(self, since_date):
            self.last_errors.extend(errores)
            return items
    return _F


def test_solo_cuenta_como_fallo_no_leer_nada(monkeypatch, tmp_path):
    from vigia import main as main_module, storage

    item = RawItem(source="a", url="http://e.com/1", title="x", date=HOY)
    fuentes = {
        "parcial": _fuente("parcial", [item], ["un portal no va"]),
        "muda": _fuente("muda", [], ["timeout"]),
        "sin_novedad": _fuente("sin_novedad", [], []),
    }
    monkeypatch.setattr(main_module, "SOURCE_REGISTRY", fuentes)
    monkeypatch.setattr(main_module, "SOURCES_ENABLED", list(fuentes))
    monkeypatch.setattr(storage, "DB_PATH", tmp_path / "seen.db")
    monkeypatch.setattr(main_module, "DASHBOARD_OUT_DIR", str(tmp_path / "d"))
    monkeypatch.setattr(main_module, "send", lambda *a, **k: None)
    monkeypatch.delenv("ANTHROPIC_API_KEY", raising=False)
    monkeypatch.setattr("sys.argv", ["main.py", "--dry-run"])
    main_module.main()
    assert _db(tmp_path).get_rachas("lectura") == {}  # un dry-run no cuenta
    monkeypatch.setattr("sys.argv", ["main.py"])
    main_module.main()
    assert set(_db(tmp_path).get_rachas("lectura")) == {"muda"}


# --- páginas retiradas ------------------------------------------------------

def _responde(status):
    r = MagicMock(status_code=status, text="<main>cuerpo</main>", headers={}, url="u")
    r.raise_for_status.side_effect = (
        requests.HTTPError(f"{status}", response=r) if status >= 400 else None)
    return r


@pytest.mark.parametrize("status,pedidas", [(404, 3), (410, 3), (500, 5)])
def test_deja_de_vigilar_lo_que_la_web_ha_retirado(tmp_path, monkeypatch, status, pedidas):
    s = _db(tmp_path)
    s.save(Item(source="iac", url="https://www.iac.es/x", titulo="t",
                fecha=date.today(), categoria="x"))
    dia = {"n": 0}
    real = Storage.anotar_resultado
    monkeypatch.setattr(Storage, "anotar_resultado", lambda self, t, n, e, hoy=None: real(
        self, t, n, e, HOY + timedelta(days=dia["n"])))
    with patch.object(detail_watcher.requests, "get", return_value=_responde(status)) as get:
        for dia["n"] in range(5):
            DetailWatcher(s).run()
    assert get.call_count == pedidas


# --- BOE: errores que antes no se veían -------------------------------------

def test_boe_dice_cuando_no_ha_podido_leer():
    from vigia.sources.boe import BOESource

    src = BOESource()
    assert src._parse_sumario({"data": {"otra": "forma"}}, HOY) == []
    assert "estructura inesperada" in src.last_errors[0]

    src = BOESource()
    with patch.object(src, "_fetch_html_with_pdf_links", side_effect=requests.Timeout("t")):
        src._build_raw_item("Convocatoria de enfermería", "https://www.boe.es/x", HOY,
                            "2B", "MINISTERIO DE SANIDAD")
    assert "sin leer https://www.boe.es/x" in src.last_errors[0]


def test_probe_del_boe_cuenta_por_la_misma_api():
    from vigia.sources.boe import BOESource

    item = {"titulo": "x", "url_html": "u"}
    bueno = MagicMock(status_code=200)
    bueno.json.return_value = {"data": {"sumario": {"diario": [
        {"seccion": {"codigo": "2B", "departamento": [
            {"nombre": "A", "item": item}, {"nombre": "B", "item": [item, item]}]}}]}}}
    festivo = MagicMock(status_code=404)
    with patch("vigia.sources.boe.requests.get", side_effect=[festivo, bueno]):
        assert BOESource().probe_content_count() == 3
