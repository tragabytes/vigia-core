"""Lo que sale cada año y ninguna fuente trae (spec 009)."""
from __future__ import annotations

import dataclasses
from datetime import date

import pytest

from vigia import calendario, notifier
from vigia import main as main_module
from vigia.profile import Cita, get_active_profile, set_active_profile
from vigia.storage import Storage

CITA = Cita("becas", "09-01", "becas <de prueba>", "En 2026 abrió el 10 de septiembre.",
            "https://ej.es/?a=1&b=2")


@pytest.mark.parametrize("hoy,anio", [
    ("2027-08-31", None), ("2027-09-01", 2027), ("2027-09-03", 2027), ("2027-10-01", 2027),
    ("2027-10-02", None), ("2026-12-29", None),
])
def test_cuando_toca(hoy, anio):
    toca = calendario.que_toca((CITA,), set(), date.fromisoformat(hoy))
    assert toca == ([(CITA, anio)] if anio else [])


def test_una_vez_al_anio():
    hoy = date(2027, 9, 2)
    assert not calendario.que_toca((CITA,), {("becas", 2027)}, hoy)
    assert calendario.que_toca((CITA,), {("becas", 2026)}, hoy)


def test_lo_de_diciembre_avisado_en_enero_es_del_anio_anterior():
    cita = CITA._replace(dia="12-28")
    assert calendario.que_toca((cita,), set(), date(2028, 1, 3)) == [(cita, 2027)]


def test_el_mensaje_no_dice_que_este_abierta():
    texto = notifier._build_message([], [], date(2027, 9, 1), citas=[CITA])
    assert "Suele abrir ahora: becas &lt;de prueba&gt;" in texto
    assert "No sé si ya está abierta" in texto
    assert 'href="https://ej.es/?a=1&amp;b=2"' in texto
    assert "Sin novedades" not in texto


def test_por_defecto_no_hay_nada():
    assert get_active_profile().calendario == ()


@pytest.fixture
def daily(tmp_path, monkeypatch):
    """Un daily entero sin fuentes ni novedades, el 1/9/2027."""
    class Hoy(date):
        @classmethod
        def today(cls):
            return cls(2027, 9, 1)

    class SinDetalles:
        def __init__(self, storage):
            self.last_errors = []

        def run(self):
            return []

    bd, enviados = tmp_path / "seen.db", []
    antes = get_active_profile()
    set_active_profile(dataclasses.replace(antes, calendario=(CITA,)))
    monkeypatch.setattr(main_module, "date", Hoy)
    monkeypatch.setattr(main_module, "Storage", lambda *a, **k: Storage(bd))
    monkeypatch.setattr(main_module, "SOURCES_ENABLED", [])
    monkeypatch.setattr(main_module, "DetailWatcher", SinDetalles)
    monkeypatch.setattr(main_module, "DASHBOARD_OUT_DIR", str(tmp_path / "docs"))
    monkeypatch.setattr(main_module, "resend_pending", lambda p: [])
    monkeypatch.setattr("sys.argv", ["vigia"])

    def correr(falla=False):
        def send(items, errors, run_date=None, reminders=None, citas=None):
            enviados.append(citas)
            if falla:
                raise notifier.TelegramUnavailable([("d", "texto", "2027-09-01")])
        monkeypatch.setattr(main_module, "send", send)
        main_module.main()
    yield correr, enviados, bd
    set_active_profile(antes)


def test_sale_aunque_no_haya_nada_mas_y_no_se_repite(daily):
    correr, enviados, _ = daily
    correr()
    correr()
    assert enviados == [[CITA]]


def test_si_telegram_falla_queda_guardado(daily):
    correr, _, bd = daily
    with pytest.raises(SystemExit):
        correr(falla=True)
    storage = Storage(bd)
    assert storage.get_pending_messages() == [("d", "texto", "2027-09-01")]
    storage.close()
