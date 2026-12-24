"""Qué piden unas bases, cuánto cuesta y dónde se pide (spec 006, fase 2).

Lo que impiden:
- decir algo que las bases no dicen, aunque lo diga la IA (R33);
- dar por requisito lo que solo da puntos (R34): el inglés de Donostia;
- hacer como que se han leído las que no, o preguntar cada día por las mismas.
"""
from __future__ import annotations

import json
from datetime import date, datetime
from pathlib import Path
from types import SimpleNamespace

import pytest

from vigia import bases, enricher, leer_bases
from vigia.clausulas import apartados
from vigia.storage import Item, Storage

DATOS = Path(__file__).parent / "datos"
HOY = date(2026, 12, 24)
PORTAL = "https://ayto-sanfernando.convoca.online/"
CARNE = "f) Estar en posesión del permiso de conducir de la clase B."
TASA = ("deberán hacer efectivo en función del Grupo al que pretenden acceder es de 31,10 euros")
DONDE = ("Las solicitudes se presentarán preferentemente de forma telemática, a través del "
         f"siguiente enlace: {PORTAL}")
TEST = "consistirá en contestar un cuestionario de ochenta (80) preguntas"
SAN_FERNANDO = {
    "exige": [{"tipo": "carne", "dato": "carné de conducir B", "frases": [CARNE]}],
    "tasa": {"dato": 31.10, "frases": [TASA]},
    "donde": {"dato": "por internet, en ayto-sanfernando.convoca.online", "frases": [DONDE]},
    "examen": [{"dato": "cuestionario de 80 preguntas", "frases": [TEST]}],
    "siguiente": {"dato": "en la página web y en el tablón de anuncios", "frases": [
        "Los sucesivos anuncios se publicarán en la página web y en el tablón de anuncios"]},
}


def _texto(nombre):
    return (DATOS / f"bases_{nombre}.txt").read_text(encoding="utf-8")


def _comprobado(dicho, nombre="san_fernando"):
    return leer_bases.comprobar(dicho, apartados(_texto(nombre)))


# ---------------------------------------------------------------------------
# La IA señala, el programa comprueba
# ---------------------------------------------------------------------------

def test_cada_dato_con_su_frase():
    d = _comprobado(SAN_FERNANDO)
    assert d["exige"] == [{"c": "carne", "t": "carné de conducir B", "f": [CARNE]}]
    assert d["tasa"] == {"e": 31.1, "f": [TASA + "."]}
    assert d["donde"]["u"] == PORTAL and d["donde"]["f"] == [DONDE]
    assert d["examen"][0]["t"] == "cuestionario de 80 preguntas"
    assert d["siguiente"]["t"] == "en la página web y en el tablón de anuncios"


def test_un_dato_cuya_frase_no_esta_no_sale():
    inventado = {
        "exige": [{"tipo": "idioma", "dato": "inglés B2",
                   "frases": ["g) Acreditar un nivel B2 de inglés."]}],
        "tasa": {"dato": 45, "frases": ["El importe de la tasa será de 45 euros."]},
        "donde": {"dato": "en el registro", "frases": ["Se presentarán en el registro general."]},
        "examen": [{"dato": "test de 100 preguntas", "frases": ["Un test de 100 preguntas."]}],
        "siguiente": {"dato": "en el BOE", "frases": []},
    }
    assert _comprobado(inventado) == {}


def test_un_merito_no_es_un_requisito():
    """Las de Donostia exigen el C1 de euskera; el inglés da puntos."""
    d = _comprobado({"exige": [
        {"tipo": "idioma", "dato": "euskera C1", "frases": [
            "Acreditación del perfil lingüístico C1C1 (nivel del Marco Común Europeo de Referencia "
            "para las Lenguas) de euskera"]},
        {"tipo": "idioma", "dato": "inglés", "frases": [
            "Se valorará la acreditación de conocimiento de los idiomas inglés, francés y alemán."]},
    ]}, "donostia")
    assert [x["t"] for x in d["exige"]] == ["euskera C1"]


def test_si_la_frase_vale_y_el_dato_no_se_dice_que_algo_piden():
    """Callar que piden un carné sería peor que no decir cuál."""
    for dato in ("carné de conducir C", "carné de conducir B y vehículo propio", "x " * 60, None):
        d = _comprobado({"exige": [{"tipo": "carne", "dato": dato, "frases": [CARNE]}]})
        assert [x["t"] for x in d["exige"]] == ["el carné que piden"]
    # En lo demás no hace falta: sin el dato, no se dice nada.
    assert _comprobado({"donde": {"dato": "en el registro general", "frases": [DONDE]}}) == {}


@pytest.mark.parametrize("dato, sale", [
    (31.1, 31.1), ("31,10", 31.1), (28.95, None), (3110, None), ("gratis", None), (None, None)])
def test_la_tasa_es_la_que_pone_su_frase(dato, sale):
    d = _comprobado({"tasa": {"dato": dato, "frases": [TASA]}})
    assert d.get("tasa", {}).get("e") == sale


@pytest.mark.parametrize("dicho", [
    {}, {"exige": None, "tasa": [], "donde": "aquí", "examen": {"dato": 1}, "siguiente": 3},
    {"exige": ["carné", {"tipo": "raro", "dato": "carné de conducir B", "frases": [CARNE]},
               {"tipo": "carne", "dato": "carné", "frases": {"una": 1}}]},
])
def test_una_respuesta_rara_no_rompe_nada(dicho):
    assert _comprobado(dicho) == {}


# ---------------------------------------------------------------------------
# Una vez por anuncio, y se guarda
# ---------------------------------------------------------------------------

@pytest.fixture
def base(tmp_path, monkeypatch):
    monkeypatch.setenv("ANTHROPIC_API_KEY", "de-mentira")
    s = Storage(tmp_path / "seen.db")
    yield s
    s.close()


@pytest.fixture
def ia(monkeypatch):
    """La IA y el buscador, de mentira. `dice` y `hay` pueden ser un error."""
    estado = SimpleNamespace(dice=SAN_FERNANDO, pedido=[], buscado=[],
                             hay=bases.Bases("https://a.es/bases", _texto("san_fernando")))

    def create(**kw):
        estado.pedido.append(kw)
        if isinstance(estado.dice, Exception):
            raise estado.dice
        return SimpleNamespace(usage=SimpleNamespace(input_tokens=8000, output_tokens=700), content=[
            SimpleNamespace(type="text", text=f"```json\n{json.dumps(estado.dice)}\n```")])

    def buscar(item):
        estado.buscado.append(item.id_hash)
        if isinstance(estado.hay, Exception):
            raise estado.hay
        return estado.hay
    import anthropic
    monkeypatch.setattr(anthropic, "Anthropic", lambda **kw: SimpleNamespace(
        messages=SimpleNamespace(create=create)))
    monkeypatch.setattr(bases, "buscar", buscar)
    return estado


def _plaza(n=1, dia=22, mes=12, **kw):
    datos = dict(
        source="bocm", url=f"https://www.bocm.es/{n}", fecha=date(2026, mes, dia),
        titulo="San Fernando de Henares. Proceso selectivo para una plaza de Enfermero/a",
        categoria="oposicion", first_seen_at=datetime(2026, mes, dia, 9), fase="convocatoria",
        organismo="Ayuntamiento de San Fernando de Henares", process_type="oposicion",
        enriched_version=1, is_relevant=True)
    return Item(**{**datos, **kw})


def _guardado(base):
    ((d),) = base.get_bases().values()
    return d


def test_se_leen_una_vez_y_se_guardan(base, ia):
    item = _plaza()
    base.save(item)
    base.update_enrichment(item)
    assert leer_bases.completar(base, HOY) == 1
    d = _guardado(base)
    assert d["de"] == item.id_hash and d["url"] == "https://a.es/bases" and "motivo" not in d
    assert d["cierre"] == "2027-01-11" and "número 131" in d["generales"]
    assert d["datos"]["exige"][0]["t"] == "carné de conducir B"
    enviado = ia.pedido[0]["messages"][0]["content"]
    assert enviado.startswith("<bases>") and CARNE[3:20] in enviado and "tribunal" not in ia.pedido
    assert leer_bases.completar(base, HOY) == 0 and len(ia.pedido) == 1


def test_sin_clave_no_se_hace_nada(base, ia, monkeypatch):
    monkeypatch.delenv("ANTHROPIC_API_KEY")
    base.save(_plaza())
    assert leer_bases.completar(base, HOY) == 0 and ia.buscado == []


def test_solo_las_de_lo_que_se_puede_pedir(base, ia):
    base.save(_plaza(1, 1, 3))  # de marzo: ya no
    base.save(_plaza(2, source="codem", titulo="Bolsa de empleo de Enfermería del Trabajo"))
    assert leer_bases.completar(base, HOY) == 0 and ia.buscado == []


def test_si_la_web_dice_que_no_no_se_vuelve(base, ia):
    ia.hay = bases.Rechazo("https://a.es contesta 403")
    base.save(_plaza())
    for _ in range(3):
        leer_bases.completar(base, HOY)
    assert len(ia.buscado) == 1 and _guardado(base)["motivo"] == bases.NO_ABRE


@pytest.mark.parametrize("falla", ["red", "ia"])
def test_si_falla_la_red_o_la_ia_se_repite_cinco_dias(base, ia, falla):
    antes = ia.hay
    if falla == "red":
        ia.hay = OSError("no contesta")
    else:
        ia.dice = RuntimeError("sin saldo")
    base.save(_plaza())
    leer_bases.completar(base, HOY)
    assert _guardado(base)["motivo"] == leer_bases.HOY_NO
    for _ in range(8):
        leer_bases.completar(base, HOY)
    assert len(ia.buscado) == 5 and _guardado(base)["motivo"] == leer_bases.NUNCA
    # Si al segundo día va, ya está.
    base.guardar_bases(*next((k, {**d, "veces": 1}) for k, d in base.get_bases().items()))
    ia.hay, ia.dice = antes, SAN_FERNANDO
    assert leer_bases.completar(base, HOY) == 1
    assert "motivo" not in _guardado(base) and "falta" not in _guardado(base)


def test_otro_anuncio_de_lo_mismo_se_lee_y_si_no_lleva_a_ninguna_vale_lo_leido(base, ia):
    base.save(_plaza(1, 1))
    leer_bases.completar(base, HOY)
    base.save(_plaza(1, 22, url="https://www.bocm.es/1#b", first_seen_at=datetime(2026, 12, 23)))
    ia.hay = bases.Bases(None, motivo=bases.NO_DICE)
    leer_bases.completar(base, HOY)
    d = _guardado(base)
    assert len(ia.buscado) == 2 and d["de"] == ia.buscado[1] and "motivo" not in d
    assert d["datos"]["tasa"]["e"] == 31.1 and "cierre" not in d  # el plazo es de cada anuncio
    # Un año después es otra convocatoria.
    nuevo = {"de": "x", "del": "2027-12-01", "motivo": bases.NO_DICE}
    assert leer_bases._con_lo_de_antes(dict(nuevo), d) == nuevo


def test_el_plazo_que_abre_una_correccion_es_el_suyo(ia):
    """Con las bases del día 1, una corrección del 22 que abre otro plazo."""
    ia.hay = ia.hay._replace(corrige=date(2026, 12, 1))
    con = _plaza(extra={"porque": {"pide": "2027-01-11"}})
    cliente = SimpleNamespace(messages=SimpleNamespace(create=lambda **kw: 1 / 0))
    assert "cierre" not in leer_bases.leer(cliente, "m", con, enricher._uso_vacio())
    assert leer_bases.leer(cliente, "m", _plaza(), enricher._uso_vacio())["cierre"] == "2026-12-21"
