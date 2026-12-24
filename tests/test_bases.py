"""Lo que está en las bases y no en el anuncio (spec 006, fase 2), con textos de verdad.

Profesores visitantes 2027-28: el BOE dice «15 días hábiles». Contados salen el
24/12/2026, y ese día iba a llegar «Cierra HOY»; la ficha oficial de la subvención,
que el anuncio cita por su número, cierra el 28.
"""
from __future__ import annotations

import json
from datetime import date, datetime
from pathlib import Path

import pytest
import requests

from vigia import bases, enricher, procesos
from vigia.storage import Item, Storage

DATOS = Path(__file__).parent / "datos"
HOY = date(2026, 12, 23)
EXTRACTO = (DATOS / "boe_visitantes.txt").read_text(encoding="utf-8")
FICHA = json.loads((DATOS / "bdns_visitantes.json").read_text(encoding="utf-8"))


@pytest.fixture
def base(tmp_path):
    s = Storage(tmp_path / "seen.db")
    yield s
    s.close()


@pytest.fixture
def web(monkeypatch):
    """La ficha oficial, y lo que se le pide."""
    estado = {"ficha": dict(FICHA), "pedidas": []}

    class Respuesta:
        def raise_for_status(self):
            pass

        def json(self):
            return estado["ficha"]

    def get(url, **kw):
        estado["pedidas"].append(kw["params"]["numConv"])
        if estado["ficha"] is None:
            raise requests.ConnectionError("no contesta")
        return Respuesta()
    monkeypatch.setattr(bases.requests, "get", get)
    monkeypatch.setattr(enricher, "_fetch_body_full", lambda url: EXTRACTO)
    return estado


def _visitantes():
    return Item(
        source="boe", url="https://www.boe.es/diario_boe/txt.php?id=BOE-B-2026-39856",
        titulo="Extracto de la Resolución de 27 de noviembre de 2026, de la Subsecretaría, "
               "por la que se convocan plazas para profesorado visitante español",
        fecha=date(2026, 12, 2), categoria="oposicion", first_seen_at=datetime(2026, 12, 3, 9))


def _dice(base):
    ((p,), _) = procesos.procesos(base, HOY)
    return " ".join(p["dice"][0]["d"])


def test_una_subvencion_cierra_cuando_dice_su_ficha(base, web):
    """También la que ya estaba guardada con la fecha contada, como estaba el 23/12."""
    item = _visitantes()
    base.save(item)
    base.guardar_porque(item.id_hash, {"leido": True, "pide": "2026-12-24", "calculada": True})
    enricher.contar_plazos(base, HOY)
    assert _dice(base) == "Puedes apuntarte hasta el 28 de diciembre."
    enricher.contar_plazos(base, HOY)
    assert web["pedidas"] == ["945687"]  # con la fecha segura, no se vuelve a mirar


def test_si_ya_se_habia_recordado_la_contada_se_avisa_de_la_buena(base, web):
    """El 23/12/2026 salió «Cierra mañana» con la contada: sin olvidarlo, ya no
    llegaría ningún recordatorio del 28."""
    item = _visitantes()
    base.save(item)
    base.guardar_porque(item.id_hash, {"leido": True, "pide": "2026-12-24", "calculada": True})
    for dias in (7, 3, 1):
        base.mark_reminder_sent(item.id_hash, dias, "2026-12-23T15:30:00")
    enricher.contar_plazos(base, HOY)
    assert base.get_sent_reminder_thresholds(item.id_hash) == set()
    base.mark_reminder_sent(item.id_hash, 7, "2026-12-24T08:10:00")
    enricher.contar_plazos(base, date(2026, 12, 24))
    assert base.get_sent_reminder_thresholds(item.id_hash) == {7}  # solo se olvida una vez


def test_si_la_ficha_confirma_la_contada_no_se_repite_el_recordatorio(base, web):
    item = _visitantes()
    base.save(item)
    base.guardar_porque(item.id_hash, {"leido": True, "pide": "2026-12-24", "calculada": True})
    base.mark_reminder_sent(item.id_hash, 7, "2026-12-18T08:10:00")
    web["ficha"]["fechaFinSolicitud"] = "2026-12-24"
    enricher.contar_plazos(base, HOY)
    assert _dice(base) == "Puedes apuntarte hasta mañana, 24 de diciembre."
    assert base.get_sent_reminder_thresholds(item.id_hash) == {7}


def test_si_la_ficha_no_contesta_vale_la_contada_y_se_mira_otro_dia(base, web):
    base.save(_visitantes())
    web["ficha"] = None
    enricher.contar_plazos(base, HOY)
    assert _dice(base) == "Puedes apuntarte hasta mañana, 24 de diciembre (calculado)."
    web["ficha"] = dict(FICHA)
    enricher.contar_plazos(base, HOY)
    assert _dice(base) == "Puedes apuntarte hasta el 28 de diciembre."


def test_un_dia_sin_boe_no_pierde_la_fecha_que_ya_se_tenia(base, web, monkeypatch):
    """Las subvenciones se vuelven a abrir cada día hasta tener la fecha de su ficha."""
    item = _visitantes()
    base.save(item)
    base.guardar_porque(item.id_hash, {"leido": True, "pide": "2026-12-24", "calculada": True})
    monkeypatch.setattr(enricher, "_fetch_body_full", lambda url: "")
    enricher.contar_plazos(base, HOY)
    assert _dice(base) == "Puedes apuntarte hasta mañana, 24 de diciembre (calculado)."


@pytest.mark.parametrize("fecha,dice", [
    # Un festivo alarga unos días, no semanas: una fecha así es de otra cosa.
    ("2027-03-31", "Puedes apuntarte hasta mañana, 24 de diciembre (calculado)."),
    # Anterior al propio anuncio: el año mal puesto no cierra una plaza abierta.
    ("2025-12-28", "Puedes apuntarte hasta mañana, 24 de diciembre (calculado)."),
    # Si no dicen lo mismo, la más temprana.
    ("2026-12-23", "Puedes apuntarte hasta hoy, 23 de diciembre."),
    (None, "Puedes apuntarte hasta mañana, 24 de diciembre (calculado)."),
])
def test_la_ficha_tiene_que_cuadrar_con_el_anuncio(base, web, fecha, dice):
    web["ficha"]["fechaFinSolicitud"] = fecha
    base.save(_visitantes())
    enricher.contar_plazos(base, HOY)
    assert _dice(base) == dice


def test_solo_se_mira_la_ficha_de_las_subvenciones(base, web):
    """Una plaza con la fecha contada no tiene ficha que mirar: ni se vuelve a abrir."""
    item = Item(source="bocm", url="https://www.bocm.es/bocm-20261222-84",
                titulo="– San Fernando de Henares. Ofertas de empleo. Proceso selectivo",
                fecha=date(2026, 12, 22), categoria="oposicion")
    base.save(item)
    base.guardar_porque(item.id_hash, {"leido": True, "pide": "2027-01-11", "calculada": True})
    enricher.contar_plazos(base, HOY)
    assert web["pedidas"] == []
    assert bases.cierre_de_subvencion("El plazo será de 15 días hábiles.") is None
    assert web["pedidas"] == []
