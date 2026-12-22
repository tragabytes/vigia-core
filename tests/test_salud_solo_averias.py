"""
La issue de salud solo se abre por averías de verdad (Laureano, 22/12/2026).

Fallo que impide: la issue #58 de enfermería estuvo abierta del 19 al 22/12 sin
ninguna avería. El probe hace un solo intento de 10 s y cada día fallaba una
fuente distinta, aunque ese mismo día se hubiera leído bien (ISCIII, 22/12).
"""
from __future__ import annotations

import json
from datetime import date

from tests.test_health_alert import _install, _write_status
from vigia import health_alert, storage
from vigia.sources.base import RawItem, Source

HOY = date.today()


def _error(dias, **kw):
    return {"name": "isciii", "status": "error", "code": None, "url": "u",
            "detail": "Read timed out", "dias_fallando": dias,
            "fallando_desde": "2026-12-20", "ultimo_error": "Read timed out", **kw}


def test_un_fallo_suelto_del_probe_no_abre_issue_y_al_tercer_dia_si(monkeypatch, tmp_path):
    for dias, abre in ((1, False), (2, False), (3, True)):
        fake = _install(monkeypatch, open_issues=[])
        health_alert.run_health_issue(_write_status(tmp_path, [_error(dias)]))
        assert any(c[0] == "POST" for c in fake.calls) is abre, dias


def test_la_issue_abierta_se_cierra_si_solo_quedan_fallos_sueltos(monkeypatch, tmp_path):
    abierta = [{"number": 58, "body": health_alert._MARKER + "\n<!-- set:las_rozas -->"}]
    fake = _install(monkeypatch, abierta)
    health_alert.run_health_issue(_write_status(tmp_path, [_error(1)]))
    assert any(c[0] == "PATCH" and c[2].get("state") == "closed" for c in fake.calls)
    comentario = next(c for c in fake.calls if c[0] == "POST")
    assert "3 días" in comentario[2]["body"]


def _probe(monkeypatch, tmp_path):
    """Pasa el `--probe` de verdad con una fuente que falla; devuelve su fila."""
    from vigia import main as main_module

    class _Lenta(Source):
        name = "isciii"

        def fetch(self, since_date):
            return [RawItem(source="isciii", url="http://e.com/1", title="x", date=HOY)]

        def probe(self, timeout=10):
            return {"name": "isciii", "status": "error", "code": None, "url": "u",
                    "detail": "Read timed out"}

    monkeypatch.setattr(storage, "DB_PATH", tmp_path / "seen.db")
    monkeypatch.setattr(main_module, "DASHBOARD_OUT_DIR", str(tmp_path / "d"))
    assert main_module._run_probe([_Lenta]) == 1
    (fila,) = json.loads((tmp_path / "d" / "sources_status.json").read_text())
    return main_module, _Lenta, fila


def test_el_probe_no_cuenta_si_hoy_la_fuente_ya_trajo_algo(monkeypatch, tmp_path):
    main_module, fuente, fila = _probe(monkeypatch, tmp_path)
    assert fila["dias_fallando"] == 1  # sin lectura, el fallo cuenta

    monkeypatch.setattr(main_module, "SOURCE_REGISTRY", {"isciii": fuente})
    monkeypatch.setattr(main_module, "SOURCES_ENABLED", ["isciii"])
    monkeypatch.setattr(main_module, "send", lambda *a, **k: None)
    monkeypatch.delenv("ANTHROPIC_API_KEY", raising=False)
    monkeypatch.setattr("sys.argv", ["main.py"])
    main_module.main()

    _, _, fila = _probe(monkeypatch, tmp_path)
    assert fila["status"] == "error"  # en el panel se sigue viendo
    assert "dias_fallando" not in fila
    fake = _install(monkeypatch, open_issues=[])
    health_alert.run_health_issue(tmp_path / "d" / "sources_status.json")
    assert [c[0] for c in fake.calls] == ["GET"]


def test_leer_sin_traer_nada_no_disculpa_al_probe(tmp_path):
    """TES dio «0 items, 0 errores» un mes entero estando bloqueada: solo vale
    haber traído algo, y ese mismo día."""
    s = storage.Storage(tmp_path / "seen.db")
    s.anotar_lectura_con_datos("isciii", date(2026, 12, 21))
    assert s.fuentes_con_datos(date(2026, 12, 21)) == {"isciii"}
    assert s.fuentes_con_datos(date(2026, 12, 22)) == set()
