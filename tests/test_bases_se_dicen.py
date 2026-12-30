"""Lo leído en las bases, en la primera línea, en el aviso y en la ficha (spec 006, fase 2).

Lo que impiden: que San Fernando de Henares vuelva a decir «Puedes apuntarte» sin
decir que piden carné de conducir; que se use lo leído para otro anuncio; y que contar
los días de unas bases estropee una fecha escrita, como la de los profesores visitantes.
"""
from __future__ import annotations

import dataclasses
import json
import re
import shutil
import subprocess
from datetime import date, datetime, timedelta
from pathlib import Path

import pytest

from vigia import bases, mensaje_claro, porque, procesos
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
    assert p["sin_leer"]["u"] == p["bases"] == sede and "leido" not in p


def test_si_no_hay_donde_mirar_se_dice_igual(proceso):
    motivo = "están en el Boletín Oficial de Ceuta, número 6623, de 5 de junio de 2026"
    _, item = proceso({"motivo": motivo}, CALCULADO)
    lineas = _aviso(item)
    assert f"📄 Lee las bases antes de apuntarte: {motivo}." in lineas
    assert ">Bases<" in lineas[-1]  # la dirección que vio la IA, por si acaso


@pytest.mark.parametrize("vio, dice", [
    ("https://a.es/x", '<a href="https://a.es/x">puede que estén aquí</a>'),
    (None, "el anuncio no dice dónde están")])
def test_si_el_anuncio_no_dice_donde_estan_pero_la_ia_vio_una_direccion(proceso, vio, dice):
    """«No dice dónde están», con un enlace encima, se contradice."""
    p, item = proceso({"motivo": bases.NO_DICE}, CALCULADO, url_bases=vio)
    lineas = _aviso(item)
    assert f"📄 Lee las bases antes de apuntarte: {dice}." in lineas and ">Bases<" not in lineas[-1]
    assert p["sin_leer"].get("u") == vio


@pytest.mark.parametrize("accion, queda", [
    ("Presentar solicitud en 20 días hábiles. Consultar bases en BOCCE nº 6623.",
     "Presentar solicitud en 20 días hábiles."),
    ("Presentar solicitud; consultar bases en BOCM nº 252 para tasas y temario.",
     "Presentar solicitud."),
    ("Revisar las bases en BDNS (convocatoria 945687) y presentar solicitud.",) * 2,
    ("Consultar las bases en la sede.", None),
])
def test_no_se_manda_dos_veces_a_las_bases(proceso, accion, queda):
    """Ya lo dice la línea 📄, y con el boletín escrito con todas sus letras."""
    # Si nadie las ha buscado, como siempre.
    for leido, dice in ((None, accion), ({"motivo": "están en el Boletín de Ceuta"}, queda)):
        p, item = proceso(leido, CALCULADO, next_action=accion)
        assert [s for s in _aviso(item) if s.startswith("🎯")] == [f"🎯 {dice}"] * bool(dice)
        assert porque.tramo(p["dice"], HOY).get("m") == dice


def test_el_anuncio_que_ya_se_ha_leido_no_es_donde_mirar(proceso):
    """La IA da a veces como bases el propio anuncio (traslados de Castilla y León)."""
    p, item = proceso({"motivo": bases.NO_DICE}, CALCULADO, url_bases=_plaza().url)
    assert p["sin_leer"] == {"t": bases.NO_DICE}
    assert "📄 Lee las bases antes de apuntarte: el anuncio no dice dónde están." in _aviso(item)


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


def _x(tipo, dato=None, solo=None, frase="…"):
    return {k: v for k, v in dict(c=tipo, t=dato, s=solo, f=[frase]).items() if v}


@pytest.mark.parametrize("exige, dice", [
    # Sin poder decirlo en corto, se dice que algo piden. Lo demás, en la ficha.
    ([_x("carne")], "si tienes el carné que piden,"),
    ([_x("otro")], "si tienes lo que piden,"),
    ([_x("idioma", "euskera C1"), _x("otro")], "si tienes euskera C1 y lo demás que piden,"),
    # Los profesores visitantes: cada país pide lo suyo.
    ([_x("experiencia", "dos años de experiencia"), _x("idioma", "alemán B2", "plazas en Alemania"),
      _x("idioma", "inglés B2", "plazas en Canadá")],
     "si tienes dos años de experiencia y lo que pide cada plaza,"),
    ([_x("puesto", "funcionario de carrera", "plazas de Madrid")],
     "si tienes lo que pide cada plaza,"),
    # La especialidad la tienen: no se dice, aunque el dato no haya salido.
    ([_x("titulo", frase="Título de Enfermero Especialista en Enfermería del Trabajo.")], ""),
])
def test_lo_que_no_se_puede_nombrar(proceso, exige, dice):
    p, _ = proceso({"datos": {"exige": exige}}, CALCULADO)
    assert _linea(p) == " ".join(filter(None, (
        "Puedes apuntarte," if dice else "Puedes apuntarte", dice,
        "hasta el 11 de enero (calculado).")))


@pytest.mark.parametrize("dato, sobra", [
    ("titulo: especialidad en Enfermería del Trabajo", True),
    ("titulo: título de Enfermero/a Especialista en Enfermería del Trabajo", True),
    ("titulo: título oficial de Especialista en Enfermería del Trabajo, o equivalente", True),
    ("titulo: especialista en Enfermería de Trabajo", True),
    ("titulo: Enfermería de Empresa", True),
    ("titulo: Grado o Diplomatura en Enfermería", True),
    ("titulo: Grado en Enfermería y máster en prevención", False),
    ("titulo: especialidad en Enfermería de Salud Mental", False),
    ("experiencia: dos años en Enfermería del Trabajo", False),
    ("titulo: máster en prevención de riesgos laborales", False),
    # Banco de España, tal como la señala la IA. Sin estar colegiada no se puede trabajar.
    ("otro: colegiación como ejerciente en un colegio de enfermería español o requisitos para "
     "obtenerla", True),
    ("otro: estar colegiada", True),
    ("otro: no haber sido expulsada de un colegio profesional", False),
    ("idioma: euskera C1", False),
])
def test_lo_que_enfermeria_da_por_hecho(dato, sobra):
    tipo, texto = dato.split(": ")
    assert procesos._se_da_por_hecho({"c": tipo, "t": texto, "f": ["…"]}) is sobra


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


def test_si_no_se_sabe_donde_se_pide_vale_lo_de_siempre(proceso):
    """La frase está, pero no dice lo mismo que el dato: esa frase va en la ficha."""
    p, item = proceso({"datos": {**LEIDO, "donde": {"f": ["En la forma del artículo 4."]}}}, CALCULADO)
    assert "🎯 Presentar instancia en el portal antes del 11/01/2027." in _aviso(item)
    assert p["leido"]["donde"] == {"f": ["En la forma del artículo 4."]}


@pytest.mark.parametrize("falla", [False, True])
def test_se_leen_antes_de_avisar_y_si_falla_se_avisa_igual(monkeypatch, tmp_path, falla):
    """La vuelta diaria de verdad, sin red ni IA."""
    from vigia import enricher, main as main_module, storage as storage_module
    from vigia.sources.base import RawItem, Source

    hoy, enviados = date.today(), []

    class Falsa(Source):
        name = "bocm"

        def fetch(self, since_date):
            return [RawItem("bocm", "https://www.bocm.es/bocm-20261222-84",
                            "– San Fernando de Henares. Ofertas de empleo. Proceso selectivo", hoy,
                            text="Proceso selectivo de enfermería del trabajo")]

    def lee(storage, limite=10):
        if falla:
            raise RuntimeError("no contesta")
        for grupo in procesos.cargar(storage):
            uno = procesos.anuncio_de(grupo).id_hash
            storage.guardar_bases(uno, {"de": uno, "del": hoy.isoformat(), "datos": LEIDO})
    anuncio = Path(__file__).parent / "datos" / "bocm_san_fernando.txt"
    monkeypatch.setattr(enricher, "_fetch_body_full", lambda url: anuncio.read_text("utf-8"))
    monkeypatch.setattr(storage_module, "DB_PATH", tmp_path / "seen.db")
    monkeypatch.setattr(main_module, "SOURCE_REGISTRY", {"bocm": Falsa})
    monkeypatch.setattr(main_module, "SOURCES_ENABLED", ["bocm"])
    monkeypatch.setattr(main_module, "DASHBOARD_OUT_DIR", str(tmp_path / "panel"))
    monkeypatch.setattr(mensaje_claro, "PROCESOS", {})
    monkeypatch.setattr(mensaje_claro, "EN_PANEL", set())
    monkeypatch.delenv("ANTHROPIC_API_KEY", raising=False)
    monkeypatch.setattr(main_module, "send", lambda items, *a, **kw: enviados.extend(items))
    monkeypatch.setattr(main_module.leer_bases, "completar", lee)
    monkeypatch.setattr("sys.argv", ["main.py"])
    main_module.main()
    (linea, *_), = mensaje_claro.bloques(enviados, hoy)
    assert linea.startswith("🟢 <b>Puedes apuntarte")
    assert ("si tienes carné de conducir B" in linea) is not falla


def test_el_recordatorio_dice_tambien_la_condicion(proceso):
    from types import SimpleNamespace

    p, _ = proceso({"datos": LEIDO}, CALCULADO)
    rem = SimpleNamespace(organismo=None)
    assert mensaje_claro.recordatorio(rem, p, date(2027, 1, 10))
    assert " ".join(rem.veredicto) == ("🟢 Puedes apuntarte, si tienes carné de conducir B, hasta "
                                       "mañana, 11 de enero (calculado).")


# ---------------------------------------------------------------------------
# La ficha del panel
# ---------------------------------------------------------------------------

LARGA = ("Acreditar una antigüedad mínima de ocho años en el cuerpo desde el que se participa, "
         "según consta en https://a.es/bases/.")


@pytest.mark.parametrize("dato, texto, dice", [
    (CARNE, None, "carné de conducir B"),
    ({"e": 31.1, "f": ["es de 31,10 euros."]}, "31,10 €", "31,10 €"),
    ({"t": "por internet, en https://a.es/bases/", "f": [LARGA]}, None,
     "por internet, en a.es/bases"),
    (_x("idioma", "alemán B2", "plazas en Alemania"), None, "alemán B2 · plazas en Alemania"),
    # Sin poder decirlo en corto, el principio de la frase.
    (_x("otro", frase=LARGA), None,
     "«Acreditar una antigüedad mínima de ocho años en el cuerpo…»"),
    (_x("otro", frase="Tener destino en Ceuta."), None, "«Tener destino en Ceuta.»"),
])
def test_en_la_ficha_cada_dato_ensena_su_frase(dato, texto, dice, tmp_path):
    node = shutil.which("node")
    if not node:
        pytest.skip("sin node no se puede ejecutar el panel")
    js = (Path(procesos.__file__).parent / "panel" / "panel.js").read_text(encoding="utf-8")
    (enlaces,) = re.findall(r"^function conEnlaces.*?^}", js, re.M | re.S)
    (leido,) = re.findall(r"^const sinHttp.*?^}", js, re.M | re.S)
    guion = tmp_path / "ficha.js"
    guion.write_text(f"""
const h = (tag, at, ...hijos) => ({{ tag, at, hijos: hijos.flat().filter(Boolean) }});
const texto = (n) => (typeof n === 'string' ? n : n.hijos.map(texto).join(''));
{enlaces}
{leido}
const n = leido({json.dumps(dato)}, {json.dumps(texto)});
console.log(JSON.stringify([n.tag, ...n.hijos.map((x) => [x.tag, texto(x)])]));""", "utf-8")
    salida = subprocess.run([node, str(guion)], capture_output=True, check=True).stdout
    assert json.loads(salida) == ["details", ["summary", dice], *(["q", f] for f in dato["f"])]
