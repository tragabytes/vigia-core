"""
Lo que ya estaba abierto al encender un portal también se avisa (spec 011).

Fallo que impide: la bolsa 2026/27 de Sociales y Humanidades de los colegios CEU se
publicó el 16/9/2026. Su portal se encendió el 19/10 mirando solo los tres últimos días, y
no se avisó nunca. Y TES estuvo un mes sin leerse: 45 ofertas se quedaron sin mandar.
"""
from __future__ import annotations

import sys
from datetime import date, timedelta
from pathlib import Path
from unittest.mock import patch

import pytest

from vigia import main as main_module
from vigia.sources import epreselec, sap_successfactors, teamtailor, workday
from vigia.sources.base import RawItem, Source
from vigia.sources.workday import WorkdayPortal, WorkdaySource
from vigia.storage import Storage

HOY = date.today()
VENTANA = HOY - timedelta(days=3)
HACE_UN_MES = HOY - timedelta(days=30)


class _Portal(Source):
    """Un portal con dos ofertas abiertas, una de hoy y otra de hace un mes."""
    name = "portal"
    falla = False

    def listados(self):
        return ("COLE",)

    def fetch(self, since_date):
        if type(self).falla:
            self.last_errors.append("COLE: timeout")
            return []
        self.leidos_hoy.add("COLE")
        desde = self.desde("COLE", since_date)
        return [RawItem(self.name, f"https://{self.name}.es/{t}", f"Enfermería del Trabajo {t}", f)
                for t, f in (("nueva", HOY), ("antigua", HACE_UN_MES)) if f >= desde]


class _Otra(_Portal):
    name = "otra"


@pytest.fixture
def correr(tmp_path, monkeypatch):
    """Un daily de verdad con fuentes de mentira. Devuelve los títulos avisados."""
    bd = tmp_path / "seen.db"
    monkeypatch.delenv("ANTHROPIC_API_KEY", raising=False)
    monkeypatch.setattr(main_module, "Storage", lambda: Storage(bd))
    monkeypatch.setattr(main_module, "DASHBOARD_OUT_DIR", str(tmp_path / "data"))
    monkeypatch.setattr(main_module.DetailWatcher, "run", lambda self: [])
    monkeypatch.setattr(main_module, "resend_pending", lambda p: [])
    monkeypatch.setattr(_Portal, "falla", False)

    def _correr(*fuentes, args=()):
        avisados = []
        monkeypatch.setattr(main_module, "SOURCE_REGISTRY", {f.name: f for f in fuentes})
        monkeypatch.setattr(main_module, "SOURCES_ENABLED", [f.name for f in fuentes])
        monkeypatch.setattr(main_module, "send",
                            lambda items, *a, **k: avisados.extend(i.titulo for i in items))
        monkeypatch.setattr(sys, "argv", ["vigia", *args])
        main_module.main()
        return avisados

    _correr.bd = bd
    return _correr


def _titulos(*cuales):
    return [f"Enfermería del Trabajo {c}" for c in cuales]


# --- el daily entero --------------------------------------------------------

def test_el_primer_dia_no_llega_de_golpe_lo_antiguo(correr):
    """Al publicar esto, las fuentes de siempre no sueltan lo que se decidió no mandar."""
    assert correr(_Portal) == _titulos("nueva")
    assert correr(_Portal) == []


def test_la_que_falle_ese_dia_tampoco_lo_suelta_al_siguiente(correr, monkeypatch):
    """Que la cuenta empiece con las demás no la convierte en nueva."""
    monkeypatch.setattr(_Otra, "falla", True, raising=False)
    correr(_Portal, _Otra)
    monkeypatch.setattr(_Otra, "falla", False)
    correr(_Portal, _Otra)
    assert "https://otra.es/antigua" not in {
        i.url for i in Storage(correr.bd).iter_full_items()}


def test_una_fuente_nueva_trae_todo_lo_abierto_y_una_sola_vez(correr):
    correr(_Portal)
    assert correr(_Portal, _Otra) == _titulos("nueva", "antigua")
    assert Storage(correr.bd).get_listados()["otra"] == {"COLE": HOY}
    assert correr(_Portal, _Otra) == []


def test_si_falla_su_primer_dia_lo_trae_cuando_se_deje_leer(correr, monkeypatch):
    correr(_Portal)
    monkeypatch.setattr(_Portal, "falla", True)
    assert correr(_Portal, _Otra) == []
    monkeypatch.setattr(_Portal, "falla", False)
    assert correr(_Portal, _Otra) == _titulos("nueva", "antigua")


def test_el_ensayo_sin_guardar_no_lo_da_por_leido(correr, capsys):
    correr(_Portal)
    correr(_Portal, _Otra, args=["--dry-run"])
    assert "https://otra.es/antigua" in capsys.readouterr().out
    assert "otra" not in Storage(correr.bd).get_listados()


# --- desde cuándo se mira ---------------------------------------------------

def test_tras_una_averia_se_lee_desde_la_ultima_vez_y_no_mas():
    fuente = _Portal()
    fuente.leidos = {"COLE": HACE_UN_MES}
    assert fuente.desde("COLE", VENTANA) == HACE_UN_MES - timedelta(days=2)
    fuente.leidos = {"COLE": HOY - timedelta(days=1)}
    assert fuente.desde("COLE", VENTANA) == VENTANA


def test_sin_cuenta_o_con_una_fecha_pedida_a_mano_vale_la_ventana():
    fuente = _Portal()
    assert fuente.desde("COLE", VENTANA) == VENTANA
    fuente.leidos = {"COLE": HOY}
    assert fuente.desde("COLE", HACE_UN_MES) == HACE_UN_MES


# --- los portales del núcleo ------------------------------------------------

_CEU = WorkdayPortal("CEU", "Colegios CEU", "https://ceu.wd3.myworkdayjobs.com", "ceu", "COL",
                     palabras=("sociales",))


def _workday(leidos, paginas):
    fuente = WorkdaySource()
    fuente.leidos = leidos
    with patch.object(workday, "_portales", lambda: [_CEU]), patch.object(
            WorkdaySource, "_pagina", side_effect=paginas):
        return [i.title for i in fuente.fetch(VENTANA)], fuente


def test_la_bolsa_del_ceu_llega_al_encender_su_portal():
    bolsa = {"title": "Bolsa Curso 26-27. SOCIALES/HUMANIDADES", "externalPath": "/job/R5935",
             "postedOn": "Posted 30+ Days Ago"}
    pagina = {"total": 1, "jobPostings": [bolsa]}
    assert _workday(None, [pagina])[0] == []
    titulos, fuente = _workday({}, [pagina])
    assert titulos == [bolsa["title"]] and fuente.leidos_hoy == {"CEU"}


def test_un_listado_a_medias_o_vacio_no_se_da_por_leido():
    oferta = {"title": "Sociales", "externalPath": "/job/1", "postedOn": "Posted Today"}
    a_medias = [{"total": 40, "jobPostings": [oferta] * 20}, TimeoutError("corte")]
    assert _workday({}, a_medias)[1].leidos_hoy == set()
    assert _workday({}, [{"total": 0, "jobPostings": []}])[1].leidos_hoy == set()


@pytest.mark.parametrize("modulo", [workday, teamtailor, sap_successfactors, epreselec])
def test_todos_los_portales_del_nucleo_llevan_la_cuenta(modulo):
    codigo = Path(modulo.__file__).read_text(encoding="utf-8")
    for pieza in ("def listados(self)", "self.desde(", "self.leidos_hoy.add("):
        assert pieza in codigo, f"{modulo.__name__}: falta {pieza}"
