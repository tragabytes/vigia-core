"""Lo leído en las bases, en la primera línea, en el aviso y en la ficha (spec 006, fase 2).

Lo que impiden: que San Fernando de Henares vuelva a decir «Puedes apuntarte» sin
decir que piden carné de conducir; que se use lo leído para otro anuncio; y que contar
los días de unas bases estropee una fecha escrita, como la de los profesores visitantes.
"""
from __future__ import annotations

import dataclasses
import json
import re
from datetime import date, datetime, timedelta

import pytest

from vigia import mensaje_claro, porque, procesos
from vigia.profile import get_active_profile
from vigia.storage import Item, Storage

HOY = date(2026, 12, 24)
PDF = "https://apigw.convoca.online/api/files/public/9e5?origin=https://ayto-sanfernando.convoca.online"
CARNE = {"c": "carne", "t": "carné de conducir B",
         "f": ["f) Estar en posesión del permiso de conducir de la clase B."]}
ESPECIALIDAD = {"c": "titulo", "t": "especialidad en Enfermería del Trabajo",
                "f": ["Título de Especialista en Enfermería del Trabajo."]}
EUSKERA = {"c": "idioma", "t": "euskera C1", "f": ["Acreditación del perfil C1C1 de euskera."]}
LEIDO = {
    "exige": [CARNE], "tasa": {"e": 31.1, "f": ["es de 31,10 euros."]},
    "donde": {"t": "por internet, en ayto-sanfernando.convoca.online", "f": ["…"]},
    "examen": [{"t": "test de 80 preguntas", "f": ["…"]}],
    "siguiente": {"t": "en la página web", "f": ["…"]},
}


# ---------------------------------------------------------------------------
# La primera línea
# ---------------------------------------------------------------------------

def _hechos(**kw):
    return porque.Hechos(**{"movido": "2026-12-01", "vive": "2027-12-01", "fase": "convocatoria",
                            **kw})


@pytest.mark.parametrize("hechos, clase, frase", [
    (dict(exige=("carné de conducir B",), pide="2027-01-11", calculada=True), "si",
     "Puedes apuntarte, si tienes carné de conducir B, hasta el 11 de enero (calculado)."),
    (dict(exige=("euskera C1", "carné de conducir B"), pide="2027-01-11"), "si",
     "Puedes apuntarte, si tienes euskera C1 y carné de conducir B, hasta el 11 de enero."),
    (dict(exige=("euskera C1", "carné de conducir B", "inglés B2"), pide="2027-01-11"), "si",
     "Puedes apuntarte, si tienes euskera C1, carné de conducir B y algo más, hasta el 11 de "
     "enero."),
    (dict(exige=("euskera C1",)), "si",
     "Puedes apuntarte, si tienes euskera C1: no dice hasta cuándo."),
    (dict(exige=("euskera C1",), siempre=True), "si",
     "Puedes apuntarte, si tienes euskera C1, cuando quieras."),
    (dict(ya_eres="personal estatutario fijo", pide="2027-01-22", calculada=True), "interna",
     "Solo si ya eres personal estatutario fijo, hasta el 22 de enero (calculado)."),
    (dict(ya_eres="personal estatutario fijo", interna=True), "interna",
     "Solo si ya eres personal estatutario fijo: no dice hasta cuándo."),
    (dict(exige=("euskera C1",), pide="2026-12-10"), "no",
     "Ya no puedes apuntarte: acabó el 10 de diciembre de 2026."),
])
def test_la_condicion_va_en_la_primera_linea(hechos, clase, frase):
    t = porque.tramo(porque.calendario(_hechos(**hechos)), HOY)
    assert (t["k"], " ".join(t["d"])) == (clase, frase)


@pytest.mark.parametrize("mas", [
    dict(exige=("euskera C1",)), dict(ya_eres="personal estatutario fijo")])
def test_cada_dia_dice_lo_que_toca(mas):
    h = _hechos(pide="2026-12-28", calculada=True, vive="2027-02-01", **mas)
    dice = porque.calendario(h)
    for n in range(120):
        dia = date(2026, 12, 1) + timedelta(days=n)
        t = {k: v for k, v in porque.tramo(dice, dia).items() if k != "h"}
        assert t == porque._dice(h, dia.isoformat()), dia


# ---------------------------------------------------------------------------
# El proceso
# ---------------------------------------------------------------------------

def _plaza(**kw):
    datos = dict(
        source="bocm", url="https://www.bocm.es/bocm-20261222-84", fecha=date(2026, 12, 22),
        titulo="San Fernando de Henares. Proceso selectivo", categoria="oposicion",
        first_seen_at=datetime(2026, 12, 22, 9), fase="convocatoria", process_type="oposicion",
        organismo="Ayuntamiento de San Fernando de Henares", enriched_version=1, plazas=1,
        next_action="Presentar instancia en el portal antes del 11/01/2027.",
        url_bases="https://ayto-sanfernando.convoca.online/", tasas_eur=12.0,
        requisitos_clave=["Grado en Enfermería"], deadline_inscripcion="2027-01-11",
        deadline_estimated=True)
    return Item(**{**datos, **kw})


@pytest.fixture
def base(tmp_path):
    s = Storage(tmp_path / "seen.db")
    yield s
    s.close()


@pytest.fixture
def proceso(base, monkeypatch, tmp_path):
    """El proceso como sale en el panel, tras guardar lo leído en sus bases."""
    monkeypatch.setattr(mensaje_claro, "PROCESOS", {})
    monkeypatch.setattr(mensaje_claro, "EN_PANEL", set())

    def pon(leido, visto=None, **kw):
        item = _plaza(**kw)
        base.save(item)
        base.update_enrichment(item)
        base.guardar_porque(item.id_hash, {"leido": True, **(visto or {})})
        if leido is not None:
            base.guardar_bases(item.id_hash, {"de": item.id_hash, "del": "2026-12-22", **leido})
        vivos, cerrados = procesos.procesos(base, HOY)
        for nombre, lista in (("procesos", vivos), ("cerrados", cerrados)):
            (tmp_path / f"{nombre}.json").write_text(json.dumps(lista), encoding="utf-8")
        mensaje_claro.leer_panel(tmp_path)
        (p,) = vivos + cerrados
        return p, item
    return pon


def _linea(p, hoy=HOY):
    return " ".join(porque.tramo(p["dice"], hoy)["d"])


def _aviso(item):
    (lineas,) = mensaje_claro.bloques([item], HOY)
    return [re.sub(r"</?b>", "", s) for s in lineas]


CALCULADO = {"pide": "2027-01-11", "calculada": True}


def test_san_fernando_con_las_bases_leidas(proceso):
    p, item = proceso({"url": PDF, "cierre": "2027-01-11", "datos": LEIDO}, CALCULADO)
    assert _linea(p) == (
        "Puedes apuntarte, si tienes carné de conducir B, hasta el 11 de enero (calculado).")
    assert p["tasa"] == 31.1 and p["bases"] == PDF and p["leido"] == LEIDO
    assert p["dice"][0]["m"] == "Se pide por internet, en ayto-sanfernando.convoca.online."
    assert "ojo" not in p and "sin_leer" not in p
    assert _aviso(item) == [
        "🟢 Puedes apuntarte, si tienes carné de conducir B, hasta el 11 de enero (calculado).",
        "San Fernando de Henares. Proceso selectivo",
        "🏛️ Ayuntamiento de San Fernando de Henares",
        "🎯 Se pide por internet, en ayto-sanfernando.convoca.online.",
        "📊 Oposición · 1 plaza · 31,10\u00a0€ de tasa",
        f'🔗 <a href="https://www.bocm.es/bocm-20261222-84">BOCM</a> · <a href="{PDF}">Bases</a> · '
        f'<a href="{get_active_profile().dashboard_url}#p/{p["id"]}">Ver en el panel</a>',
    ]


def test_si_no_se_han_leido_se_dice_por_que_y_donde_estan(proceso):
    sede = "https://sede.getafe.es/sta?a=1&b=2"
    p, item = proceso({"url": sede, "motivo": "hay que buscarlas en la web que da el anuncio"},
                      CALCULADO)
    lineas = _aviso(item)
    assert lineas[0] == "🟢 Puedes apuntarte hasta el 11 de enero (calculado)."
    assert lineas[-2] == (
        '📄 Lee las bases antes de apuntarte: <a href="https://sede.getafe.es/sta?a=1&amp;b=2">hay '
        "que buscarlas en la web que da el anuncio</a>.")
    assert ">Bases<" not in lineas[-1]  # ese enlace no lleva a ellas
    assert p["sin_leer"] and p["bases"] == sede and "leido" not in p


def test_si_no_hay_donde_mirar_se_dice_igual(proceso):
    motivo = "están en el Boletín Oficial de Ceuta, número 6623, de 5 de junio de 2026"
    _, item = proceso({"motivo": motivo}, CALCULADO, url_bases=None)
    assert f"📄 Lee las bases antes de apuntarte: {motivo}." in _aviso(item)


def test_de_lo_que_ya_no_se_puede_pedir_no_se_manda_leer_nada(proceso):
    _, item = proceso({"motivo": "el anuncio no dice dónde están"}, {"pide": "2026-12-23"})
    assert not any("Lee las bases" in s for b in mensaje_claro.bloques([item], HOY) for s in b)


def test_si_nadie_las_ha_buscado_el_aviso_es_el_de_siempre(proceso):
    p, item = proceso(None, CALCULADO)
    assert not {"leido", "sin_leer", "generales", "ojo"} & set(p) and p["tasa"] == 12.0
    assert _aviso(item)[3] == "🎯 Presentar instancia en el portal antes del 11/01/2027."


def test_lo_leido_para_otro_anuncio_no_vale(proceso):
    p, _ = proceso({"de": "otro", "cierre": "2025-12-01", "datos": LEIDO}, CALCULADO)
    assert _linea(p) == "Puedes apuntarte hasta el 11 de enero (calculado)." and "leido" not in p


def test_lo_que_se_da_por_hecho_no_va_en_la_primera_linea_y_si_en_la_ficha(proceso, monkeypatch):
    """Donostia: la especialidad la tiene; el euskera, no se sabe."""
    datos = {**LEIDO, "exige": [ESPECIALIDAD, EUSKERA]}
    p, _ = proceso({"datos": datos}, CALCULADO)
    assert _linea(p).startswith("Puedes apuntarte, si tienes euskera C1, hasta")
    assert p["leido"]["exige"] == [ESPECIALIDAD, EUSKERA]
    otro = dataclasses.replace(get_active_profile(), se_da_por_hecho=())
    monkeypatch.setattr(procesos, "get_active_profile", lambda: otro)
    p, _ = proceso({"datos": datos}, CALCULADO)
    assert "especialidad en Enfermería del Trabajo y euskera C1" in _linea(p)


@pytest.mark.parametrize("dato, sobra", [
    ("titulo: especialidad en Enfermería del Trabajo", True),
    ("titulo: título de Enfermero/a Especialista en Enfermería del Trabajo", True),
    ("titulo: especialidad en Enfermería de Salud Mental", False),
    ("experiencia: dos años en Enfermería del Trabajo", False),
    ("titulo: máster en prevención de riesgos laborales", False),
    ("idioma: euskera C1", False),
])
def test_lo_que_enfermeria_da_por_hecho(dato, sobra):
    tipo, texto = dato.split(": ")
    assert procesos._se_da_por_hecho({"c": tipo, "t": texto}) is sobra


def test_solo_para_quien_ya_es_de_la_casa(proceso):
    puesto = {"c": "puesto", "t": "personal estatutario fijo", "f": ["…"]}
    p, item = proceso({"datos": {**LEIDO, "exige": [puesto]}}, CALCULADO)
    assert _linea(p) == (
        "Solo si ya eres personal estatutario fijo, hasta el 11 de enero (calculado).")
    assert _aviso(item)[0].startswith("⚪️ Solo si ya eres")
    assert "🎯 Si lo eres: se pide por internet, en ayto-sanfernando.convoca.online." in _aviso(item)


# ---------------------------------------------------------------------------
# Las bases y el anuncio no dicen lo mismo
# ---------------------------------------------------------------------------

@pytest.mark.parametrize("visto, escrita, cierre, linea, avisa", [
    # Dos plazos distintos, contados los dos: el que antes acaba, y se dice.
    (CALCULADO, None, "2027-01-04", "hasta el 4 de enero (calculado).", True),
    (CALCULADO, None, "2027-01-25", "hasta el 11 de enero (calculado).", True),
    (CALCULADO, None, "2027-01-11", "hasta el 11 de enero (calculado).", False),
    # Una fecha escrita manda sobre contar los días: lo que falta son festivos de allí.
    ({"pide": "2026-12-28"}, "2026-12-28", "2026-12-24", "hasta el 28 de diciembre.", False),
    # ...pero no si se van dos semanas.
    ({"pide": "2027-01-28"}, "2027-01-28", "2027-01-11", "hasta el 11 de enero (calculado).", True),
    # Lo que contó la IA (Cádiz: el 1 de agosto) no es del anuncio.
    ({}, None, "2027-01-08", "hasta el 8 de enero (calculado).", False),
])
def test_si_no_dicen_lo_mismo_la_fecha_mas_temprana(proceso, visto, escrita, cierre, linea, avisa):
    kw = dict(deadline_inscripcion=escrita, deadline_estimated=False) if escrita else {}
    p, item = proceso({"cierre": cierre, "datos": {}}, visto, **kw)
    assert _linea(p) == f"Puedes apuntarte {linea}"
    assert any(s.startswith("⚠️ El anuncio pone hasta el ") for s in _aviso(item)) is avisa
    assert ("ojo" in p) is avisa


def test_si_el_anuncio_no_da_plazo_vale_el_de_las_bases(proceso):
    p, _ = proceso({"cierre": "2027-01-11", "datos": LEIDO}, {}, deadline_inscripcion=None,
                   deadline_estimated=False)
    assert "hasta el 11 de enero (calculado)" in _linea(p) and "ojo" not in p


def test_cuando_ya_van_por_otra_fase_el_plazo_de_las_bases_no_cuenta(proceso):
    p, _ = proceso({"cierre": "2027-01-11"}, {}, fase="admitidos_provisional",
                   deadline_inscripcion=None, deadline_estimated=False)
    assert _linea(p) == "Ya no puedes apuntarte: ya ha salido la lista de admitidos."


def test_el_recordatorio_dice_tambien_la_condicion(proceso):
    from types import SimpleNamespace

    p, _ = proceso({"datos": LEIDO}, CALCULADO)
    rem = SimpleNamespace(organismo=None)
    assert mensaje_claro.recordatorio(rem, p, date(2027, 1, 10))
    assert " ".join(rem.veredicto) == ("🟢 Puedes apuntarte, si tienes carné de conducir B, hasta "
                                       "mañana, 11 de enero (calculado).")
