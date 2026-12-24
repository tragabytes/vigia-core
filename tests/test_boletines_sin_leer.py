"""
Un boletín que no se ha podido leer se dice, y se vuelve a pedir hasta que se lee.

Fallo que impide (24/12/2026): el BOCM de ese día no contestó, pero el del 21 sí. Como la
fuente «había traído algo», el panel respondió «Sí, se ha leído todo» y no contaba para
el aviso de averías. Además, un boletín solo se pedía los tres días siguientes: el de un
viernes, el viernes y el lunes. Si no contestaba ninguno de los dos, se perdía.
"""
from __future__ import annotations

import json
import re
import shutil
import subprocess
from datetime import date, datetime, timedelta, timezone
from pathlib import Path
from unittest.mock import patch

import pytest

from tests.test_health_alert import _install
from vigia import health_alert, procesos, storage
from vigia import main as main_module
from vigia.sources import bocm, boe
from vigia.sources.base import RawItem, Source, dias_de_boletin, errores_por_dia
from vigia.storage import Storage

VIERNES, SABADO, LUNES, MARTES, MIERCOLES, JUEVES = (
    date(2026, 12, d) for d in (18, 19, 21, 22, 23, 24))


def _iso(*dias):
    return [d.isoformat() for d in dias]


# --- qué días se piden ------------------------------------------------------

def test_se_piden_de_lunes_a_sabado_y_los_que_quedaron_sin_leer():
    assert dias_de_boletin(VIERNES, MARTES) == [VIERNES, SABADO, LUNES, MARTES]
    assert dias_de_boletin(LUNES, MARTES, [VIERNES, LUNES]) == [VIERNES, LUNES, MARTES]


@pytest.mark.parametrize("modulo, clase", [(boe, boe.BOESource), (bocm, bocm.BOCMSource)])
def test_boe_y_bocm_piden_tambien_los_pendientes(modulo, clase):
    class _Jueves(date):
        @classmethod
        def today(cls):
            return JUEVES

    pedidos = []
    fuente = clase()
    fuente.pendientes = (VIERNES,)
    with patch.object(modulo, "date", _Jueves), patch.object(
            clase, "_fetch_day", side_effect=lambda d: pedidos.append(d) or []):
        fuente.fetch(MIERCOLES)
    assert clase.por_dias and pedidos == [VIERNES, MIERCOLES, JUEVES]


@pytest.mark.parametrize("modulo", [boe, bocm])
def test_cada_error_del_boe_y_del_bocm_empieza_por_su_dia(modulo):
    """De ahí sale qué boletín falta."""
    codigo = Path(modulo.__file__).read_text(encoding="utf-8")
    apuntes = re.findall(r"last_errors\.append\(\s*(.{12})", codigo)
    assert apuntes and set(apuntes) == {'f"{target}: '}


def test_un_error_sin_dia_vale_para_todos():
    dias = [LUNES, MARTES]
    assert errores_por_dia(dias, ["2026-12-22: 2 de 9 PDFs sin leer", "2026-12-22: otro"]) == {
        "2026-12-22": "2 de 9 PDFs sin leer"}
    assert errores_por_dia(dias, ["timeout"]) == {"2026-12-21": "timeout", "2026-12-22": "timeout"}
    assert errores_por_dia(dias, []) == {}


# --- qué se apunta ----------------------------------------------------------

def test_lo_que_ya_se_leyo_no_falta_aunque_hoy_falle(tmp_path):
    """Lo que pasó el 24: fallaron tres, y dos ya se habían leído."""
    s = Storage(tmp_path / "seen.db")
    s.anotar_boletines("bocm", [LUNES, MARTES, MIERCOLES], {}, MIERCOLES)
    no_va = dict.fromkeys(_iso(MARTES, MIERCOLES, JUEVES), "timeout")
    s.anotar_boletines("bocm", [LUNES, MARTES, MIERCOLES, JUEVES], no_va, JUEVES)
    assert s.boletines_sin_leer(JUEVES) == {"bocm": {
        "dias": 1, "desde": "2026-12-24", "faltan": ["2026-12-24"],
        "error": "sin leer 2026-12-24: timeout"}}
    s.anotar_boletines("bocm", [JUEVES], {}, JUEVES)  # la lectura de la tarde
    assert s.boletines_sin_leer(JUEVES) == {}


def test_cuenta_dias_distintos_y_se_cansa_a_los_diez(tmp_path):
    s = Storage(tmp_path / "seen.db")
    for hoy in (VIERNES, VIERNES, LUNES, MARTES):
        s.anotar_boletines("bocm", [VIERNES], {"2026-12-18": "timeout"}, hoy)
    s.anotar_boletines("bocm", [MARTES], {"2026-12-22": "reset"}, MARTES)
    falta = s.boletines_sin_leer(MARTES)["bocm"]
    assert (falta["dias"], falta["desde"], falta["faltan"]) == (
        3, "2026-12-18", _iso(VIERNES, MARTES))
    assert s.boletines_sin_leer(VIERNES + timedelta(days=11))["bocm"]["faltan"] == _iso(MARTES)
    assert s.boletines_sin_leer(MARTES + timedelta(days=11)) == {}


# --- el pipeline entero -----------------------------------------------------

@pytest.fixture
def daily(monkeypatch, tmp_path):
    """`daily(hoy, caidos)`: un día de trabajo con un BOCM que no sirve `caidos`.
    Devuelve los días que ha pedido."""
    pedidos, no_va, reloj = [], set(), {}

    class _Fecha(date):
        @classmethod
        def today(cls):
            return reloj["hoy"]

    class _Bocm(Source):
        name, por_dias = "bocm", True

        def fetch(self, since_date):
            items = []
            for d in dias_de_boletin(since_date, reloj["hoy"], self.pendientes):
                pedidos.append(d)
                if d in no_va:
                    self.last_errors.append(f"{d}: timeout")
                else:
                    items.append(RawItem(source="bocm", url=f"http://e.com/{d}", title="x", date=d))
            return items

        def probe(self, timeout=10):
            return {"name": "bocm", "status": "error" if no_va else "ok", "code": None,
                    "url": "u", "detail": "timeout" if no_va else ""}

    monkeypatch.setattr(main_module, "date", _Fecha)
    monkeypatch.setattr(storage, "date", _Fecha)
    monkeypatch.setattr(main_module, "SOURCE_REGISTRY", {"bocm": _Bocm})
    monkeypatch.setattr(main_module, "SOURCES_ENABLED", ["bocm"])
    monkeypatch.setattr(storage, "DB_PATH", tmp_path / "seen.db")
    monkeypatch.setattr(main_module, "DASHBOARD_OUT_DIR", str(tmp_path / "d"))
    monkeypatch.setattr(main_module, "send", lambda *a, **k: None)
    monkeypatch.setattr("sys.argv", ["main.py"])
    monkeypatch.delenv("ANTHROPIC_API_KEY", raising=False)

    def _corre(hoy, caidos=()):
        reloj["hoy"] = hoy
        pedidos.clear(), no_va.clear(), no_va.update(caidos)
        main_module.main()
        main_module._run_probe([_Bocm])
        return list(pedidos)
    return _corre


def _panel(tmp_path):
    return Storage(tmp_path / "seen.db").boletines_sin_leer().get("bocm")


def test_el_boletin_de_un_viernes_se_pide_hasta_que_se_lee(daily, tmp_path, monkeypatch):
    def issue():
        fake = _install(monkeypatch, open_issues=[])
        health_alert.run_health_issue(tmp_path / "d" / "sources_status.json")
        return [c[2]["body"] for c in fake.calls if c[0] == "POST"]

    assert VIERNES in daily(VIERNES, {VIERNES}) and issue() == []
    assert VIERNES in daily(LUNES, {VIERNES}) and issue() == []
    # Antes, el martes ya no se pedía.
    assert daily(MARTES, {VIERNES}) == [VIERNES, SABADO, LUNES, MARTES]
    assert _panel(tmp_path)["dias"] == 3
    (cuerpo,) = issue()  # y la fuente traía algo todos los días
    assert "sin leer 2026-12-18: timeout" in cuerpo
    assert VIERNES in daily(MIERCOLES)
    assert _panel(tmp_path) is None and issue() == []
    assert VIERNES not in daily(JUEVES)


def test_que_traiga_algo_no_tapa_lo_que_falta(daily, tmp_path):
    daily(MIERCOLES)
    daily(JUEVES, {MARTES, MIERCOLES, JUEVES})
    s = Storage(tmp_path / "seen.db")
    fallan = procesos.configuracion(s, datetime(2026, 12, 24, 8, tzinfo=timezone.utc))["fallan"]
    assert fallan == [{"nombre": "BOCM", "dias": 1, "desde": "2026-12-24",
                       "faltan": ["2026-12-24"]}]
    assert s.get_rachas("lectura") == {}  # no cuenta dos veces


def test_si_la_fuente_revienta_faltan_todos_los_que_se_pidieron(daily, tmp_path, monkeypatch):
    def revienta(self, since_date):
        raise RuntimeError("cambió la web")
    monkeypatch.setattr(main_module.SOURCE_REGISTRY["bocm"], "fetch", revienta)
    daily(MARTES)
    assert _panel(tmp_path)["faltan"] == _iso(SABADO, LUNES, MARTES)


def test_un_ensayo_no_apunta_nada(daily, tmp_path, monkeypatch):
    monkeypatch.setattr("sys.argv", ["main.py", "--dry-run"])
    daily(JUEVES, {JUEVES})
    assert _panel(tmp_path) is None


# --- lo que lee ella --------------------------------------------------------

def test_el_panel_dice_que_boletin_falta(tmp_path):
    node = shutil.which("node")
    if not node:
        pytest.skip("sin node no se puede ejecutar el panel")
    js = (Path(procesos.__file__).parent / "panel" / "panel.js").read_text(encoding="utf-8")
    trozos = [re.search(p, js, re.M | re.S).group() for p in (
        r"^const MESES.*?;$", r"^const SEMANA.*?;$", r"^const num .*?;$",
        r"^const enMadrid.*?^const hace[^\n]*", r"^const menos .*?^\};$", r"^const falta .*?;$")]
    casos = [
        [{"nombre": "BOCM", "dias": 1, "desde": "2026-12-24", "faltan": ["2026-12-24"]}],
        [{"nombre": "BOCM", "dias": 3, "desde": "2026-12-22",
          "faltan": ["2026-12-22", "2026-12-23", "2026-12-24"]},
         {"nombre": "TES", "dias": 4, "desde": "2026-12-21"}],
        [{"nombre": "TES", "dias": 1, "desde": "2026-12-24"},
         {"nombre": "CODEM", "dias": 1, "desde": "2026-12-24"}],
    ]
    guion = tmp_path / "falta.js"
    guion.write_text("\n".join(trozos) + f"""
HOY = '2026-12-24'; const CFG = {{ fuentes: 15 }};
console.log(JSON.stringify({json.dumps(casos)}.map((F) => [menos(F), ...F.map(falta)])));""",
                     encoding="utf-8")
    salida = subprocess.run([node, str(guion)], capture_output=True, check=True).stdout
    assert json.loads(salida) == [
        ["Todo menos 1 boletín.",
         "No se ha podido leer el BOCM del jueves 24 de diciembre."],
        ["Todo menos 1 fuente de 15 y 3 boletines.",
         "No se ha podido leer el BOCM de 3 días: 22 dic, 23 dic y 24 dic.",
         "TES no se lee desde el lunes 21 de diciembre."],
        ["Todo menos 2 fuentes de 15.",
         "TES no se lee desde el jueves 24 de diciembre.",
         "CODEM no se lee desde el jueves 24 de diciembre."],
    ]
